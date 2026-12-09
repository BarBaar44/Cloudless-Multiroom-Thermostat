"""Why a room has its target (#219): the decision sensor and the room's decision attribute."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from homeassistant.core import HomeAssistant

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.decision import REASONS
from custom_components.cloudless_multiroom_thermostat.schedule import one_block_week

from . import test_scheduler
from .test_scheduler import _at, _call, _every_day, _override, _presence, _pt, _schedule

house = test_scheduler.house  # the scheduler tests' house, Monday noon in Amsterdam

pytestmark = pytest.mark.v2_schedules


def _why(hass: HomeAssistant, room: str) -> dict[str, Any]:
    """The decision as the climate shows it, checked against the sensor."""
    decision = hass.states.get(f"climate.{room}").attributes["decision"]
    sensor = hass.states.get(f"sensor.{room}_why_this_target")
    assert sensor.state == decision["reason"]
    assert sensor.attributes["params"] == decision["params"]
    assert sensor.attributes["target"] == decision["target"]
    return decision


async def test_sensor_per_room_with_every_reason_as_an_option(hass: HomeAssistant, house) -> None:
    for room in ("living", "office", "hallway"):
        sensor = hass.states.get(f"sensor.{room}_why_this_target")
        assert sensor is not None
        assert sensor.attributes["options"] == REASONS


async def test_off_room(hass: HomeAssistant, house) -> None:
    await _schedule(hass, "climate.living", one_block_week("warm"))
    assert _why(hass, "living")["reason"] == "off"
    assert _why(hass, "living")["target"] == 10.0  # the off temperature is what goes out


async def test_schedule_with_its_next_change(hass: HomeAssistant, house) -> None:
    await _schedule(hass, "climate.living", _every_day(_pt("07:00", "warm"), _pt("22:00", "eco")))
    await _call(hass, "set_hvac_mode", "climate.living", hvac_mode="heat")
    why = _why(hass, "living")
    assert why["reason"] == "schedule"
    assert why["target"] == 19.0
    assert why["params"] == {"preset": "warm", "next_change": "2026-11-23T22:00:00+01:00", "next_preset": "eco"}


async def test_override(hass: HomeAssistant, house) -> None:
    await _schedule(hass, "climate.living", _every_day(_pt("07:00", "warm"), _pt("22:00", "eco")))
    await _call(hass, "set_hvac_mode", "climate.living", hvac_mode="heat")
    await _override(hass, "climate.living", temperature=21, duration={"hours": 1})
    why = _why(hass, "living")
    assert why["reason"] == "override"
    assert why["target"] == 21.0
    assert why["params"] == {"preset": None, "until": "2026-11-23T13:00:00+01:00", "keep_when_away": False}


async def test_away_off_and_kept_when_away(hass: HomeAssistant, house) -> None:
    for room in ("climate.living", "climate.office"):
        await _schedule(hass, room, one_block_week("warm"))
        await _call(hass, "set_hvac_mode", room, hvac_mode="heat")
    await _override(hass, "climate.office", temperature=20, duration={"hours": 3}, keep_when_away=True)
    await _presence(hass, False)
    assert _why(hass, "living")["reason"] == "away"
    office = _why(hass, "office")
    assert office["reason"] == "override"
    assert "kept_when_away" in office["adjustments"]


async def test_away_eco_lowers(hass: HomeAssistant, house) -> None:
    hass.config_entries.async_update_entry(house, options={**house.options, "away_mode": "eco"})
    await hass.async_block_till_done()
    await _schedule(hass, "climate.living", one_block_week("warm"))
    await _call(hass, "set_hvac_mode", "climate.living", hvac_mode="heat")
    await _presence(hass, False)
    why = _why(hass, "living")
    assert why["reason"] == "away_eco"
    assert why["target"] == 15.0
    assert why["params"] == {"eco_temperature": 15.0}


async def test_guest_mode_shows_as_an_adjustment(hass: HomeAssistant, house) -> None:
    await _schedule(hass, "climate.living", one_block_week("warm"))
    await _call(hass, "set_hvac_mode", "climate.living", hvac_mode="heat")
    await _call(hass, "turn_on", "switch.heating_someone_is_home_guest_mode", domain="switch")
    await _presence(hass, False)
    why = _why(hass, "living")
    assert why["reason"] == "schedule"
    assert "guest_mode" in why["adjustments"]


async def test_preset_off_and_frost_guard(hass: HomeAssistant, house, freezer) -> None:
    await _schedule(hass, "climate.living", _every_day(_pt("07:00", "warm"), _pt("20:00", "off")))
    await _call(hass, "set_hvac_mode", "climate.living", hvac_mode="heat")
    await _at(hass, freezer, datetime(2026, 11, 23, 19, 0, tzinfo=UTC))  # 20:00 local: off
    assert _why(hass, "living")["reason"] == "preset_off"
    hass.states.async_set("sensor.living_temp", "9.0", {"device_class": "temperature"})
    await hass.async_block_till_done()
    why = _why(hass, "living")
    assert why["reason"] == "frost_guard"
    assert why["params"] == {"preset": "off", "off_temperature": 10.0}


async def test_window_and_pause(hass: HomeAssistant, house) -> None:
    await _schedule(hass, "climate.living", one_block_week("warm"))
    await _call(hass, "set_hvac_mode", "climate.living", hvac_mode="heat")
    await _call(hass, "pause_room", "climate.living", domain=DOMAIN)
    assert _why(hass, "living")["reason"] == "paused"
    living = next(r for r in house.runtime_data.rooms.values() if r.name == "Living")
    living.window_open = True
    house.runtime_data.request_recompute()
    await hass.async_block_till_done()
    assert _why(hass, "living")["reason"] == "window"  # the window wins over the pause


async def test_no_schedule_and_suspended(hass: HomeAssistant, house) -> None:
    await _call(hass, "set_hvac_mode", "climate.living", hvac_mode="heat")
    why = _why(hass, "living")
    assert why["reason"] == "no_schedule"
    assert why["params"] == {"temperature": 15.0}
    await _schedule(hass, "climate.living", one_block_week("warm"))
    await hass.services.async_call(DOMAIN, "suspend_schedules", {}, blocking=True)
    await hass.async_block_till_done()
    assert _why(hass, "living")["reason"] == "suspended"


async def test_scheduling_off_with_and_without_a_change_by_hand(hass: HomeAssistant, house) -> None:
    await _schedule(hass, "climate.office", scheduling="off")
    await _call(hass, "set_hvac_mode", "climate.office", hvac_mode="heat")
    why = _why(hass, "office")
    assert why["reason"] == "manual"  # switching on by hand ends by itself, after 3 hours
    assert why["params"]["until"] == "2026-11-23T15:00:00+01:00"
    assert why["params"]["then"]["on"] is False
    house.runtime_data.schedules.data["manual"].clear()  # as with Change by hand lasts 0
    house.runtime_data.request_recompute()
    await hass.async_block_till_done()
    assert _why(hass, "office")["reason"] == "scheduling_off"


async def test_winner_buffer_and_heats_along(hass: HomeAssistant, house, freezer) -> None:
    for room in ("climate.living", "climate.hallway"):
        await _schedule(hass, room, one_block_week("warm"))
        await _call(hass, "set_hvac_mode", room, hvac_mode="heat")
    hass.states.async_set("sensor.living_temp", "17.0", {"device_class": "temperature"})
    await hass.async_block_till_done()
    await _at(hass, freezer, datetime(2026, 11, 23, 11, 1, tzinfo=UTC))  # the recompute runs
    living, hallway = _why(hass, "living"), _why(hass, "hallway")
    assert living["adjustments"] == ["winner", "overshoot_buffer"]
    assert hallway["adjustments"] == ["heats_along"]
