"""Always open bypass room (#188)."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from . import test_integration
from .test_integration import TRV_ATTRS, _heat, _tick, fake_clock

setup = test_integration.setup


async def _bypass_hallway(hass: HomeAssistant, entry) -> None:
    sub = next(s for s in entry.subentries.values() if s.title == "Hallway")
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, "bypass": True})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)


async def test_bypass_room_is_held_fully_open_and_never_drives(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    await _bypass_hallway(hass, entry)
    hallway = hass.states.get("climate.hallway")
    assert hallway.state == "off"
    assert hallway.attributes["bypass"] is True
    assert hallway.attributes["drives_heat_source"] is False
    assert calls.last("climate.trv_hallway")[1]["temperature"] == 30.0  # its maximum, even while off
    assert hallway.attributes["decision"]["reason"] == "bypass"
    assert hass.states.get("sensor.hallway_why_this_target").state == "bypass"

    await _heat(hass, "climate.hallway")  # 18 against 14: the biggest gap, but it never wins
    assert hass.states.get("sensor.heating_winning_room").state == "Off"
    assert calls.last("climate.trv_hallway")[1]["temperature"] == 30.0


async def test_bypass_beats_a_window_and_a_knob(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    await _bypass_hallway(hass, entry)
    hass.states.async_set("climate.trv_hallway", "heat", {**TRV_ATTRS, "temperature": 30})
    await _tick(hass)
    calls.clear()
    hass.states.async_set("climate.trv_hallway", "heat", {**TRV_ATTRS, "temperature": 16})  # someone turns it down
    await _tick(hass)
    assert hass.states.get("climate.hallway").state == "off"  # not taken over as a change by hand
    assert calls.last("climate.trv_hallway")[1]["temperature"] == 30.0


async def test_bypass_room_is_an_open_path_for_the_closed_valves_guard(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    await _bypass_hallway(hass, entry)
    clock = fake_clock()
    with patch("custom_components.cloudless_multiroom_thermostat.controller._clock", lambda: clock["now"]):
        await _heat(hass, "climate.living")
        for trv in ("climate.trv_living", "climate.trv_office", "climate.trv_hallway"):
            hass.states.async_set(trv, "heat", {**TRV_ATTRS, "hvac_action": "idle"})
        await _tick(hass)
        clock["now"] += 3600
        await entry.runtime_data._async_apply()
        assert hass.states.get("sensor.heating_winning_room").state == "Living"


async def test_trvzb_gets_the_fixed_open_position(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("z2m", "trvzb")})
    ent = er.async_get(hass)
    hass.states.async_remove("climate.trv_hallway")  # registered under its own id, then back
    ent.async_get_or_create("climate", "z2m", "trv", device_id=device.id, suggested_object_id="trv_hallway")
    hass.states.async_set("climate.trv_hallway", "heat", TRV_ATTRS)
    for kind, value in (("opening", "100"), ("closing", "100")):
        ent.async_get_or_create(
            "number", "z2m", kind, device_id=device.id, suggested_object_id=f"trv_hallway_valve_{kind}_degree"
        )
        hass.states.async_set(f"number.trv_hallway_valve_{kind}_degree", value)
    await _bypass_hallway(hass, entry)
    assert calls.last("number.trv_hallway_valve_closing_degree")[1]["value"] == 0.0
    assert calls.last("number.trv_hallway_valve_opening_degree") is None  # already 100


async def _trvzb(hass: HomeAssistant, entry, closing: str) -> None:
    device = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("z2m", "trvzb")})
    ent = er.async_get(hass)
    hass.states.async_remove("climate.trv_hallway")  # registered under its own id, then back
    ent.async_get_or_create("climate", "z2m", "trv", device_id=device.id, suggested_object_id="trv_hallway")
    hass.states.async_set("climate.trv_hallway", "heat", TRV_ATTRS)
    for kind, value in (("opening", "100"), ("closing", closing)):
        ent.async_get_or_create(
            "number", "z2m", kind, device_id=device.id, suggested_object_id=f"trv_hallway_valve_{kind}_degree"
        )
        hass.states.async_set(f"number.trv_hallway_valve_{kind}_degree", value)


async def _bypass_off(hass: HomeAssistant, entry) -> None:
    sub = next(s for s in entry.subentries.values() if s.title == "Hallway")
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, "bypass": False})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)


CLOSING = "number.trv_hallway_valve_closing_degree"


@pytest.mark.parametrize(("before", "after"), [("80", 80.0), ("0", 100.0)])
async def test_trvzb_position_is_put_back_after_bypass(hass: HomeAssistant, setup, before: str, after: float) -> None:
    """Also for a TRV already held before the value was kept (#562)."""
    entry, calls = setup
    await _trvzb(hass, entry, before)
    await _bypass_hallway(hass, entry)
    hass.states.async_set(CLOSING, "0")
    await _bypass_off(hass, entry)
    assert calls.last(CLOSING)[1]["value"] == after

    hass.states.async_set(CLOSING, str(after))  # confirmed: forgotten
    await _tick(hass)
    await entry.runtime_data._async_apply()
    assert entry.runtime_data.room_states.held == {}


async def test_trvzb_position_set_since_by_the_user_is_left(hass: HomeAssistant, setup) -> None:
    entry, calls = setup
    await _trvzb(hass, entry, "100")
    await _bypass_hallway(hass, entry)
    hass.states.async_set(CLOSING, "40")  # changed by hand
    calls.clear()
    await _bypass_off(hass, entry)
    assert calls.last(CLOSING) is None
    assert entry.runtime_data.room_states.held == {}
