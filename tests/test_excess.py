"""Opt-in rooms take the excess heat when a small room alone would short cycle the boiler (#344)."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.cloudless_multiroom_thermostat.control.boiler import boiler_min_power
from custom_components.cloudless_multiroom_thermostat.logic import ExcessPlan, ExcessRoom, excess_plan

from .test_integration import _heat, _tick, fake_clock, setup  # noqa: F401

CTL = "custom_components.cloudless_multiroom_thermostat.controller"
CONTROL = "custom_components.cloudless_multiroom_thermostat.control"


@pytest.fixture(autouse=True)
def daytime():
    with patch(f"{CONTROL}.valves.quiet_hour", lambda _now: True):
        yield


def _room(room_id: str, **kw) -> ExcessRoom:
    base = {
        "heating": True,
        "drives": True,
        "target": 19.0,
        "comfort": 19.0,
        "current": 18.0,
        "emitter_kw": 1.0,
        "takes": False,
    }
    return ExcessRoom(room_id, **{**base, **kw})


def test_nothing_applies_without_a_minimum_a_winner_or_a_known_output() -> None:
    small = _room("small")
    assert excess_plan(None, [small], 3.0) == ExcessPlan()
    assert excess_plan("small", [small], None) == ExcessPlan()  # nothing learned yet
    assert excess_plan("small", [_room("small", emitter_kw=None)], 3.0) == ExcessPlan()


def test_a_room_that_takes_the_minimum_alone_is_left_alone() -> None:
    assert excess_plan("big", [_room("big", emitter_kw=4.0)], 3.0) == ExcessPlan()


def test_rooms_already_asking_add_up() -> None:
    rooms = [_room("a", emitter_kw=1.5), _room("b", emitter_kw=1.5)]
    assert excess_plan("a", rooms, 3.0) == ExcessPlan()


def test_opt_in_rooms_below_comfort_open_coldest_first() -> None:
    rooms = [
        _room("small"),
        _room("hall", takes=True, target=14.0, current=16.0, comfort=19.0, emitter_kw=1.5),
        _room("bed", takes=True, target=14.0, current=15.0, comfort=19.0, emitter_kw=1.5),
        _room("warm", takes=True, target=14.0, current=19.5, comfort=19.0, emitter_kw=5.0),  # already warm
        _room("no", takes=False, target=10.0, current=10.0, comfort=19.0, emitter_kw=5.0),
    ]
    assert excess_plan("small", rooms, 3.0) == ExcessPlan(("bed", "hall"))


def test_enough_with_the_first_room_stops_there() -> None:
    rooms = [
        _room("small"),
        _room("hall", takes=True, target=14.0, current=16.0, emitter_kw=2.5),
        _room("bed", takes=True, target=14.0, current=15.0, emitter_kw=2.5),
    ]
    assert excess_plan("small", rooms, 3.0) == ExcessPlan(("bed",))


def test_an_opt_in_room_without_output_counts_as_enough() -> None:
    rooms = [_room("small"), _room("hall", takes=True, target=14.0, current=16.0, emitter_kw=None)]
    assert excess_plan("small", rooms, 3.0) == ExcessPlan(("hall",))


def test_the_small_room_waits_when_nobody_can_help() -> None:
    assert excess_plan("small", [_room("small")], 3.0) == ExcessPlan((), waiting=True)
    rooms = [_room("small"), _room("hall", takes=True, target=14.0, current=16.0, emitter_kw=0.5)]
    assert excess_plan("small", rooms, 3.0) == ExcessPlan((), waiting=True)  # not enough even together


async def _opt_in(hass: HomeAssistant, entry, room: str, **extra) -> None:
    sub = next(s for s in entry.subentries.values() if s.title == room)
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, **extra})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)


async def _cold_hallway(hass: HomeAssistant) -> None:
    """Hallway on at 14 (its room temperature): nothing asked, but below its warm temperature of 18."""
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": "climate.hallway", "hvac_mode": "heat", "temperature": 14.0},
        blocking=True,
    )
    await _tick(hass)


async def test_the_hallway_opens_along_with_the_small_office(hass: HomeAssistant, setup) -> None:  # noqa: F811
    entry, calls = setup
    await _opt_in(hass, entry, "Office", emitter_power=1.0)
    await _opt_in(hass, entry, "Hallway", takes_excess_heat=True, emitter_power=2.5)
    with patch(f"{CONTROL}.excess.boiler_min_power", lambda _ctl: 3.0):
        await _cold_hallway(hass)
        await _heat(hass, "climate.office")  # 18 vs 17: the small room drives the boiler
        assert hass.states.get("sensor.heating_winning_room").state == "Office"
        assert calls.last("climate.trv_hallway")[1]["temperature"] == 18.0  # its warm temperature: valves open
        hallway = hass.states.get("climate.hallway").attributes["decision"]
        assert "takes_excess_heat" in hallway["adjustments"]

        hass.states.async_set("sensor.office_temp", "18.0", {"device_class": "temperature"})
        await _tick(hass)  # the small room is warm: the hallway goes back to its own target
        assert calls.last("climate.trv_hallway")[1]["temperature"] == 14.0


async def test_the_small_office_waits_without_an_opt_in_room_then_fires(hass: HomeAssistant, setup, freezer) -> None:  # noqa: F811
    entry, _calls = setup
    clock = fake_clock()
    with (
        patch(f"{CTL}._clock", lambda: clock["now"]),
        patch(f"{CONTROL}.excess.boiler_min_power", lambda _ctl: 3.0),
    ):
        await _opt_in(hass, entry, "Office", emitter_power=1.0)
        await _opt_in(hass, entry, "Hallway", takes_excess_heat=True, emitter_power=0.5)
        hass.states.async_set("sensor.office_temp", "17.5", {"device_class": "temperature"})
        await _heat(hass, "climate.office")  # half a degree below: waits
        assert hass.states.get("sensor.heating_winning_room").state == "Off"
        assert "waits_for_excess_heat" in hass.states.get("climate.office").attributes["decision"]["adjustments"]

        clock["now"] += 31 * 60
        freezer.tick(timedelta(minutes=31))
        await _tick(hass)
        assert hass.states.get("sensor.heating_winning_room").state == "Office"  # waited long enough


async def test_a_cold_room_never_waits(hass: HomeAssistant, setup) -> None:  # noqa: F811
    entry, _ = setup
    with patch(f"{CONTROL}.excess.boiler_min_power", lambda _ctl: 3.0):
        await _opt_in(hass, entry, "Office", emitter_power=1.0)
        await _opt_in(hass, entry, "Hallway", takes_excess_heat=True, emitter_power=0.5)
        hass.states.async_set("sensor.office_temp", "16.0", {"device_class": "temperature"})
        await _heat(hass, "climate.office")  # 2 degrees below target
        assert hass.states.get("sensor.heating_winning_room").state == "Office"


async def test_the_minimum_output_comes_from_learning(hass: HomeAssistant, setup) -> None:  # noqa: F811
    ctl = setup[0].runtime_data
    assert boiler_min_power(ctl) is None  # learning is off: unknown
    with patch.object(ctl, "learning", SimpleNamespace(values={"boiler_min_power": ("6.0", {})})):
        assert boiler_min_power(ctl) == 6.0
    with patch.object(ctl, "learning", SimpleNamespace(values={})):
        assert boiler_min_power(ctl) is None  # not learned yet
