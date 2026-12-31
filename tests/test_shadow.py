"""Shadow mode (#282): the full logic runs next to the current heating, nothing is written, and it is compared."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.cloudless_multiroom_thermostat import shadow_core
from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.shadow_core import RoomSample, Sample

from . import test_learning
from .test_integration import HALLWAY, LIVING, OFFICE, SYSTEM, TRV_ATTRS, _states, _tick

WRITES = (
    ("climate", "set_temperature"),
    ("climate", "set_hvac_mode"),
    ("number", "set_value"),
    ("homeassistant", "turn_on"),
    ("homeassistant", "turn_off"),
)


_tmp_config_dir = test_learning._tmp_config_dir

# Noon in the tests' time zone (US/Pacific). Without it the date these tests count minutes under depends on when they
# run: within four minutes of local midnight a test would split its minutes over two days (#460).
pytestmark = pytest.mark.freeze_time("2026-12-22 20:00:00+00:00")


@pytest.fixture
async def shadow(hass: HomeAssistant):
    """A system in shadow mode, with every service it could write to mocked."""
    _states(hass)
    sent = [call for domain, service in WRITES for call in [async_mock_service(hass, domain, service)]]
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        options={"mode": "shadow"},
        subentries_data=[
            ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None),
            ConfigSubentryData(data=OFFICE, subentry_type="room", title="Office", unique_id=None),
            ConfigSubentryData(data=HALLWAY, subentry_type="room", title="Hallway", unique_id=None),
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass)
    yield entry, sent
    if hass.config_entries.async_get_entry(entry.entry_id) is not None:
        await hass.config_entries.async_unload(entry.entry_id)


def _written(sent) -> list:
    return [call for calls in sent for call in calls]


async def _heat(hass: HomeAssistant, entity_id: str) -> None:
    target = hass.states.get(entity_id).attributes["temperature"]
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": entity_id, "hvac_mode": "heat", "temperature": target},
        blocking=True,
    )
    await _tick(hass)


async def test_shadow_writes_nothing_and_records_what_it_would(hass: HomeAssistant, shadow) -> None:
    entry, sent = shadow
    await _heat(hass, "climate.living")  # 19 vs 18: it would heat
    assert _written(sent) == []  # not one write: TRVs, boiler, CH switch, external temperature

    would = {(w["entity_id"], w["service"]): w["value"] for w in entry.runtime_data.shadow.would}
    assert would[("climate.trv_living", "climate.set_temperature")] == 20.0  # target plus the buffer
    assert would[("climate.boiler", "climate.set_temperature")] == 19.0
    assert would[("switch.ch_enabled", "homeassistant.turn_on")] == "turn_on"
    assert would[("number.trv_living_ext", "number.set_value")] == 18.0

    state = hass.states.get("climate.living")
    assert state.attributes["shadow"] is True
    assert state.attributes["role"] == "winner"
    assert state.attributes["hvac_action"] == "idle"  # it heats nothing
    assert state.attributes["decision"]["adjustments"][0] == "shadow"
    report = hass.states.get("sensor.heating_shadow_report")
    assert report.state == "1"
    assert report.attributes["started"] == dt_util.now().date().isoformat()


async def test_repeated_writes_are_recorded_once(hass: HomeAssistant, shadow) -> None:
    entry, _sent = shadow
    await _heat(hass, "climate.living")
    count = len(entry.runtime_data.shadow.would)
    hass.states.async_set("sensor.office_temp", "17.05", {"device_class": "temperature"})
    await _tick(hass)
    assert len(entry.runtime_data.shadow.would) == count


async def test_a_trv_change_is_not_taken_as_a_change_by_hand(hass: HomeAssistant, shadow) -> None:
    """The current heating sets the TRVs: what it sets doesn't move the shadow's target."""
    _entry, sent = shadow
    hass.states.async_set("climate.trv_office", "heat", {**TRV_ATTRS, "temperature": 22})
    await _tick(hass)
    assert hass.states.get("climate.office").attributes["temperature"] == 18.0
    hass.states.async_set("climate.trv_office", "off", TRV_ATTRS)  # off on the device: not put back
    await _tick(hass)
    assert _written(sent) == []


async def test_no_heat_request_stop_or_repairs(hass: HomeAssistant, shadow) -> None:
    """Closed valves stop nothing in shadow mode, and no TRV repair is raised."""
    entry, _sent = shadow
    await _heat(hass, "climate.living")
    for trv in ("climate.trv_living", "climate.trv_office", "climate.trv_hallway"):
        hass.states.async_set(trv, "heat", {**TRV_ATTRS, "valve_position": 0})
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=10))
    await _tick(hass)
    assert entry.runtime_data.winner.name == "Living"
    issues = ir.async_get(hass)
    for key in ("valves_closed", "trv_not_confirming"):
        assert issues.async_get_issue(DOMAIN, f"{key}_{entry.entry_id}") is None


async def test_report_compares_minute_by_minute(hass: HomeAssistant, shadow, freezer) -> None:
    entry, _sent = shadow
    ctl = entry.runtime_data
    await _heat(hass, "climate.living")  # the shadow asks for heat
    hass.states.async_set("climate.boiler", "heat", {"temperature": 10, "hvac_action": "idle"})
    ctl.shadow.state = shadow_core.new_state(dt_util.now().date())  # count from here
    for minute in range(4):
        if minute == 2:  # the current heating starts two minutes late
            hass.states.async_set("climate.boiler", "heat", {"temperature": 10, "hvac_action": "heating"})
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    day = ctl.shadow.state["days"][dt_util.now().date().isoformat()]
    assert day["minutes"] == 4
    assert day["known"] == 4
    assert day["shadow_min"] == 4
    assert day["actual_min"] == 2
    assert day["starts"] == 1
    assert day["rooms"][next(r for r in ctl.rooms if ctl.rooms[r].name == "Living")]["miss_min"] == 4  # 18 < 19 - 0.3
    attrs = hass.states.get("sensor.heating_shadow_report").attributes
    assert attrs["heating_from"] == "heat_source"
    assert attrs["week"]["house"]["actual_min"] == 2
    assert attrs["days"][-1]["compared"]["first"] == -2  # it would have started 2 minutes earlier


async def test_report_survives_a_restart(hass: HomeAssistant, shadow, freezer) -> None:
    entry, _sent = shadow
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    days = entry.runtime_data.shadow.state["days"]
    assert days[dt_util.now().date().isoformat()]["minutes"] == 1


async def test_switching_mode_in_the_options(hass: HomeAssistant, shadow) -> None:
    entry, sent = shadow
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "mode" in result["menu_options"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "mode"})
    assert result["step_id"] == "mode"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"mode": "control"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["mode"] == "control"
    assert entry.runtime_data.shadow is None
    assert hass.states.get("sensor.heating_shadow_report") is None
    assert "shadow" not in hass.states.get("climate.living").attributes["decision"]["adjustments"]
    assert _written(sent) != []  # in control it writes again


# ---------------------------------------------------------------- core
async def test_opentherm_gateway_request_is_recorded(hass: HomeAssistant) -> None:
    """The gateway request has no entity: it shows under the heat source (#554)."""
    _states(hass)
    gw = MockConfigEntry(domain="opentherm_gw", data={"id": "gw1", "device": "socket://otgw:25238"})
    gw.add_to_hass(hass)
    er.async_get(hass).async_get_or_create(
        "climate", "opentherm_gw", "gw1-thermostat", config_entry=gw, suggested_object_id="otgw"
    )
    hass.states.async_set("climate.otgw", "heat", {"temperature": 10})
    sent = async_mock_service(hass, "opentherm_gw", "set_control_setpoint")
    for domain, service in WRITES:
        async_mock_service(hass, domain, service)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data={**SYSTEM, "heat_source_type": "otgw", "heat_source_entity": "climate.otgw"},
        options={"mode": "shadow", "flow_from_integration": True},
        subentries_data=[ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None)],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _heat(hass, "climate.living")
    would = [w for w in entry.runtime_data.shadow.would if w["service"] == "opentherm_gw.set_control_setpoint"]
    assert would[-1]["entity_id"] == "climate.otgw"
    assert would[-1]["value"] > 0
    assert await hass.config_entries.async_unload(entry.entry_id)  # releasing the gateway is recorded too
    await hass.async_block_till_done()
    assert not sent


def _at(minute: int) -> datetime:
    return datetime(2026, 12, 18, 6, 0) + timedelta(minutes=minute)


def _room(current: float | None = 18.0, target: float = 19.0, on: bool = True, **kw) -> RoomSample:
    return RoomSample("r", "Room", on, current, target, **kw)


def test_flag_needs_five_minutes_of_heat_into_closed_valves() -> None:
    state = shadow_core.new_state(date(2026, 12, 18))
    for minute in range(4):
        shadow_core.add_sample(state, Sample(_at(minute), True, True, valves_closed=True), 0.3)
    shadow_core.add_sample(state, Sample(_at(4), True, True), 0.3)
    assert state["flags"] == []  # 4 minutes: no flag
    for minute in range(5, 10):
        shadow_core.add_sample(state, Sample(_at(minute), True, True, valves_closed=True), 0.3)
    shadow_core.add_sample(state, Sample(_at(10), False, True, valves_closed=True), 0.3)
    assert state["flags"] == [{"kind": "closed_valves", "start": "2026-12-18T06:05", "end": "2026-12-18T06:10"}]
    assert state["days"]["2026-12-18"]["closed_valves_min"] == 9


def test_room_counts() -> None:
    state = shadow_core.new_state(date(2026, 12, 18))
    samples = [
        _room(18.0),  # cold: a comfort miss
        _room(18.8),  # within the hysteresis
        _room(19.7),  # 0.7 over: overshoot
        _room(None),
        _room(20.0, on=False, trv_open=True),  # heat into a room that is off
        _room(20.0, on=False, trv_open=False),
        _room(19.0, trv_differs=True),
    ]
    for minute, room in enumerate(samples):
        shadow_core.add_sample(state, Sample(_at(minute), True, True, present=False, rooms=[room]), 0.3)
    counts = state["days"]["2026-12-18"]["rooms"]["r"]
    assert counts == {
        "name": "Room",
        "miss_min": 1,
        "over_min": 1,
        "over_max": 0.7,
        "off_heat_min": 1,
        "trv_diff_min": 1,
    }
    assert state["days"]["2026-12-18"]["nobody_home_min"] == 7


def test_starts_compared_and_summary() -> None:
    state = shadow_core.new_state(date(2026, 12, 12))
    # Day 1: the shadow from 06:00 to 06:59, the boiler from 05:30 with a break
    for minute in range(-30, 90):
        actual = minute < 10 or minute >= 20
        shadow_core.add_sample(state, Sample(_at(minute), actual, 0 <= minute < 60), 0.3)
    day = state["days"]["2026-12-18"]
    assert (day["actual_first"], day["shadow_first"]) == ("05:30", "06:00")
    assert (day["actual_last"], day["shadow_last"]) == ("07:29", "06:59")
    assert day["starts"] == 1  # the first minute is no start, the restart after the break is
    assert day["shadow_starts"] == 1
    assert shadow_core.compared(day) == {"first": 30, "last": -30}
    assert shadow_core.compared(shadow_core._new_day("2026-12-19")) == {"first": None, "last": None}
    week = shadow_core.summary(state, date(2026, 12, 18))
    assert week["house"]["actual_min"] == 110
    assert week["house"]["start_diff_min"] == 30
    assert week["house"]["starts_per_hour"] == 0.5
    assert shadow_core.trial_day(state, date(2026, 12, 18)) == 7


def test_unknown_heating_counts_nothing() -> None:
    state = shadow_core.new_state(date(2026, 12, 18))
    shadow_core.add_sample(
        state, Sample(_at(0), None, True, valves_closed=True, rooms=[_room(on=False, trv_open=True)]), 0.3
    )
    day = state["days"]["2026-12-18"]
    assert (day["known"], day["actual_min"], day["closed_valves_min"]) == (0, 0, 0)
    assert day["rooms"]["r"]["off_heat_min"] == 0
    assert shadow_core.summary(state, date(2026, 12, 18))["house"]["starts_per_hour"] is None


def test_prune_keeps_five_weeks() -> None:
    state = shadow_core.new_state(date(2026, 11, 1))
    for day in (date(2026, 11, 1), date(2026, 12, 18)):
        shadow_core.add_sample(state, Sample(datetime.combine(day, datetime.min.time()), True, True), 0.3)
    state["flags"] = [{"kind": "nobody_home", "start": "2026-11-01T08:00", "end": "2026-11-01T09:00"}]
    shadow_core.prune(state, date(2026, 12, 18))
    assert list(state["days"]) == ["2026-12-18"]
    assert state["flags"] == []


async def test_what_says_the_heating_is_on(hass: HomeAssistant, shadow) -> None:
    """Flame first, then CH active, then the heat source: its hvac_action, or a switch's state."""
    entry, _sent = shadow
    ctl = entry.runtime_data
    settings = ctl.settings

    def actual(**extra) -> tuple:
        with patch.object(type(ctl), "settings", new_callable=PropertyMock, return_value={**settings, **extra}):
            return ctl.shadow.actual()

    hass.states.async_set("binary_sensor.flame", "on")
    hass.states.async_set("binary_sensor.ch", "off")
    assert actual(learn_flame="binary_sensor.flame", learn_ch_active="binary_sensor.ch") == (True, "flame")
    hass.states.async_set("binary_sensor.flame", "unavailable")
    assert actual(learn_flame="binary_sensor.flame", learn_ch_active="binary_sensor.ch") == (False, "ch_active")
    assert actual() == (None, None)  # the thermostat has no hvac_action
    hass.states.async_set("switch.boiler", "on")
    assert actual(heat_source_type="switch", heat_source_entity="switch.boiler") == (True, "heat_source")
    assert actual(heat_source_entity="climate.gone") == (None, None)
    with patch.object(ctl, "diyless", MagicMock(entity_for=MagicMock(return_value="binary_sensor.flame"))):
        hass.states.async_set("binary_sensor.flame", "off")
        assert actual() == (False, "flame")


async def test_a_trv_that_is_off_or_gone_is_skipped(hass: HomeAssistant, shadow) -> None:
    entry, _sent = shadow
    ctl = entry.runtime_data
    living = next(r for r in ctl.rooms.values() if r.name == "Living")
    hass.states.async_set("climate.trv_living", "unavailable", {})
    assert ctl.shadow._trv_state(living) == (None, False)


async def test_the_report_goes_with_the_system(hass: HomeAssistant, shadow, hass_storage) -> None:
    entry, _sent = shadow
    await hass.config_entries.async_unload(entry.entry_id)
    assert f"{DOMAIN}.{entry.entry_id}.shadow" in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert f"{DOMAIN}.{entry.entry_id}.shadow" not in hass_storage


# ------------------------------------------------- warm-ups in shadow mode
async def test_a_warm_up_starts_when_the_current_heating_starts(hass: HomeAssistant) -> None:
    """In shadow mode a warm-up starts with the current heating, learns the room, and never the PID (#282)."""
    entry = await test_learning._setup(hass, {**test_learning.EXP, "learn_room": None, "mode": "shadow"})
    runner = entry.runtime_data.learning
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": "climate.living", "hvac_mode": "heat", "temperature": 19.0},
        blocking=True,
    )
    await test_learning._minute(hass, runner, 18.0, flame=False)
    assert runner._episode is None  # the integration would heat, the current heating doesn't yet
    hass.states.async_set("binary_sensor.ch_active", "on")
    temp = 18.0
    for minute in range(140):
        if minute < 40:
            temp += 0.03
        # The flame modulates; CH active says the heating asks, so the warm-up goes on
        await test_learning._minute(hass, runner, temp, flame=minute % 20 < 15)
        if minute == 0:
            assert runner._episode is not None
    assert runner._episode is None
    records = test_learning._read_jsonl(runner.f_episodes)
    assert len(records) == 1
    assert records[0]["shadow"] is True
    assert records[0]["rise_min"] is not None
    assert hass.states.get("sensor.heating_pid_advice").state != "lower Ki"  # no advice from it


async def test_heating_that_was_already_on_starts_no_warm_up(hass: HomeAssistant) -> None:
    hass.states.async_set("binary_sensor.ch_active", "on")
    entry = await test_learning._setup(hass, {**test_learning.EXP, "learn_room": None, "mode": "shadow"})
    hass.states.async_set("binary_sensor.ch_active", "on")
    runner = entry.runtime_data.learning
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": "climate.living", "hvac_mode": "heat", "temperature": 19.0},
        blocking=True,
    )
    for _ in range(3):
        await test_learning._minute(hass, runner, 18.0)
    assert runner._episode is None


def test_shadow_warm_ups_never_count_for_the_advice() -> None:
    from custom_components.cloudless_multiroom_thermostat.learning import tuner_core

    record = {"schema": 3, "shadow": True}
    assert tuner_core.in_mode(record, None)
    assert not tuner_core.in_mode(record, False)
    assert not tuner_core.in_mode(record, True)


def test_gas_estimate_from_your_gas_per_hour_of_heating() -> None:
    state = shadow_core.new_state(date(2026, 12, 18))
    gas = 1000.0
    for minute in range(120):
        actual = minute < 90  # your heating: 90 minutes, the integration would ask 60
        hot_water = minute == 10  # a tap: its gas is no heating
        gas += 0.02 if actual else 0.0
        sample = Sample(_at(minute), actual, minute < 60, gas=gas, hot_water=hot_water)
        shadow_core.add_sample(state, sample, 0.3)
    day = state["days"]["2026-12-18"]
    assert day["gas_min"] == 88  # the first minute has no step yet, the tap minute is left out
    week = shadow_core.summary(state, date(2026, 12, 18))
    assert week["house"]["estimate"] == {"m3_per_hour": 1.2, "difference_m3": -0.6}
    assert shadow_core.estimate([shadow_core._new_day("2026-12-18")]) is None


def test_meter_jumps_are_no_heating_gas() -> None:
    state = shadow_core.new_state(date(2026, 12, 18))
    for minute, gas in enumerate((1000.0, 1002.0, 0.5, None, 0.6)):
        shadow_core.add_sample(state, Sample(_at(minute), True, True, gas=gas), 0.3)
    assert state["days"]["2026-12-18"]["gas_min"] == 0


def test_today_strip_per_quarter_of_an_hour() -> None:
    state = shadow_core.new_state(date(2026, 12, 18))
    for minute in range(20):
        room = _room(18.0 if minute < 10 else 19.5, trv_open=minute % 2 == 0)
        shadow_core.add_sample(state, Sample(_at(minute), minute >= 5, minute < 15, rooms=[room]), 0.3)
    strip = state["days"]["2026-12-18"]["strip"]
    slot = 6 * 4  # 06:00
    assert strip["_house"][slot] == [15, 10]
    assert strip["_house"][slot + 1] == [0, 5]
    assert strip["r"][slot] == [10, 5]  # below target the first 10 minutes; heated while on with its TRV open
    shadow_core.prune(state, date(2026, 12, 19))
    assert "strip" not in state["days"]["2026-12-18"]


# ---------------------------------------------------------------- guided start (#312)
@pytest.mark.v2_schedules
async def test_setup_can_start_in_shadow_mode(hass: HomeAssistant) -> None:
    from homeassistant import config_entries

    from .test_integration import _room_step

    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await flow.async_configure(result["flow_id"], {"name": "House", "heat_source_type": "switch"})
    result = await flow.async_configure(result["flow_id"], {"heat_source_entity": "switch.boiler", "hysteresis": 0.3})
    result = await flow.async_configure(result["flow_id"], _room_step("Living"))
    result = await flow.async_configure(result["flow_id"], {"temperature_sensor": "sensor.living_temp", "pump": {}})
    result = await flow.async_configure(result["flow_id"], {"initial_schedule": "default_week"})
    assert result["step_id"] == "start"
    result = await flow.async_configure(result["flow_id"], {"mode": "shadow"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["mode"] == "shadow"
    assert result["data"]["guided_start"] is True
    # The entry sets up in the background: let it finish, then unload it so no timer outlives the test (#449)
    await hass.async_block_till_done()
    await hass.config_entries.async_unload(result["result"].entry_id)
    await hass.async_block_till_done()


def _fits(room_id: str, count: int, band: str = "mild") -> list[dict]:
    return [{"room_id": room_id, "band": band, "fit": {"tau_min": 60, "dead_min": 5, "gain": 0.1}}] * count


async def test_readiness_lists_what_is_missing(hass: HomeAssistant, shadow) -> None:
    ctl = shadow[0].runtime_data
    state = ctl.shadow.readiness()
    assert state["ready"] is False
    assert state["missing"] == ["no_heating_sensor", "learning_off"]
    assert state["needed"] == 5

    learning = MagicMock(heatup_records=_fits(next(iter(ctl.rooms)), 3))
    with (
        patch.object(ctl, "learning", learning),
        patch.object(type(ctl.shadow), "actual", return_value=(True, "flame")),
    ):
        state = ctl.shadow.readiness()
    assert state["missing"] == []
    assert state["ready"] is False
    driving = [r.name for r in ctl.rooms.values() if r.drives]
    assert [r["room"] for r in state["rooms"]] == driving or len(state["rooms"]) >= 1
    assert all(r["warm_ups"] in (0, 3) for r in state["rooms"])


async def test_ready_repair_switches_to_control(hass: HomeAssistant, shadow) -> None:
    from custom_components.cloudless_multiroom_thermostat import missing
    from custom_components.cloudless_multiroom_thermostat.repairs import async_create_fix_flow

    entry, _sent = shadow
    ctl = entry.runtime_data
    registry = ir.async_get(hass)
    learning_id = f"shadow_learning_{entry.entry_id}"
    ready_id = f"shadow_ready_{entry.entry_id}"

    missing._shadow_repairs(ctl)
    issue = registry.async_get_issue(DOMAIN, learning_id)
    assert issue is not None
    assert not issue.is_fixable
    assert "Nothing says when your heating is on" in issue.translation_placeholders["missing"]
    assert registry.async_get_issue(DOMAIN, ready_id) is None

    ready = {"ready": True, "missing": [], "rooms": [], "needed": 5}
    with patch.object(type(ctl.shadow), "readiness", return_value=ready):
        missing._shadow_repairs(ctl)
    assert registry.async_get_issue(DOMAIN, learning_id) is None
    issue = registry.async_get_issue(DOMAIN, ready_id)
    assert issue is not None
    assert issue.is_fixable

    flow = await async_create_fix_flow(hass, issue.issue_id, issue.data)
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["type"] is FlowResultType.FORM
    assert entry.options["mode"] == "shadow"  # asking changes nothing
    result = await flow.async_step_init({})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.options["mode"] == "control"
    assert entry.runtime_data.shadow is None


async def test_switch_flow_for_a_removed_system_aborts(hass: HomeAssistant) -> None:
    from custom_components.cloudless_multiroom_thermostat.repairs import async_create_fix_flow

    flow = await async_create_fix_flow(hass, "shadow_ready_x", {"entry_id": "gone", "key": "shadow_ready"})
    flow.hass = hass
    result = await flow.async_step_init()
    assert result["reason"] == "system_gone"


async def test_repairs_go_when_back_in_control(hass: HomeAssistant, shadow) -> None:
    from custom_components.cloudless_multiroom_thermostat import missing

    entry, _sent = shadow
    ctl = entry.runtime_data
    missing._shadow_repairs(ctl)
    registry = ir.async_get(hass)
    assert registry.async_get_issue(DOMAIN, f"shadow_learning_{entry.entry_id}") is not None
    with patch.object(ctl, "shadow", None):
        missing._shadow_repairs(ctl)
    assert registry.async_get_issue(DOMAIN, f"shadow_learning_{entry.entry_id}") is None


def test_guided_forms_hide_the_gains() -> None:
    from custom_components.cloudless_multiroom_thermostat import config_flow as cf

    assert cf.asks_gains({}) is True
    assert cf.asks_gains({"guided_start": True}) is False
    gains = {str(k) for k in cf.GAINS}

    def advanced(schema) -> set[str]:
        section = next(v for k, v in schema.schema.items() if str(k) == "advanced")
        return {str(k) for k in section.schema.schema}

    assert gains & advanced(cf.room_schema())
    assert not gains & advanced(cf.room_schema(gains=False))
    assert gains & {str(k) for k in cf.flow_schema("switch")}
    assert not gains & {str(k) for k in cf.flow_schema("switch", gains=False)}


async def test_report_counts_a_room_at_target_that_still_asks_for_flow(hass: HomeAssistant, shadow) -> None:
    """No winner, but the flow PID keeps asking (#544): that is "would heat" too (#562)."""
    entry, _sent = shadow
    ctl = entry.runtime_data
    assert ctl.winner.room_id is None
    with patch.object(type(ctl), "driving_room_id", new_callable=PropertyMock, return_value="living"):
        assert ctl.shadow.sample().shadow
    assert not ctl.shadow.sample().shadow
