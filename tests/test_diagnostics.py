"""Download diagnostics."""

from __future__ import annotations

import json

from homeassistant.core import HomeAssistant

from custom_components.cloudless_multiroom_thermostat.diagnostics import async_get_config_entry_diagnostics

from .test_learning import EXP, _setup


async def test_diagnostics_hold_settings_rooms_and_learning(hass: HomeAssistant) -> None:
    entry = await _setup(hass, EXP)
    diag = await async_get_config_entry_diagnostics(hass, entry)

    json.dumps(diag)  # the download is JSON
    assert diag["entry"]["version"] == "1.2"
    assert diag["entry"]["options"]["learning"] is True
    assert {r["name"] for r in diag["rooms"].values()} == {"Living", "Office"}
    living = next(r for r in diag["rooms"].values() if r["name"] == "Living")
    assert {"target", "effective_target", "role", "schedule_state", "config"} <= living.keys()
    assert diag["system"]["winner"]["name"]
    assert diag["schedules"]["blocked"] is None
    assert diag["learning"]["enabled"] is True
    assert isinstance(diag["learning"]["files"], dict)


async def test_diagnostics_without_learning(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {})
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["learning"] == {"enabled": False}
