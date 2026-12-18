"""Shadow mode (#282): the full logic runs next to the current heating, nothing is written, and it is compared."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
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

from .test_integration import HALLWAY, LIVING, OFFICE, SYSTEM, TRV_ATTRS, _states, _tick

WRITES = (
    ("climate", "set_temperature"),
    ("climate", "set_hvac_mode"),
    ("number", "set_value"),
    ("homeassistant", "turn_on"),
    ("homeassistant", "turn_off"),
)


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
