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
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
    async_fire_time_changed,
)

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.learning import store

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
        # Room sensors publish every minute when 0; with a step they only report a change of at least
        # that much, like Zigbee sensors (the calibrated Living Room needs 0.1)
        self.report_step = 0.0
        self.reported: dict[str, float] = {}
        self.house.boiler.water = 25.0
        self.windows: dict[str, bool] = {}
        self.boiler_target = 10.0
        self.ch_enabled = False
        self.max_flow = 0.0
        self.minute = 0
        self.gas = 1000.0
        # A DIYLess on stock firmware publishes the boiler state as JSON over MQTT instead
        self.diyless_topic: str | None = None
        self.request = 0.0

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
    def use_calibrated_living(self) -> None:
        """Swap Living for the room fitted on a real living room (fan convectors, coasts past target)."""
        old = self.rooms["living"]
        room = model.calibrated_living_room(old.temperature)
        room.name, room.key, room.trvs = old.name, old.key, old.trvs
        for trv in room.trvs:
            trv.room = room
        self.rooms["living"] = room
        self.house.rooms = list(self.rooms.values())
        self.report_step = 0.1

    def publish_rooms(self) -> None:
        for key, room in self.rooms.items():
            last = self.reported.get(key)
            if last is None or abs(room.temperature - last) >= self.report_step:
                self.reported[key] = room.temperature
            reading = self.reported[key]
            self.hass.states.async_set(f"sensor.{key}_temp", f"{reading:.1f}", {"device_class": "temperature"})
            # TRVs without an external input still need their own view of the room
            if key != "living":
                room.trvs[0].external, room.trvs[0].external_at = round(reading, 1), 0.0

    def process_value(self) -> float | None:
        state = self.hass.states.get("sensor.heating_winning_room_temperature")
        try:
            return float(state.state) if state else None
        except ValueError:
            return None

    def publish_boiler(self) -> None:
        b = self.house.boiler
        if self.diyless_topic:
            message = {
                "FlameState": b.burner_on,
                "CHState": b.ch_demand,
                "DHWState": False,
                "CHTemperature": round(b.water, 1),
                "CHSetpoint": round(self.request, 1),
                "FlameLevel": b.modulation,
                "CHPressure": 1.8,
                "FaultState": False,
            }
            async_fire_mqtt_message(self.hass, self.diyless_topic, json.dumps(message))
        else:
            self.hass.states.async_set("binary_sensor.flame", "on" if b.burner_on else "off")
            self.hass.states.async_set("binary_sensor.ch_active", "on" if b.ch_demand else "off")
            self.hass.states.async_set("binary_sensor.dhw", "off")
        self.hass.states.async_set("sensor.outdoor", str(OUTDOOR))
        self.gas += b.burner_kw / 60 / 9.3  # m3 per sim minute at 9.3 kWh per m3
        self.hass.states.async_set("sensor.gas", f"{self.gas:.3f}")

    async def run(self, freezer: FrozenDateTimeFactory, minutes: int) -> None:
        for _ in range(minutes):
            self.publish_rooms()
            self.publish_boiler()
            freezer.tick(timedelta(minutes=1))
            async_fire_time_changed(self.hass, dt_util.utcnow())
            await self.hass.async_block_till_done()
            output = self.house.pid.update(self.boiler_target, self.process_value(), 60)
            request = output * FLOW_LIMIT if self.ch_enabled else 0.0
            self.request = request
            self.house.step(1 / 60, request, False, 0.0, self.windows)
            self.max_flow = max(self.max_flow, self.house.boiler.water)
            self.minute += 1

    def temp(self, key: str) -> float:
        return self.rooms[key].temperature


@pytest.fixture
def fake_devices():
    """Sends the integration's writes to the house of the running test."""
    holder: dict[str, SimHouse] = {}

    async def _call(self, domain, service, data, key=None):
        await holder["house"].call(domain, service, data, key)

    with patch("custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call", _call):
        yield holder


async def _start_sim(
    hass: HomeAssistant, fake_devices: dict, options: dict[str, Any] | None = None
) -> tuple[SimHouse, MockConfigEntry]:
    house = SimHouse(hass)
    fake_devices["house"] = house
    house.diyless_topic = fake_devices.get("diyless_topic")
    house.publish_rooms()
    house.publish_boiler()
    for key in house.rooms:
        hass.states.async_set(f"climate.trv_{key}", "heat", TRV_ATTRS)
    hass.states.async_set("number.trv_living_ext", "16.0", {"min": -10, "max": 50, "step": 0.1})
    hass.states.async_set("binary_sensor.garden_door", "off")
    hass.states.async_set("climate.boiler", "heat", {"temperature": 10})
    hass.states.async_set("switch.ch_enabled", "off")
    hass.states.async_set("input_boolean.somebody_home", "on")
    hass.states.async_set("zone.home", "2")
    hass.states.async_set("number.kp", str(house.house.pid.kp))
    hass.states.async_set("number.ki", str(house.house.pid.ki))
    hass.states.async_set("number.kd", "0")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        options=options or {},
        subentries_data=[
            ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None),
            ConfigSubentryData(data=OFFICE, subentry_type="room", title="Office", unique_id=None),
            ConfigSubentryData(data=HALLWAY, subentry_type="room", title="Hallway", unique_id=None),
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return house, entry


@pytest.fixture
async def sim(hass: HomeAssistant, fake_devices) -> SimHouse:
    house, _entry = await _start_sim(hass, fake_devices)
    return house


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


# ------------------------------------------------- the v2 scheduler (#224)
# Monday 30 November 2026, 05:00 in Amsterdam (CET, UTC+1)
MONDAY_FIVE = datetime(2026, 11, 30, 4, 0, tzinfo=UTC)
LIVING_WEEK = [
    [
        {"time": "00:00", "preset": "eco", "mode": "at"},
        {"time": "07:00", "preset": "warm", "mode": "at"},
        {"time": "22:00", "preset": "eco", "mode": "at"},
    ]
    for _ in range(7)
]


async def _scheduled_sim(
    hass: HomeAssistant, fake_devices: dict, freezer: FrozenDateTimeFactory, options: dict[str, Any] | None = None
) -> tuple[SimHouse, MockConfigEntry]:
    """The house on a Monday at 05:00, Living on Eco, Warm 07:00 to 22:00, Eco; the other rooms off."""
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(MONDAY_FIVE)
    house, entry = await _start_sim(hass, fake_devices, options)
    await _service(hass, "set_schedule", "climate.living", scheduling="on", week=LIVING_WEEK)
    await hass.services.async_call(
        "climate", "set_hvac_mode", {"entity_id": "climate.living", "hvac_mode": "heat"}, blocking=True
    )
    for room in ("office", "hallway"):
        await _service(hass, "set_schedule", f"climate.{room}", scheduling="off")
    await house.run(freezer, 1)
    return house, entry


async def _service(hass: HomeAssistant, service: str, entity: str | None = None, **data: Any) -> None:
    if entity is not None:
        data["entity_id"] = entity
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


def _local_hour(hass: HomeAssistant) -> float:
    now = dt_util.as_local(dt_util.utcnow())
    return now.hour + now.minute / 60


@pytest.mark.v2_schedules
async def test_switch_point_starts_the_warm_up_and_eco_ends_it(
    hass: HomeAssistant, fake_devices, freezer: FrozenDateTimeFactory
) -> None:
    sim, _entry = await _scheduled_sim(hass, fake_devices, freezer)
    assert hass.states.get("climate.living").attributes["preset_mode"] == "eco"
    await sim.run(freezer, 118)  # to 06:59 (the setup ran the first minute)
    # Eco (15) is below the room: the room is on (CH switch on) but asks no heat
    assert hass.states.get("sensor.heating_winning_room").state == "Off"
    assert sim.boiler_target == 10.0
    await sim.run(freezer, 2)
    assert hass.states.get("climate.living").attributes["preset_mode"] == "warm"
    assert hass.states.get("sensor.heating_winning_room").state == "Living"
    assert sim.boiler_target == 19.0
    await sim.run(freezer, 180)  # to 10:00
    assert sim.temp("living") >= 18.8  # Warm is 19
    await sim.run(freezer, 12 * 60 + 5)  # past 22:00
    assert hass.states.get("climate.living").attributes["preset_mode"] == "eco"
    assert sim.boiler_target == 10.0
    assert sim.rooms["living"].trvs[0].target == 15.0


@pytest.mark.v2_schedules
async def test_override_ends_at_the_next_switch_point(
    hass: HomeAssistant, fake_devices, freezer: FrozenDateTimeFactory
) -> None:
    sim, _entry = await _scheduled_sim(hass, fake_devices, freezer)
    await sim.run(freezer, 5 * 60)  # 10:00, on Warm
    await _service(hass, "set_override", "climate.living", temperature=21.0)
    await sim.run(freezer, 3 * 60)
    living = hass.states.get("climate.living")
    assert living.attributes["temperature"] == 21.0
    assert living.attributes["override"] is not None
    assert sim.temp("living") > 19.5  # heated past Warm
    await sim.run(freezer, 9 * 60 + 5)  # past 22:00
    living = hass.states.get("climate.living")
    assert living.attributes["override"] is None
    assert living.attributes["preset_mode"] == "eco"
    assert sim.boiler_target == 10.0


@pytest.mark.v2_schedules
async def test_suspend_holds_15_and_resume_heats_again(
    hass: HomeAssistant, fake_devices, freezer: FrozenDateTimeFactory
) -> None:
    sim, _entry = await _scheduled_sim(hass, fake_devices, freezer)
    await sim.run(freezer, 3 * 60)  # 08:00, warming up
    assert sim.ch_enabled
    await _service(hass, "suspend_schedules")
    await sim.run(freezer, 5)
    assert hass.states.get("climate.living").attributes["temperature"] == 15.0
    assert sim.boiler_target == 10.0
    cooled = sim.temp("living")
    await sim.run(freezer, 60)
    assert sim.temp("living") < cooled
    await _service(hass, "resume_schedules")
    await sim.run(freezer, 5)
    assert hass.states.get("climate.living").attributes["temperature"] == 19.0
    assert sim.boiler_target == 19.0


@pytest.mark.v2_schedules
async def test_away_stops_the_schedule_and_guest_mode_brings_it_back(
    hass: HomeAssistant, fake_devices, freezer: FrozenDateTimeFactory
) -> None:
    sim, _entry = await _scheduled_sim(hass, fake_devices, freezer, {"feature_guest_mode": True})
    await sim.run(freezer, 3 * 60)  # 08:00 on Warm
    assert sim.ch_enabled
    hass.states.async_set("input_boolean.somebody_home", "off")
    await sim.run(freezer, 5)
    assert not sim.ch_enabled
    assert sim.boiler_target == 10.0
    await _service(hass, "set_guest_mode", config_entry_id=_entry.entry_id, on=True)
    await sim.run(freezer, 5)
    assert sim.ch_enabled
    assert sim.boiler_target == 19.0


# ------------------------------------------------ learning features (#224)
@pytest.mark.v2_schedules
async def test_a_scheduled_warm_up_is_recorded_and_judged(
    hass: HomeAssistant, fake_devices, freezer: FrozenDateTimeFactory
) -> None:
    """The learning features watch the morning warm-up the schedule starts, from the house's own sensors."""
    options = {
        "learning": True,
        "learn_outdoor": "sensor.outdoor",
        "learn_gas": "sensor.gas",
        "learn_flame": "binary_sensor.flame",
        "learn_dhw": "binary_sensor.dhw",
        "learn_ch_active": "binary_sensor.ch_active",
        "learn_people": "zone.home",
        "learn_kp": "number.kp",
        "learn_ki": "number.ki",
        "learn_kd": "number.kd",
    }
    sim, entry = await _scheduled_sim(hass, fake_devices, freezer, options)
    runner = entry.runtime_data.learning
    await sim.run(freezer, 7 * 60)  # to 12:00: warm-up from 07:00, watch until the first reheat or 90 minutes
    records = store.read_episodes(runner.f_episodes)
    assert len(records) == 1
    record = records[0]
    assert record["area"] == "Living"
    assert record["kind"] == "warm_up"
    assert record["start"].startswith("2026-11-30T07:0")
    assert record["rise_min"] is not None
    assert 60 <= record["rise_min"] <= 240
    assert record["flame_starts"] >= 1
    assert record["overshoot"] is not None
    assert record["overshoot"] < 1.0
    assert record["outdoor_band"] == "0_8"
    assert not record["invalid_reasons"], record["invalid_reasons"]


@pytest.mark.parametrize("expected_lingering_timers", [True])  # the MQTT client of mqtt_mock
async def test_learning_reads_the_boiler_from_a_fake_diyless(
    hass: HomeAssistant, fake_devices, freezer: FrozenDateTimeFactory, mqtt_mock
) -> None:
    """The warm-up is recorded from what a stock DIYLess publishes, with no boiler fields set by hand (#258)."""
    from .test_diyless import STATE_TOPIC, register_diyless_boiler

    register_diyless_boiler(hass)
    options = {
        "learning": True,
        "learn_diyless": True,
        "learn_outdoor": "sensor.outdoor",
        "learn_gas": "sensor.gas",
        "learn_people": "zone.home",
    }
    fake_devices["diyless_topic"] = STATE_TOPIC
    sim, entry = await _scheduled_sim(hass, fake_devices, freezer, options)
    assert entry.runtime_data.diyless is not None
    runner = entry.runtime_data.learning
    await sim.run(freezer, 7 * 60)
    records = store.read_episodes(runner.f_episodes)
    assert len(records) == 1
    assert records[0]["kind"] == "warm_up"
    assert records[0]["flame_starts"] >= 1
    assert not records[0]["invalid_reasons"], records[0]["invalid_reasons"]
    assert hass.states.get("sensor.heating_boiler_water_pressure").state == "1.8"
    assert hass.states.get("binary_sensor.heating_boiler_flame").state in ("on", "off")
