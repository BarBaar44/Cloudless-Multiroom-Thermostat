"""A room's pump switch for floor heating, and its weekly run (#324)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.cloudless_multiroom_thermostat.logic import RoomDemand, pump_should_run

from . import test_integration
from .test_integration import SENSOR_STEP, _heat, _room_step, _tick, fake_clock

setup = test_integration.setup
PUMP = "switch.floor_pump"


@pytest.fixture(autouse=True)
def daytime():
    with patch("custom_components.cloudless_multiroom_thermostat.control.valves.quiet_hour", lambda _now: True):
        yield


def test_pump_follows_the_room_with_hysteresis() -> None:
    def demand(current: float, heating: bool = True, drives: bool = True) -> RoomDemand:
        return RoomDemand("r", "Room", heating, 19.0, current, drives)

    assert pump_should_run(demand(18.5), False, 0.3)
    assert not pump_should_run(demand(18.8), False, 0.3)  # not yet below the hysteresis
    assert pump_should_run(demand(18.8), True, 0.3)  # running: keeps on up to the target
    assert not pump_should_run(demand(19.0), True, 0.3)
    assert pump_should_run(demand(18.0, drives=False), False, 0.3)  # heating along counts too
    assert not pump_should_run(demand(18.0, heating=False), True, 0.3)
    assert not pump_should_run(RoomDemand("r", "Room", True, 19.0, None), True, 0.3)  # no temperature: off


async def _pump_on(hass: HomeAssistant, entry, room: str = "Office", **extra) -> None:
    hass.states.async_set(PUMP, "off")
    sub = next(s for s in entry.subentries.values() if s.title == room)
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, "pump_switch": PUMP, **extra})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)


async def test_pump_runs_while_the_room_asks_for_heat(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    await _pump_on(hass, entry)
    assert calls.last(PUMP) is None  # room off, pump already off: nothing sent

    await _heat(hass, "climate.office")  # 18 vs 17
    assert calls.last(PUMP)[0] == "turn_on"
    hass.states.async_set(PUMP, "on")
    await _tick(hass)
    assert "Office pump" in entry.runtime_data.inputs.names.values()

    hass.states.async_set("sensor.office_temp", "18.0", {"device_class": "temperature"})
    await _tick(hass)
    assert calls.last(PUMP)[0] == "turn_off"  # at target


async def test_pump_runs_for_a_room_that_heats_along(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    await _pump_on(hass, entry, "Hallway")
    await _heat(hass, "climate.hallway")  # 18 vs 14, never drives the boiler
    assert hass.states.get("sensor.heating_winning_room").state == "Off"
    assert calls.last(PUMP)[0] == "turn_on"


@pytest.mark.parametrize("asking", ["office", "living"])  # first and last room in the recompute
async def test_shared_pump_is_on_while_any_room_needs_it(hass: HomeAssistant, setup, asking: str) -> None:
    entry, calls = setup
    await _pump_on(hass, entry, "Office")
    await _pump_on(hass, entry, "Living")

    await _heat(hass, f"climate.{asking}")
    assert calls.last(PUMP)[0] == "turn_on"
    hass.states.async_set(PUMP, "on")
    calls.clear()
    await _tick(hass)
    assert calls.last(PUMP) is None  # the other room doesn't switch it off again (#551)

    mode = {"entity_id": f"climate.{asking}", "hvac_mode": "off"}
    await hass.services.async_call("climate", "set_hvac_mode", mode)
    await _tick(hass)
    assert calls.last(PUMP)[0] == "turn_off"  # no room needs it


async def test_weekly_run_without_valve_exercise(hass: HomeAssistant, setup, freezer) -> None:
    entry, calls = setup
    await _pump_on(hass, entry, pump_weekly_run=True)
    ctl = entry.runtime_data
    office = next(r for r in ctl.rooms.values() if r.name == "Office")
    assert ctl.exercise.room_id == office.room_id  # the only room with something to exercise
    assert calls.last(PUMP)[0] == "turn_on"
    assert calls.last("climate.trv_office")[1]["temperature"] == 30.0  # water has a way through
    assert hass.states.get("sensor.heating_winning_room").state == "Off"  # the boiler stays off
    # The card says why the floor runs: the weekly run, not a valve exercise
    adjustments = hass.states.get("climate.office").attributes["decision"]["adjustments"]
    assert "pump_run" in adjustments
    assert "valve_exercise" not in adjustments
    hass.states.async_set(PUMP, "on")

    freezer.tick(timedelta(minutes=4))
    await _tick(hass)
    assert PUMP in ctl.exercise.last
    assert "climate.trv_office" not in ctl.exercise.last  # valve exercise itself is off
    assert ctl.exercise.room_id is None
    assert calls.last(PUMP)[0] == "turn_off"


async def test_heat_asked_stops_the_weekly_run(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    await _pump_on(hass, entry, pump_weekly_run=True)
    hass.states.async_set(PUMP, "on")
    await _heat(hass, "climate.living")
    ctl = entry.runtime_data
    assert ctl.exercise.room_id is None
    assert PUMP not in ctl.exercise.last
    assert calls.last(PUMP)[0] == "turn_off"  # Office itself doesn't ask


async def test_pump_that_ran_needs_no_weekly_run(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    hass.states.async_set(PUMP, "on")
    sub = next(s for s in entry.subentries.values() if s.title == "Office")
    hass.config_entries.async_update_subentry(
        entry, sub, data={**sub.data, "pump_switch": PUMP, "pump_weekly_run": True}
    )
    await _heat(hass, "climate.office")  # the pump runs for heat
    ctl = entry.runtime_data
    assert PUMP in ctl.exercise.last
    first = ctl.exercise.last[PUMP]
    await _tick(hass)
    assert ctl.exercise.last[PUMP] == first  # saved at most once an hour

    await hass.services.async_call("climate", "set_hvac_mode", {"entity_id": "climate.office", "hvac_mode": "off"})
    await _tick(hass)
    assert ctl.exercise.room_id is None  # ran this week: nothing to do


async def test_no_weekly_run_by_default(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    await _pump_on(hass, entry)
    assert entry.runtime_data.exercise.room_id is None


async def test_room_form_sets_and_clears_the_pump(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    office = next(s for s in entry.subentries.values() if s.title == "Office")
    flows = hass.config_entries.subentries
    for sensors, expected in (
        ({**SENSOR_STEP, "pump": {"pump_switch": PUMP, "pump_return_sensor": "sensor.floor_return"}}, PUMP),
        (SENSOR_STEP, None),
    ):
        result = await entry.start_subentry_reconfigure_flow(hass, office.subentry_id)
        result = await flows.async_configure(result["flow_id"], _room_step("Office"))
        pump = next(v for k, v in result["data_schema"].schema.items() if str(k) == "pump")
        assert pump.options["collapsed"] is (expected == PUMP)  # open once the room has a pump
        result = await flows.async_configure(result["flow_id"], sensors)
        assert result["reason"] == "reconfigure_successful"
        await hass.async_block_till_done()
        assert entry.subentries[office.subentry_id].data.get("pump_switch") == expected
        assert bool(entry.subentries[office.subentry_id].data.get("pump_return_sensor")) == bool(expected)


async def test_pump_overrun_after_the_room_is_warm(hass: HomeAssistant, setup, freezer) -> None:
    entry, calls = setup
    clock = fake_clock()
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _pump_on(hass, entry, pump_overrun_minutes=10)
        await _heat(hass, "climate.office")  # 18 vs 17
        assert calls.last(PUMP)[0] == "turn_on"
        hass.states.async_set(PUMP, "on")

        hass.states.async_set("sensor.office_temp", "18.0", {"device_class": "temperature"})
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_on"  # warm: the overrun keeps it on

        clock["now"] += 9 * 60
        freezer.tick(timedelta(minutes=9))
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_on"

        clock["now"] += 2 * 60
        freezer.tick(timedelta(minutes=2))
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_off"  # overrun over


async def test_no_overrun_after_a_weekly_run_or_when_off(hass: HomeAssistant, setup, freezer) -> None:
    entry, calls = setup
    await _pump_on(hass, entry, pump_weekly_run=True)  # overrun 0
    hass.states.async_set(PUMP, "on")
    freezer.tick(timedelta(minutes=4))
    await _tick(hass)
    assert calls.last(PUMP)[0] == "turn_off"

    await _pump_on(hass, entry, pump_weekly_run=True, pump_overrun_minutes=10)
    hass.states.async_set(PUMP, "on")
    freezer.tick(timedelta(minutes=4))
    await _tick(hass)
    assert calls.last(PUMP)[0] == "turn_off"  # the weekly run ended: no overrun, it never ran for heat


async def test_overrun_ends_when_the_return_has_cooled(hass: HomeAssistant, setup, freezer) -> None:
    entry, calls = setup
    clock = fake_clock()
    hass.states.async_set("sensor.floor_return", "30.0", {"device_class": "temperature"})
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _pump_on(hass, entry, pump_return_sensor="sensor.floor_return")
        await _heat(hass, "climate.office")
        hass.states.async_set(PUMP, "on")
        hass.states.async_set("sensor.office_temp", "18.0", {"device_class": "temperature"})
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_on"  # return 12 °C above the room: keep spreading

        hass.states.async_set("sensor.floor_return", "21.0", {"device_class": "temperature"})
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_on"  # 3 °C above

        hass.states.async_set("sensor.floor_return", "unavailable")
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_on"  # can't read it: the minutes decide

        hass.states.async_set("sensor.floor_return", "19.5", {"device_class": "temperature"})
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_off"  # within 2 °C: done, well before 30 minutes
        assert "Office pump return temperature" in entry.runtime_data.inputs.names.values()


async def test_return_sensor_without_minutes_stops_at_an_hour(hass: HomeAssistant, setup, freezer) -> None:
    entry, calls = setup
    clock = fake_clock()
    hass.states.async_set("sensor.floor_return", "30.0", {"device_class": "temperature"})
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _pump_on(hass, entry, pump_return_sensor="sensor.floor_return")  # no minutes
        await _heat(hass, "climate.office")
        hass.states.async_set(PUMP, "on")
        hass.states.async_set("sensor.office_temp", "18.0", {"device_class": "temperature"})
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_on"  # the return decides
        clock["now"] += 59 * 60
        freezer.tick(timedelta(minutes=59))
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_on"
        clock["now"] += 2 * 60
        freezer.tick(timedelta(minutes=2))
        await _tick(hass)
        assert calls.last(PUMP)[0] == "turn_off"  # a return stuck warm stops at the built-in hour


async def test_form_wants_minutes_or_return_not_both(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    office = next(s for s in entry.subentries.values() if s.title == "Office")
    flows = hass.config_entries.subentries
    result = await entry.start_subentry_reconfigure_flow(hass, office.subentry_id)
    result = await flows.async_configure(result["flow_id"], _room_step("Office"))
    for pump in (
        {"pump_switch": PUMP},  # neither
        {"pump_switch": PUMP, "pump_overrun_minutes": 10, "pump_return_sensor": "sensor.floor_return"},  # both
    ):
        result = await flows.async_configure(result["flow_id"], {**SENSOR_STEP, "pump": pump})
        assert result["errors"] == {"base": "pump_overrun_one"}
        assert result["step_id"] == "sensors"
    result = await flows.async_configure(
        result["flow_id"], {**SENSOR_STEP, "pump": {"pump_switch": PUMP, "pump_overrun_minutes": 0}}
    )
    assert result["reason"] == "reconfigure_successful"  # 0 is a choice: no overrun
    await hass.async_block_till_done()
    assert entry.subentries[office.subentry_id].data["pump_overrun_minutes"] == 0


async def test_room_form_refuses_another_rooms_trv(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    office = next(s for s in entry.subentries.values() if s.title == "Office")
    flows = hass.config_entries.subentries
    result = await entry.start_subentry_reconfigure_flow(hass, office.subentry_id)
    result = await flows.async_configure(result["flow_id"], _room_step("Office"))
    result = await flows.async_configure(
        result["flow_id"], {**SENSOR_STEP, "trvs": ["climate.trv_office", "climate.trv_living"]}
    )
    assert result["errors"] == {"base": "trv_in_other_room"}
    assert result["description_placeholders"]["other"] == "Living"
    result = await flows.async_configure(result["flow_id"], {**SENSOR_STEP, "trvs": ["climate.trv_office"]})
    assert result["reason"] == "reconfigure_successful"


async def test_each_pump_overrun_ends_on_its_own_time(hass: HomeAssistant, setup, freezer) -> None:
    """Two pumps: the longer overrun, armed last, doesn't delay the end of the shorter one (#562)."""
    entry, _calls = setup
    other = "switch.floor_pump_2"
    hass.states.async_set(other, "off")
    clock = fake_clock()
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _pump_on(hass, entry, "Office", pump_overrun_minutes=30)
        await _pump_on(hass, entry, "Living", pump_switch=other, pump_overrun_minutes=10)
        pumps = entry.runtime_data.pumps
        await _heat(hass, "climate.living")
        await _heat(hass, "climate.office")
        hass.states.async_set("sensor.living_temp", "19.0", {"device_class": "temperature"})
        await _tick(hass)
        hass.states.async_set("sensor.office_temp", "18.0", {"device_class": "temperature"})
        await _tick(hass)
        with patch.object(pumps.ctl, "request_recompute") as recompute:
            freezer.tick(timedelta(minutes=10, seconds=5))
            async_fire_time_changed(hass)
            await hass.async_block_till_done()
            assert recompute.called
