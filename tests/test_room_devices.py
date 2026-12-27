"""The `devices` attribute of a room climate, for the card (#410, #443)."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from . import test_integration
from .test_integration import _tick

setup = test_integration.setup


async def _update_room(hass: HomeAssistant, entry, title: str, **changes) -> None:
    sub = next(s for s in entry.subentries.values() if s.title == title)
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, **changes})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)


async def test_full_room_lists_all_its_devices(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    hass.states.async_set("switch.floor_pump", "off")
    await _update_room(hass, entry, "Living", pump_switch="switch.floor_pump")
    assert hass.states.get("climate.living").attributes["devices"] == {
        "trvs": ["climate.trv_living"],
        "sensor": "sensor.living_temp",
        "windows": ["binary_sensor.garden_door"],
        "pump": "switch.floor_pump",
    }


async def test_room_with_nothing_optional(hass: HomeAssistant, setup) -> None:
    assert hass.states.get("climate.office").attributes["devices"] == {
        "trvs": ["climate.trv_office"],
        "sensor": "sensor.office_temp",
        "windows": [],
        "pump": None,
    }


async def test_windows_are_left_out_while_the_feature_is_off(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    hass.config_entries.async_update_entry(entry, options={**entry.options, "feature_windows": False})
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)
    assert hass.states.get("climate.living").attributes["devices"]["windows"] == []
