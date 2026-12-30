"""What the recorder keeps of the entities' attributes (#560)."""

from __future__ import annotations

from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant

from custom_components.cloudless_multiroom_thermostat.sensor import LearningSensor

from . import test_scheduler

house = test_scheduler.house


def _unrecorded(hass: HomeAssistant, entity_id: str) -> frozenset[str]:
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state_info is not None
    return state.state_info["unrecorded_attributes"]


async def test_room_climate_history(hass: HomeAssistant, house) -> None:
    unrecorded = _unrecorded(hass, "climate.living")
    assert {"devices", "valves", "decision", "schedule", "presets"} <= unrecorded
    # The Boiler view reads the role from the history; the graphs need the temperatures
    assert not unrecorded & {"role", "current_temperature", "temperature", "hvac_action", "preset_mode"}


async def test_why_this_target_history(hass: HomeAssistant, house) -> None:
    assert {"params", "adjustments"} <= _unrecorded(hass, "sensor.living_why_this_target")


async def test_system_sensor_history(hass: HomeAssistant, house) -> None:
    assert {"boiler_entities", "heat_source"} <= _unrecorded(hass, "sensor.heating_winning_room")


def test_learning_sensors_keep_their_models_out() -> None:
    # The recorder itself keeps the unit and state class, which the long-term statistics need
    assert LearningSensor._unrecorded_attributes == {MATCH_ALL}
