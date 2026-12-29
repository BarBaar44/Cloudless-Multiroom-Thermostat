"""Exercise the TRV valves weekly without firing the boiler (#217)."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.cloudless_multiroom_thermostat.exercise import EVERY, due

from . import test_integration
from .test_integration import TRV_ATTRS, _heat, _tick

setup = test_integration.setup


@pytest.fixture(autouse=True)
def daytime():
    with patch("custom_components.cloudless_multiroom_thermostat.control.valves.quiet_hour", lambda _now: True):
        yield


def test_due_once_a_week() -> None:
    now = dt_util.utcnow()
    assert due(["a"], {}, now)
    assert not due(["a"], {"a": (now - EVERY + timedelta(hours=1)).isoformat()}, now)
    assert due(["a", "b"], {"a": now.isoformat()}, now)


async def _exercise_on(hass: HomeAssistant, entry) -> None:
    hass.config_entries.async_update_entry(entry, options={**entry.options, "valve_exercise": True})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)


async def test_one_room_at_a_time_fully_open_then_back(hass: HomeAssistant, setup, freezer) -> None:
    entry, calls = setup
    await _exercise_on(hass, entry)
    ctl = entry.runtime_data
    first = ctl.exercise.room_id
    assert first is not None
    room = ctl.rooms[first]
    trv = room.config["trvs"][0]
    assert calls.last(trv)[1]["temperature"] == 30.0  # the TRV's maximum
    assert hass.states.get("sensor.heating_winning_room").state == "Off"  # the boiler stays off
    assert calls.last("climate.boiler") is None or calls.last("climate.boiler")[1]["temperature"] == 10.0
    assert "valve_exercise" in hass.states.get(f"climate.{room.name.lower()}").attributes["decision"]["adjustments"]

    hass.states.async_set(trv, "heat", {**TRV_ATTRS, "temperature": 30})
    freezer.tick(timedelta(minutes=4))
    await _tick(hass)
    assert trv in ctl.exercise.last
    assert ctl.exercise.room_id != first  # done; the next room may start
    assert calls.last(trv)[1]["temperature"] == 10.0  # its own target back (the room is off)


async def test_heat_asked_stops_the_exercise_at_once(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    await _exercise_on(hass, entry)
    ctl = entry.runtime_data
    room = ctl.rooms[ctl.exercise.room_id]
    await _heat(hass, "climate.living")  # living asks for heat
    assert ctl.exercise.room_id is None
    assert not ctl.exercise.last  # not counted as exercised
    trv = room.config["trvs"][0]
    assert calls.last(trv)[1]["temperature"] != 30.0


async def test_bypass_rooms_and_valves_seen_open_are_skipped(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    for title in ("Hallway",):
        sub = next(s for s in entry.subentries.values() if s.title == title)
        hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, "bypass": True})
    hass.states.async_set("climate.trv_office", "heat", {**TRV_ATTRS, "valve_position": 100})
    await hass.async_block_till_done()
    await _exercise_on(hass, entry)
    ctl = entry.runtime_data
    assert ctl.rooms[ctl.exercise.room_id].name == "Living"
    assert "climate.trv_office" in ctl.exercise.last


async def test_off_by_default(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    assert entry.runtime_data.exercise.room_id is None


async def test_last_exercise_survives_a_restart(hass: HomeAssistant, setup, freezer, hass_storage) -> None:
    entry, _calls = setup
    await _exercise_on(hass, entry)
    ctl = entry.runtime_data
    trv = ctl.rooms[ctl.exercise.room_id].config["trvs"][0]
    freezer.tick(timedelta(minutes=4))
    await _tick(hass)
    freezer.tick(timedelta(seconds=10))
    await _tick(hass)  # the store saves after a short delay
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)
    assert trv in entry.runtime_data.exercise.last


async def test_not_at_night(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    with patch("custom_components.cloudless_multiroom_thermostat.control.valves.quiet_hour", lambda _now: False):
        await _exercise_on(hass, entry)
        assert entry.runtime_data.exercise.room_id is None
