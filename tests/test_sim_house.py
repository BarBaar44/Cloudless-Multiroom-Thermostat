"""The simulated house in a closed loop with the real integration (#224).

The house model of dev/ (heating_sim/model.py: rooms, TRVs, an ESPHome style
PID thermostat and a modulating boiler) runs against the integration on a
real Home Assistant core. Every sim minute:

1. the room temperatures of the model go to the room sensors;
2. the integration decides (winner, TRV targets, boiler target, CH switch);
3. its writes land on fake devices: TRV targets and external inputs, the
   boiler thermostat target, the CH enable switch;
4. the PID turns the boiler target and the winning room temperature (the
   sensor the integration publishes) into a flow request, and the model
   steps one minute with the TRV valves as the integration left them.

So these tests check the whole chain on behaviour (does the room get warm,
does the boiler stop for an open window), not on single writes.
"""

from __future__ import annotations

import importlib.util
import sys
from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN

from .test_integration import HALLWAY, LIVING, OFFICE, SYSTEM, TRV_ATTRS

_MODEL_PATH = Path(__file__).parent.parent / "dev/config/custom_components/heating_sim/model.py"
_spec = importlib.util.spec_from_file_location("heating_sim_model", _MODEL_PATH)
assert _spec is not None
assert _spec.loader is not None
model = importlib.util.module_from_spec(_spec)
sys.modules["heating_sim_model"] = model  # dataclasses look the module up by name
_spec.loader.exec_module(model)

FLOW_LIMIT = 40.0  # thermostat.yaml default: PID output 1 asks for 40 degC
OUTDOOR = 5.0


class SimHouse:
    """The model plus fake devices that take the integration's writes."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.rooms = {
            "living": model.SimRoom("Living", "living", 17.5, heat_rate=1.5, loss_rate=0.06, radiator_kw=3.0),
            "office": model.SimRoom("Office", "office", 17.0, heat_rate=2.0, loss_rate=0.06, radiator_kw=1.5),
            "hallway": model.SimRoom("Hallway", "hallway", 14.0, heat_rate=2.0, loss_rate=0.08, radiator_kw=1.0),
        }
        for room in self.rooms.values():
            room.trvs = [model.SimTrv(room, 1, target=15.0)]
        self.house = model.House(list(self.rooms.values()), outdoor=OUTDOOR)
        self.house.boiler.water = 25.0
        self.windows: dict[str, bool] = {}
        self.boiler_target = 10.0
        self.ch_enabled = False
        self.max_flow = 0.0
        self.minute = 0

    # --------------------------------------------------- fake device writes
    async def call(self, domain: str, service: str, data: dict[str, Any], key: str | None = None) -> None:
        entity_id = data["entity_id"]
        if entity_id == "climate.boiler" and "temperature" in data:
            self.boiler_target = float(data["temperature"])
            self.hass.states.async_set(entity_id, "heat", {"temperature": self.boiler_target})
        elif entity_id.startswith("climate.trv_"):
            room = self.rooms[entity_id.removeprefix("climate.trv_")]
            state = self.hass.states.get(entity_id)
            attrs = dict(state.attributes) if state else dict(TRV_ATTRS)
            if "temperature" in data:
                room.trvs[0].target = float(data["temperature"])
                attrs["temperature"] = room.trvs[0].target
            hvac = data.get("hvac_mode", state.state if state else "heat")
            room.trvs[0].hvac_on = hvac != "off"
            self.hass.states.async_set(entity_id, hvac, attrs)
        elif entity_id.startswith("number.trv_") and "value" in data:
            room = self.rooms[entity_id.removeprefix("number.trv_").removesuffix("_ext")]
            room.trvs[0].external, room.trvs[0].external_at = float(data["value"]), 0.0
            self.hass.states.async_set(entity_id, str(data["value"]), {"min": -10, "max": 50, "step": 0.1})
        elif entity_id == "switch.ch_enabled":
            self.ch_enabled = service == "turn_on"
            self.hass.states.async_set(entity_id, "on" if self.ch_enabled else "off")

    # ------------------------------------------------------------- the loop
    def publish_rooms(self) -> None:
        for key, room in self.rooms.items():
            self.hass.states.async_set(f"sensor.{key}_temp", f"{room.temperature:.1f}", {"device_class": "temperature"})
            # TRVs without an external input still need their own view of the room
            if key != "living":
                room.trvs[0].external, room.trvs[0].external_at = round(room.temperature, 1), 0.0

    def process_value(self) -> float | None:
        state = self.hass.states.get("sensor.heating_winning_room_temperature")
        try:
            return float(state.state) if state else None
        except ValueError:
            return None

    async def run(self, freezer: FrozenDateTimeFactory, minutes: int) -> None:
        for _ in range(minutes):
            self.publish_rooms()
            freezer.tick(timedelta(minutes=1))
            await self.hass.async_block_till_done()
            output = self.house.pid.update(self.boiler_target, self.process_value(), 60)
            request = output * FLOW_LIMIT if self.ch_enabled else 0.0
            self.house.step(1 / 60, request, False, 0.0, self.windows)
            self.max_flow = max(self.max_flow, self.house.boiler.water)
            self.minute += 1

    def temp(self, key: str) -> float:
        return self.rooms[key].temperature


@pytest.fixture
async def sim(hass: HomeAssistant):
    house = SimHouse(hass)
    house.publish_rooms()
    for key in house.rooms:
        hass.states.async_set(f"climate.trv_{key}", "heat", TRV_ATTRS)
    hass.states.async_set("number.trv_living_ext", "16.0", {"min": -10, "max": 50, "step": 0.1})
    hass.states.async_set("binary_sensor.garden_door", "off")
    hass.states.async_set("climate.boiler", "heat", {"temperature": 10})
    hass.states.async_set("switch.ch_enabled", "off")
    hass.states.async_set("input_boolean.somebody_home", "on")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        subentries_data=[
            ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None),
            ConfigSubentryData(data=OFFICE, subentry_type="room", title="Office", unique_id=None),
            ConfigSubentryData(data=HALLWAY, subentry_type="room", title="Hallway", unique_id=None),
        ],
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call",
        lambda self, domain, service, data, key=None: house.call(domain, service, data, key),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        yield house


async def _set(hass: HomeAssistant, entity_id: str, temperature: float) -> None:
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": entity_id, "hvac_mode": "heat", "temperature": temperature},
        blocking=True,
    )


async def test_warm_up_reaches_target_without_much_overshoot(
    hass: HomeAssistant, sim: SimHouse, freezer: FrozenDateTimeFactory
) -> None:
    await _set(hass, "climate.living", 19.0)
    await sim.run(freezer, 60)
    assert sim.ch_enabled
    assert hass.states.get("sensor.heating_winning_room").state == "Living"
    assert sim.temp("living") > 17.7  # warming up

    await sim.run(freezer, 110)
    assert sim.temp("living") >= 18.8
    assert sim.temp("living") <= 20.0  # the 1 degree TRV buffer doesn't run away
    assert sim.max_flow <= FLOW_LIMIT + 6  # flow stays near the limit (burner stops above it)


async def test_change_by_hand_ends_and_the_room_goes_back_to_off(
    hass: HomeAssistant, sim: SimHouse, freezer: FrozenDateTimeFactory
) -> None:
    """Scheduling off: a change by hand lasts the room's time (3 hours by default), then the room is off again."""
    await _set(hass, "climate.living", 19.0)
    await sim.run(freezer, 170)
    assert hass.states.get("climate.living").state == "heat"
    assert sim.ch_enabled
    await sim.run(freezer, 15)
    assert hass.states.get("climate.living").state == "off"
    assert not sim.ch_enabled
    assert sim.rooms["living"].trvs[0].target == 10.0
    warm = sim.temp("living")
    await sim.run(freezer, 60)
    assert sim.temp("living") < warm


async def test_room_off_cools_down_and_never_heats(
    hass: HomeAssistant, sim: SimHouse, freezer: FrozenDateTimeFactory
) -> None:
    await _set(hass, "climate.living", 19.0)
    await sim.run(freezer, 120)
    office_before = sim.temp("office")
    await sim.run(freezer, 120)
    assert sim.temp("office") < office_before  # off: its TRV stays at the off temperature
    assert sim.rooms["office"].trvs[0].target == 10.0


async def test_open_window_stops_the_heating(
    hass: HomeAssistant, sim: SimHouse, freezer: FrozenDateTimeFactory
) -> None:
    await _set(hass, "climate.living", 21.0)
    await sim.run(freezer, 30)
    assert sim.ch_enabled
    hass.states.async_set("binary_sensor.garden_door", "on")
    sim.windows["living"] = True
    await sim.run(freezer, 5)  # past the 2 minute open delay
    assert hass.states.get("binary_sensor.living_paused").state == "on"
    assert sim.boiler_target == 10.0
    assert sim.rooms["living"].trvs[0].target == 10.0
    await sim.run(freezer, 10)
    assert not sim.house.boiler.burner_on

    hass.states.async_set("binary_sensor.garden_door", "off")
    sim.windows["living"] = False
    await sim.run(freezer, 5)  # past the 1 minute close delay
    assert hass.states.get("binary_sensor.living_paused").state == "off"
    assert sim.boiler_target == 21.0


async def test_everybody_away_turns_the_house_off_and_back(
    hass: HomeAssistant, sim: SimHouse, freezer: FrozenDateTimeFactory
) -> None:
    await _set(hass, "climate.living", 20.0)
    await sim.run(freezer, 30)
    assert sim.ch_enabled
    hass.states.async_set("input_boolean.somebody_home", "off")
    await sim.run(freezer, 5)
    assert not sim.ch_enabled
    assert sim.boiler_target == 10.0
    hass.states.async_set("input_boolean.somebody_home", "on")
    await sim.run(freezer, 5)
    assert sim.ch_enabled
    assert sim.boiler_target == 20.0


async def test_hallway_heats_along_but_never_drives(
    hass: HomeAssistant, sim: SimHouse, freezer: FrozenDateTimeFactory
) -> None:
    await _set(hass, "climate.hallway", 18.0)
    await sim.run(freezer, 30)
    assert hass.states.get("sensor.heating_winning_room").state == "Off"
    assert not sim.ch_enabled  # alone it never starts the boiler
    hallway_before = sim.temp("hallway")

    await _set(hass, "climate.living", 20.0)
    await sim.run(freezer, 120)
    assert hass.states.get("sensor.heating_winning_room").state == "Living"
    assert sim.temp("hallway") > hallway_before  # its valve is open while Living drives
