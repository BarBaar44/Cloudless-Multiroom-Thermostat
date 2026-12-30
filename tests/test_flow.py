"""Flow from the integration (#82, #202 to #204): a PID per room, the highest request goes to the boiler."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import PropertyMock, patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN, WRITE_GRACE_S
from custom_components.cloudless_multiroom_thermostat.flow import MAX_DT_S, PidState, reset, step

from .test_integration import HALLWAY, LIVING, OFFICE, SYSTEM, TRV_ATTRS, _states

GAINS = (70.0, 0.3, 0.0)


# ------------------------------------------------------------- pure rules
def test_proportional_and_integral_in_flow_degrees() -> None:
    s = PidState()
    assert step(s, GAINS, 20.0, 19.5, 55.0, 0.0) == 35.0  # 70 x 0.5, no time yet
    out = step(s, GAINS, 20.0, 19.5, 55.0, 60.0)
    assert s.integral == pytest.approx(0.3 * 0.5 * 60)
    assert out == pytest.approx(35.0 + 9.0)


def test_heat_only_and_capped_at_the_limit() -> None:
    s = PidState()
    assert step(s, GAINS, 20.0, 21.0, 55.0, 0.0) == 0.0  # above target: no negative flow
    step(s, GAINS, 20.0, 21.0, 55.0, 60.0)
    assert s.integral == 0.0  # never below 0
    s = PidState()
    assert step(s, GAINS, 20.0, 18.0, 40.0, 0.0) == 40.0  # 140 capped
    step(s, GAINS, 20.0, 18.0, 40.0, 60.0)
    assert s.integral == 0.0  # anti-windup: no build-up at the limit


def test_derivative_damps_a_fast_rise_and_long_gaps_count_less() -> None:
    s = PidState()
    step(s, (70.0, 0.0, 600.0), 20.0, 19.0, 80.0, 0.0)
    out = step(s, (70.0, 0.0, 600.0), 20.0, 19.1, 80.0, 60.0)
    assert out == pytest.approx(70 * 0.9 - 600 * 0.1 / 60)
    s = PidState()
    step(s, GAINS, 20.0, 19.0, 200.0, 0.0)
    step(s, GAINS, 20.0, 19.0, 200.0, 3600.0)  # a restart: an hour counts as MAX_DT_S
    assert s.integral == pytest.approx(0.3 * 1.0 * MAX_DT_S)
    reset(s)
    assert (s.integral, s.last_t) == (0.0, None)


def test_the_floor_starts_a_request_there_and_below_it_is_off() -> None:
    """#355: a request below the return temperature doesn't fire the boiler."""
    s = PidState()
    # 0.1 below target: 7 by P alone, lifted to the floor
    assert step(s, GAINS, 20.0, 19.9, 40.0, 0.0, 30.0) == 30.0
    assert s.integral == pytest.approx(23.0)
    # Still below target: it grows from the floor
    assert step(s, GAINS, 20.0, 19.9, 40.0, 60.0, 30.0) == pytest.approx(30.0 + 0.3 * 0.1 * 60)
    # Over target: the integral runs down, and under the floor it is off, not 5 or 15
    outs = [step(s, GAINS, 20.0, 20.2, 40.0, 60.0 * i, 30.0) for i in range(2, 6)]
    assert outs[-1] == 0.0
    assert all(o == 0.0 or o >= 30.0 for o in outs)
    # Below target again: back at the floor at once
    assert step(s, GAINS, 20.0, 19.95, 40.0, 600.0, 30.0) == 30.0
    # A floor above the limit is the limit: on/off at the limit
    s = PidState()
    assert step(s, GAINS, 20.0, 19.9, 40.0, 0.0, 45.0) == 40.0
    # No floor: as before
    assert step(PidState(), GAINS, 20.0, 19.9, 40.0, 0.0) == pytest.approx(7.0)


# ------------------------------------------------------------ in the house
def test_no_floor_lift_within_the_rounding_of_at_target() -> None:
    """0.04 below counts as at target, as for the winner: no new request at the floor (#553)."""
    assert step(PidState(), (70.0, 0.3, 0.0), 19.0, 18.96, 60.0, 0.0, floor=28.0) == 0.0
    assert step(PidState(), (70.0, 0.3, 0.0), 19.0, 18.9, 60.0, 0.0, floor=28.0) == 28.0


async def _house(hass: HomeAssistant, options: dict, data: dict | None = None) -> MockConfigEntry:
    _states(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data={**SYSTEM, **(data or {})},
        options={"flow_from_integration": True, **options},
        subentries_data=[
            ConfigSubentryData(data=room, subentry_type="room", title=room["name"], unique_id=None)
            for room in (LIVING, OFFICE, HALLWAY)
        ],
    )
    entry.add_to_hass(hass)

    async def _fake_call(self, domain, service, data, key=None):
        return None

    with patch("custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call", _fake_call):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _record(hass: HomeAssistant, domain: str, service: str) -> list[ServiceCall]:
    calls: list[ServiceCall] = []

    async def _handler(call: ServiceCall) -> None:
        calls.append(call)

    hass.services.async_register(domain, service, _handler)
    return calls


async def _heat(hass: HomeAssistant, entity: str, target: float) -> None:
    ctl = next(iter(hass.config_entries.async_entries(DOMAIN))).runtime_data
    room = next(r for r in ctl.rooms.values() if f"climate.{r.name.lower()}" == entity)
    ctl.set_room_state(room.room_id, hvac_on=True, target=target, preset=None)
    await ctl._async_apply()
    await hass.async_block_till_done()


async def test_thermostat_yaml_gets_the_highest_request(hass: HomeAssistant) -> None:
    hass.states.async_set("number.flow_setpoint", "0", {"min": 0, "max": 80, "step": 0.5})
    hass.states.async_set("switch.flow_mode", "off")
    values = _record(hass, "number", "set_value")
    entry = await _house(hass, {"flow_setpoint_entity": "number.flow_setpoint", "flow_mode_switch": "switch.flow_mode"})
    ctl = entry.runtime_data
    # The switch platform is set up with the integration: record its calls from here
    mode = _record(hass, "switch", "turn_on")
    off = _record(hass, "switch", "turn_off")
    await ctl.flow.async_mode(True)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in mode] == ["switch.flow_mode"]
    await _heat(hass, "climate.living", 19.0)  # living 18.0: 70 x 1 = 70, capped at 55
    await _heat(hass, "climate.office", 18.0)  # office 17.0: 55 too
    flow = [c.data["value"] for c in values if c.data["entity_id"] == "number.flow_setpoint"]
    assert flow[-1] == 55.0
    living = hass.states.get("climate.living").attributes["flow"]
    assert living["request"] == 55.0
    assert living["kp"] == 70.0
    # Living close to target, office not: office's request wins
    hass.states.async_set("sensor.living_temp", "18.9", {"device_class": "temperature"})
    hass.states.async_set("sensor.office_temp", "17.8", {"device_class": "temperature"})
    await ctl._async_apply()
    await hass.async_block_till_done()
    assert ctl.flow.request == pytest.approx(min(70 * 0.2 + ctl.flow.states[ctl.flow.driver].integral, 55), abs=0.1)
    assert hass.states.get("climate.office").attributes["flow"]["sets_the_flow"] is True
    # Sent again every minute, also unchanged (the firmware's fail safe needs it)
    before = len(values)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=1, seconds=5))
    await hass.async_block_till_done()
    ctl.flow._sent = (ctl.flow._sent[0], ctl.flow._sent[1] - 60)
    await ctl._async_flow_tick()
    assert len(values) > before
    # Everybody off: 0
    for room in ctl.rooms.values():
        ctl.set_room_state(room.room_id, hvac_on=False)
    await ctl._async_apply()
    await hass.async_block_till_done()
    assert values[-1].data["value"] == 0.0
    # Unload: 0 and the thermostat back on its own PID
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert [c.data["entity_id"] for c in off] == ["switch.flow_mode"]


async def test_the_floor_follows_the_return_and_the_minimum_flow(hass: HomeAssistant) -> None:
    hass.states.async_set("number.flow_setpoint", "0")
    hass.states.async_set("sensor.return_temp", "33.0")
    entry = await _house(hass, {"flow_setpoint_entity": "number.flow_setpoint", "learn_return": "sensor.return_temp"})
    ctl = entry.runtime_data
    assert ctl.flow.floor() == 33.0
    hass.states.async_set("sensor.return_temp", "70.0")
    assert ctl.flow.floor() == 55.0  # never above the limit
    hass.states.async_set("sensor.return_temp", "unavailable")
    assert ctl.flow.floor() == 0.0
    with patch.object(
        type(ctl),
        "settings",
        new_callable=PropertyMock,
        return_value={**ctl.settings, "flow_floor_return": False, "flow_min_temperature": 28.0},
    ):
        hass.states.async_set("sensor.return_temp", "33.0")
        assert ctl.flow.floor() == 28.0
    await _heat(hass, "climate.living", 18.1)  # living 18.0: 7 by P, lifted to the return
    assert ctl.flow.request == 33.0
    assert hass.states.get("climate.living").attributes["flow"]["floor"] == 33.0


async def test_a_room_with_its_own_gains_and_one_that_heats_along(hass: HomeAssistant) -> None:
    hass.states.async_set("number.flow_setpoint", "0")
    _record(hass, "number", "set_value")
    entry = await _house(hass, {"flow_setpoint_entity": "number.flow_setpoint", "flow_max_temperature": 80})
    ctl = entry.runtime_data
    living = next(r for r in ctl.rooms.values() if r.name == "Living")
    living.config["flow_kp"] = 20.0
    hall = next(r for r in ctl.rooms.values() if r.name == "Hallway")
    hall.config["drives_heat_source"] = False
    await _heat(hass, "climate.living", 19.0)  # 1 °C below: 20
    await _heat(hass, "climate.hallway", 21.0)  # 7 °C below, but heats along only
    assert ctl.flow.request == 20.0
    assert ctl.flow.gains(living) == (20.0, 0.3, 0.0)
    assert hass.states.get("climate.hallway").attributes["flow"]["request"] == 0.0


async def test_diyless_manual_climate(hass: HomeAssistant) -> None:
    hass.states.async_set("climate.diyless_manual", "off", {"temperature": 40})
    entry = await _house(hass, {"flow_setpoint_entity": "climate.diyless_manual"})
    # The climate platform is set up with the integration: record its calls from here
    temps = _record(hass, "climate", "set_temperature")
    modes = _record(hass, "climate", "set_hvac_mode")
    await _heat(hass, "climate.living", 19.0)
    sent = [c.data for c in temps if c.data["entity_id"] == "climate.diyless_manual"]
    assert sent[-1]["temperature"] == 55.0
    assert sent[-1]["hvac_mode"] == "heat"
    ctl = entry.runtime_data
    for room in ctl.rooms.values():
        ctl.set_room_state(room.room_id, hvac_on=False)
    await ctl._async_apply()
    await hass.async_block_till_done()
    assert modes[-1].data == {"entity_id": "climate.diyless_manual", "hvac_mode": "off"}


async def test_opentherm_gateway_control_setpoint(hass: HomeAssistant) -> None:
    gw = MockConfigEntry(domain="opentherm_gw", data={"id": "gw1", "device": "socket://otgw:25238"})
    gw.add_to_hass(hass)
    er.async_get(hass).async_get_or_create(
        "climate", "opentherm_gw", "gw1-thermostat", config_entry=gw, suggested_object_id="otgw"
    )
    hass.states.async_set("climate.otgw", "heat", {"temperature": 10})
    calls = _record(hass, "opentherm_gw", "set_control_setpoint")
    entry = await _house(hass, {}, {"heat_source_type": "otgw", "heat_source_entity": "climate.otgw"})
    await _heat(hass, "climate.living", 19.0)
    assert calls[-1].data == {"gateway_id": "gw1", "temperature": 55.0}
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert calls[-1].data == {"gateway_id": "gw1", "temperature": 0.0}  # hands control back


async def test_off_by_default_and_not_for_a_relay(hass: HomeAssistant) -> None:
    entry = await _house(hass, {"flow_from_integration": False})
    assert entry.runtime_data.flow.enabled is False
    assert "flow" not in hass.states.get("climate.living").attributes


# ------------------------------------------------- PID advice on its own gains (#297)
def test_limits_on_the_integration_scale() -> None:
    from custom_components.cloudless_multiroom_thermostat.learning import progress, tuner_core

    # The firmware limits times the flow limit, whatever the limit
    assert tuner_core.limits("kp", 40.0, tuner_core.SCHEMA_FLOW) == (30.0, 150.0)
    assert tuner_core.limits("ki", None, tuner_core.SCHEMA_FLOW) == (0.05, 1.0)
    assert tuner_core.limits("kp", 40.0, 3) == (0.75, 3.75)
    # Same controller as 1.75 at a 40 degC limit: no change in effective gains
    flow = {"schema": tuner_core.SCHEMA_FLOW, "max_ch": 40.0, "params": {"kp": 70.0, "ki": 0.3, "kd": 0.0}}
    firmware = {"schema": 3, "max_ch": 40.0, "params": {"kp": 1.75, "ki": 0.0075, "kd": 0.0}}
    assert progress.effective_gains(flow) == progress.effective_gains(firmware)


async def _advised_house(hass: HomeAssistant, tmp_path, own_kp: float | None = None):
    hass.config.config_dir = str(tmp_path)
    entry = await _house(hass, {"learning": True, "learn_auto_apply": True})
    living = next(s.subentry_id for s in entry.subentries.values() if s.title == "Living")
    if own_kp is not None:
        sub = entry.subentries[living]
        hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, "flow_kp": own_kp})
    hass.config_entries.async_update_entry(entry, options={**entry.options, "learn_room": living})
    await hass.async_block_till_done()
    return entry, living


async def test_advice_runs_on_the_followed_rooms_gains(hass: HomeAssistant, tmp_path) -> None:
    entry, _living = await _advised_house(hass, tmp_path, own_kp=60.0)
    runner = entry.runtime_data.learning
    assert runner._pid_unsupported is None
    assert runner._auto_on
    assert runner._params() == {"kp": 60.0, "ki": 0.3, "kd": 0.0}  # its own Kp, the system's Ki
    other = next(r.room_id for r in entry.runtime_data.rooms.values() if r.name == "Office")
    assert runner._params(other) == {"kp": 70.0, "ki": 0.3, "kd": 0.0}
    rec = {"param": "kp", "old": 60.0, "new": 66.3, "why": "slow", "at_limit": False, "schema": 4, "max_ch": 40.0}
    assert runner._round_to_step(rec)["new"] == 66.5
    rec = {"param": "ki", "old": 0.3, "new": 0.27, "why": "overshoot", "at_limit": False, "schema": 4}
    assert runner._round_to_step(rec)["new"] == 0.27


async def test_auto_apply_writes_the_gain_without_a_reload(hass: HomeAssistant, tmp_path) -> None:
    """The Ki of the system and the room's own Kp are saved where they come from; nothing reloads."""
    entry, _living = await _advised_house(hass, tmp_path, own_kp=60.0)
    ctl = entry.runtime_data
    runner = ctl.learning
    assert await runner._async_write_param("ki", 0.27)
    assert await runner._async_write_param("kp", 66.0)
    await hass.async_block_till_done()
    assert entry.runtime_data is ctl  # not reloaded
    assert ctl.learning is runner
    assert ctl.skip_reloads == 0
    assert entry.options["flow_ki"] == 0.27
    assert entry.subentries[_living].data["flow_kp"] == 66.0
    assert ctl.flow.gains(ctl.rooms[_living]) == (66.0, 0.27, 0.0)
    assert not ctl.flow.set_gain(ctl.rooms[_living], "kp", 66.0)  # unchanged: nothing saved


async def test_a_warm_up_records_the_integration_scale(hass: HomeAssistant, tmp_path) -> None:
    from custom_components.cloudless_multiroom_thermostat.learning import store, tuner_core

    entry, living = await _advised_house(hass, tmp_path)
    runner = entry.runtime_data.learning
    now = dt_util.now()
    sample = {
        "t": now.isoformat(),
        "target": 20.0,
        "room": 18.0,
        "area": "Living",
        "flame": True,
        "dhw": False,
        "water": 45.0,
        "ret": 35.0,
        "max_ch": 40.0,
        "flow_req": 40.0,
        "people": 2,
        "outdoor": 5.0,
        "integral": None,
        "garden_paused": False,
        "gas": None,
        "rooms": {},
    }
    runner._episode = {
        "samples": [dict(sample) for _ in range(5)],
        "reason": "cooled_down",
        "reached": None,
        "room_id": living,
    }
    await runner._async_finish([])
    record = store.read_episodes(runner.f_episodes)[-1]
    assert record["schema"] == tuner_core.SCHEMA_FLOW
    assert record["flow_req_source"] == "integration"
    assert record["params"] == {"kp": 70.0, "ki": 0.3, "kd": 0.0}


async def test_learning_samples_the_request_the_integration_sends(hass: HomeAssistant, tmp_path) -> None:
    """#353: not the firmware's own request sensor, which stays at the flow limit in flow mode."""
    entry, _living = await _advised_house(hass, tmp_path)
    ctl = entry.runtime_data
    hass.states.async_set("sensor.flow_request", "40.0")
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "learn_flow_request": "sensor.flow_request"}
    )
    await hass.async_block_till_done()
    ctl = entry.runtime_data
    ctl.flow.request = 4.3
    assert ctl.learning._sample()["flow_req"] == 4.3


async def test_per_room_advice_waits_for_warm_ups_on_the_integrations_pid(hass: HomeAssistant, tmp_path) -> None:
    """#354: a room with only firmware warm-ups says so instead of a range error."""
    entry, living = await _advised_house(hass, tmp_path)
    runner = entry.runtime_data.learning
    warm_up = {
        "valid": True,
        "room_id": living,
        "room_class": "living",
        "outdoor_band": "0_8",
        "max_ch": 40.0,
        "overshoot": 0.8,
        "flame_starts_per_hour": 1,
        "undershoot": 0.0,
        "rise_min": 15,
        "start_temp": 17.0,
        "target": 20.0,
        "schema": 3,
    }
    runner._per_room = runner._advice_per_room([warm_up] * 3)
    advice = runner._per_room_attr()[0]["advice"]
    assert advice == "no warm-ups with the integration's PID yet (3 with the thermostat's PID)"
    runner._per_room = runner._advice_per_room([warm_up] * 2 + [{**warm_up, "schema": 4}])
    assert runner._per_room_attr()[0]["advice"].startswith("1 warm-up with the integration's PID yet")


# ------------------------------------------------- edge cases (quality scale test-coverage)
async def test_bad_numbers_fall_back_and_a_known_gain_is_not_written_again(hass: HomeAssistant) -> None:
    hass.states.async_set("number.flow_setpoint", "0")
    hass.states.async_set("sensor.max_ch", "not a number")
    entry = await _house(
        hass, {"flow_setpoint_entity": "number.flow_setpoint", "flow_kp": "abc", "learn_max_ch": "sensor.max_ch"}
    )
    ctl = entry.runtime_data
    living = next(r for r in ctl.rooms.values() if r.name == "Living")
    assert ctl.flow.gains(living)[0] == 70.0  # "abc" is no gain: the default
    assert ctl.flow.limit() == 55.0  # no number from the entity: the setting
    assert ctl.flow.set_gain(None, "kp", 30.0) is True
    await hass.async_block_till_done()
    assert ctl.flow.set_gain(None, "kp", 30.0) is False


async def test_a_room_that_is_gone_loses_its_pid(hass: HomeAssistant) -> None:
    hass.states.async_set("number.flow_setpoint", "0")
    entry = await _house(hass, {"flow_setpoint_entity": "number.flow_setpoint"})
    ctl = entry.runtime_data
    ctl.flow.states["gone"] = PidState()
    ctl.flow.update([])
    assert "gone" not in ctl.flow.states


async def test_nothing_written_without_a_target_to_write_to(hass: HomeAssistant, caplog) -> None:
    # Unavailable setpoint: skipped
    hass.states.async_set("number.flow_setpoint", "unavailable")
    values = _record(hass, "number", "set_value")
    entry = await _house(hass, {"flow_setpoint_entity": "number.flow_setpoint"})
    ctl = entry.runtime_data
    await ctl.flow._async_write(40.0)
    assert values == []
    # A failing call (here: no such service) is logged, not raised
    hass.states.async_set("input_number.flow", "0")
    other = {**ctl.settings, "flow_setpoint_entity": "input_number.flow"}
    with patch.object(type(ctl), "settings", new_callable=PropertyMock, return_value=other):
        await ctl.flow._async_write(40.0)
    assert "input_number.set_value failed" in caplog.text
    # OpenTherm Gateway without a gateway entry: warned, nothing sent
    otgw = {**ctl.settings, "heat_source_type": "otgw", "heat_source_entity": "climate.unknown_otgw"}
    with patch.object(type(ctl), "settings", new_callable=PropertyMock, return_value=otgw):
        assert ctl.flow.otgw_gateway_id() is None
        await ctl.flow._async_write(40.0)
    assert "no OpenTherm Gateway id found" in caplog.text


async def test_the_room_that_sets_the_flow_is_shown_driving(hass: HomeAssistant) -> None:
    """A tie at the flow limit stays with the winner; a higher request from other gains drives (#342)."""
    hass.states.async_set("number.flow_setpoint", "0")
    _record(hass, "number", "set_value")
    entry = await _house(hass, {"flow_setpoint_entity": "number.flow_setpoint"})
    ctl = entry.runtime_data
    await _heat(hass, "climate.living", 19.0)  # 1 °C below: capped at 55
    await _heat(hass, "climate.office", 19.0)  # 2 °C below: the winner, capped at 55 too
    office = hass.states.get("climate.office").attributes
    assert ctl.winner.name == "Office"
    assert office["flow"]["sets_the_flow"] is True  # not Living, first in the list
    assert office["is_winner"] is True
    assert office["role"] == "winner"
    assert hass.states.get("climate.living").attributes["flow"]["sets_the_flow"] is False

    # Office's own gains ask less than Living: Living drives, and the card says so
    next(r for r in ctl.rooms.values() if r.name == "Office").config["flow_kp"] = 5.0
    await ctl._async_apply()
    await hass.async_block_till_done()
    living = hass.states.get("climate.living").attributes
    assert ctl.winner.name == "Office"  # the largest gap
    assert living["flow"]["sets_the_flow"] is True
    assert living["is_winner"] is True
    assert living["role"] == "winner"
    office = hass.states.get("climate.office").attributes
    assert office["is_winner"] is False
    assert office["role"] != "winner"


async def _at_target_with_flow(hass: HomeAssistant, options: dict | None = None) -> MockConfigEntry:
    """Living warms up to 19 °C and reaches it: its flow PID keeps asking, no room has a gap."""
    hass.states.async_set("number.flow_setpoint", "0")
    _record(hass, "number", "set_value")
    entry = await _house(hass, {"flow_setpoint_entity": "number.flow_setpoint", **(options or {})})
    ctl = entry.runtime_data
    await _heat(hass, "climate.office", 16.0)  # above its target
    await _heat(hass, "climate.hallway", 16.0)  # 2 °C below, heats along only
    await _heat(hass, "climate.living", 19.0)
    living = next(r for r in ctl.rooms.values() if r.name == "Living")
    ctl.flow.states[living.room_id].integral = 40.0  # built up while warming
    hass.states.async_set("sensor.living_temp", "19.0", {"device_class": "temperature"})
    await hass.async_block_till_done()
    await ctl._async_apply()
    await hass.async_block_till_done()
    assert ctl.winner.room_id is None
    assert ctl.flow.request > 0
    return entry


async def test_a_room_at_target_that_sets_the_flow_keeps_its_valves_open(hass: HomeAssistant) -> None:
    """No winner at target, but the flow PID still asks: that room drives the boiler (#544)."""
    sent: dict[str, float] = {}

    async def _keep(self, entity_id, target, is_winner, buffer, force) -> None:
        sent[entity_id] = target + (buffer if is_winner else 0.0)

    with patch("custom_components.cloudless_multiroom_thermostat.control.trvs.TrvControl.sync", _keep):
        entry = await _at_target_with_flow(hass)
    assert sent["climate.trv_living"] == 20.0  # the target plus the buffer: it stays open
    assert sent["climate.trv_office"] == 16.0
    living = hass.states.get("climate.living").attributes
    assert living["role"] == "winner"
    assert {"winner", "overshoot_buffer"} <= set(living["decision"]["adjustments"])
    hallway = hass.states.get("climate.hallway")
    assert hallway.attributes["role"] == "passenger"  # heating along, not waiting
    assert hallway.attributes["hvac_action"] == "heating"
    assert entry.runtime_data.source_running()


async def test_a_flow_request_at_target_stops_when_every_valve_is_closed(hass: HomeAssistant) -> None:
    """Closed-valve protection counts the flow request too, not only the winner (#544)."""
    entry = await _at_target_with_flow(hass, {"closed_valve_delay": 0})
    ctl = entry.runtime_data
    for name in ("living", "office", "hallway"):
        hass.states.async_set(f"climate.trv_{name}", "heat", {**TRV_ATTRS, "hvac_action": "idle"})
    await hass.async_block_till_done()
    await ctl._async_apply()
    await hass.async_block_till_done()
    assert ctl.valve_guard.stopped
    assert ctl.flow.request == 0.0


async def test_the_closed_valve_stop_holds_while_a_room_is_just_below_target(hass: HomeAssistant) -> None:
    """No winner 0.04 below target: the stop must not clear itself by taking the flow request away (#553)."""
    entry = await _at_target_with_flow(hass, {"closed_valve_delay": 0})
    ctl = entry.runtime_data
    hass.states.async_set("sensor.living_temp", "18.96", {"device_class": "temperature"})
    for name in ("living", "office", "hallway"):
        hass.states.async_set(f"climate.trv_{name}", "heat", {**TRV_ATTRS, "hvac_action": "idle"})
    await hass.async_block_till_done()
    for _ in range(3):
        await ctl._async_apply()
        await ctl._async_flow_tick()
        await hass.async_block_till_done()
        assert ctl.winner.room_id is None
        assert ctl.valve_guard.stopped
        assert ctl.flow.request == 0.0

    hass.states.async_set("sensor.living_temp", "19.0", {"device_class": "temperature"})
    await hass.async_block_till_done()
    await ctl._async_apply()
    assert not ctl.valve_guard.stopped
    assert ctl.flow.request == 0.0  # nobody asks: nothing comes back with the stop gone


async def test_a_flow_tick_that_changes_the_driving_room_recomputes(hass: HomeAssistant) -> None:
    """The TRVs and the guard follow a room that starts or stops setting the flow between recomputes (#544)."""
    entry = await _at_target_with_flow(hass)
    ctl = entry.runtime_data
    with patch.object(ctl, "request_recompute") as recompute:
        await ctl._async_flow_tick()
        recompute.assert_not_called()
        for state in ctl.flow.states.values():
            state.integral = 0.0
        await ctl._async_flow_tick()
    recompute.assert_called_once()
    assert ctl.driving_room_id is None


async def test_learning_samples_ch_active_only_with_a_sensor(hass: HomeAssistant, tmp_path) -> None:
    """#466: the boiler's circulation is recorded when a CH active sensor is set, else the field is absent."""
    entry, _living = await _advised_house(hass, tmp_path)
    runner = entry.runtime_data.learning
    hass.states.async_set("binary_sensor.ch_active", "on")
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "learn_ch_active": "binary_sensor.ch_active"}
    )
    await hass.async_block_till_done()
    runner = entry.runtime_data.learning
    assert runner._sample()["ch_active"] is True
    hass.states.async_set("binary_sensor.ch_active", "off")
    assert runner._sample()["ch_active"] is False
    hass.config_entries.async_update_entry(entry, options={**entry.options, "learn_ch_active": None})
    await hass.async_block_till_done()
    assert "ch_active" not in entry.runtime_data.learning._sample()


async def test_the_mode_switch_comes_back_on_and_a_repair_says_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("number.flow_setpoint", "0")
    hass.states.async_set("switch.flow_mode", "unavailable")
    _record(hass, "number", "set_value")
    entry = await _house(hass, {"flow_setpoint_entity": "number.flow_setpoint", "flow_mode_switch": "switch.flow_mode"})
    ctl = entry.runtime_data
    mode = _record(hass, "switch", "turn_on")
    issue_id = f"flow_mode_off_{entry.entry_id}"
    registry = ir.async_get(hass)
    # Reachable only after the start: turned on then, no repair while it confirms
    hass.states.async_set("switch.flow_mode", "off")
    await hass.async_block_till_done()
    await ctl._async_apply()
    assert [c.data["entity_id"] for c in mode] == ["switch.flow_mode"]
    assert registry.async_get_issue(DOMAIN, issue_id) is None
    hass.states.async_set("switch.flow_mode", "on")
    await hass.async_block_till_done()
    # Switched off by hand: said, not turned on again
    freezer.tick(timedelta(seconds=WRITE_GRACE_S + 1))
    hass.states.async_set("switch.flow_mode", "off")
    await hass.async_block_till_done()
    await ctl._async_apply()
    assert len(mode) == 1
    assert registry.async_get_issue(DOMAIN, issue_id) is not None
    hass.states.async_set("switch.flow_mode", "on")
    await hass.async_block_till_done()
    await ctl._async_apply()
    assert registry.async_get_issue(DOMAIN, issue_id) is None


@pytest.mark.parametrize(("mode", "raised"), [("control", True), ("shadow", False)])
async def test_a_repair_while_the_thermostat_is_off(hass: HomeAssistant, mode: str, raised: bool) -> None:
    entry = await _house(hass, {"flow_from_integration": False, "mode": mode})
    ctl = entry.runtime_data
    source = ctl.settings["heat_source_entity"]
    issue_id = f"heat_source_off_{entry.entry_id}"
    registry = ir.async_get(hass)
    calls = _record(hass, "climate", "set_hvac_mode")
    hass.states.async_set(source, "off", {"temperature": 7})
    await hass.async_block_till_done()
    await ctl._async_apply()
    assert (registry.async_get_issue(DOMAIN, issue_id) is not None) is raised
    assert calls == []  # never switched on by the integration
    hass.states.async_set(source, "heat", {"temperature": 7})
    await hass.async_block_till_done()
    await ctl._async_apply()
    assert registry.async_get_issue(DOMAIN, issue_id) is None
