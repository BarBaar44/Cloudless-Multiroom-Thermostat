"""The switches the system turned on go off when it stops, but not on a plain reload (#552)."""

from __future__ import annotations

import logging

import pytest
from homeassistant.config_entries import ConfigEntryDisabler
from homeassistant.core import HomeAssistant, ServiceCall
from pytest_homeassistant_custom_component.common import async_mock_service

from . import test_integration
from .test_integration import _tick
from .test_pump import PUMP, _pump_on

setup = test_integration.setup
CH = "switch.ch_enabled"


@pytest.fixture
def turned_off(hass: HomeAssistant) -> list[ServiceCall]:
    return async_mock_service(hass, "homeassistant", "turn_off")


def _ids(calls: list[ServiceCall]) -> list[str]:
    return sorted(call.data["entity_id"] for call in calls)


async def test_reload_leaves_the_switches_alone(hass: HomeAssistant, setup, turned_off) -> None:
    entry, _calls = setup
    await _pump_on(hass, entry)
    turned_off.clear()
    await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass)
    assert turned_off == []


async def test_disabling_turns_the_switches_off(hass: HomeAssistant, setup, turned_off) -> None:
    entry, _calls = setup
    await _pump_on(hass, entry)
    turned_off.clear()
    await hass.config_entries.async_set_disabled_by(entry.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done()
    assert _ids(turned_off) == [CH, PUMP]


async def test_removing_turns_the_switches_off(hass: HomeAssistant, setup, turned_off) -> None:
    entry, _calls = setup
    await _pump_on(hass, entry)
    turned_off.clear()
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _ids(turned_off) == [CH, PUMP]


async def test_pump_taken_out_of_a_room_is_turned_off(hass: HomeAssistant, setup, turned_off) -> None:
    entry, _calls = setup
    await _pump_on(hass, entry)
    turned_off.clear()
    sub = next(s for s in entry.subentries.values() if s.title == "Office")
    data = {k: v for k, v in sub.data.items() if k != "pump_switch"}
    hass.config_entries.async_update_subentry(entry, sub, data=data)
    await hass.async_block_till_done()
    await _tick(hass)
    assert _ids(turned_off) == [PUMP]


async def test_going_to_shadow_turns_the_switches_off(hass: HomeAssistant, setup, turned_off) -> None:
    entry, _calls = setup
    hass.config_entries.async_update_entry(entry, options={**entry.options, "mode": "shadow"})
    await hass.async_block_till_done()
    await _tick(hass)
    assert _ids(turned_off) == [CH]
    turned_off.clear()
    # Shadow mode holds no switches: stopping it writes nothing
    await hass.config_entries.async_set_disabled_by(entry.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done()
    assert turned_off == []


async def test_a_switch_that_cannot_be_turned_off_is_logged(hass: HomeAssistant, setup, caplog) -> None:
    entry, _calls = setup
    caplog.set_level(logging.WARNING)
    hass.services.async_remove("homeassistant", "turn_off")
    assert await hass.config_entries.async_set_disabled_by(entry.entry_id, ConfigEntryDisabler.USER)
    await hass.async_block_till_done()
    assert f"Turning off {CH} failed" in caplog.text
