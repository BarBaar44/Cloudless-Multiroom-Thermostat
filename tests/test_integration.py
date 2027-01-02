"""End to end tests on a real Home Assistant core with fake devices."""

from __future__ import annotations

import math
import time
from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import restore_state
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.cloudless_multiroom_thermostat.config_flow import cleared_fields, learning_schema
from custom_components.cloudless_multiroom_thermostat.const import CURVE_BANDS, DOMAIN, curve_key
from custom_components.cloudless_multiroom_thermostat.controller import HeatingController
from custom_components.cloudless_multiroom_thermostat.room_store import store_key

_REAL_CALL = HeatingController._call

LIVING = {
    "name": "Living",
    "temperature_sensor": "sensor.living_temp",
    "trvs": ["climate.trv_living"],
    "external_temperature_inputs": ["number.trv_living_ext"],
    "window_sensors": ["binary_sensor.garden_door"],
    "window_open_delay": 120,
    "window_close_delay": 60,
    "eco_temperature": 15.0,
    "warm_temperature": 19.0,
    "overshoot_buffer": 1.0,
    "min_temp": 5.0,
    "max_temp": 25.0,
    "target_temp_step": 0.5,
}
OFFICE = {
    **LIVING,
    "name": "Office",
    "temperature_sensor": "sensor.office_temp",
    "trvs": ["climate.trv_office"],
    "external_temperature_inputs": [],
    "window_sensors": [],
    "warm_temperature": 18.0,
}
HALLWAY = {
    **OFFICE,
    "name": "Hallway",
    "temperature_sensor": "sensor.hallway_temp",
    "trvs": ["climate.trv_hallway"],
    "drives_heat_source": False,
}
SYSTEM = {
    "heat_source_type": "climate",
    "heat_source_entity": "climate.boiler",
    "ch_switch": "switch.ch_enabled",
    "off_temperature": 10.0,
    "presence_entity": "input_boolean.somebody_home",
    "away_mode": "off",
    "skip_unchanged_writes": True,
    "external_temp_heartbeat": 60,
}
TRV_ATTRS = {"temperature": 15, "min_temp": 5, "max_temp": 30, "target_temp_step": 0.5}


def fake_clock() -> dict[str, Any]:
    """A clock for patching controller._clock: after the sends the setup made, in whole seconds.

    Whole seconds keep the steps a test adds exact: time.monotonic() + 300 - time.monotonic() can come out as
    299.99999999999994, just under a 300 s delay, depending on how long the machine has been up.
    """
    return {"now": float(math.ceil(time.monotonic()))}


class Calls:
    """Records every write the controller makes instead of calling services."""

    def __init__(self) -> None:
        self.items: list[tuple[str, str, dict[str, Any]]] = []

    def last(self, entity_id: str) -> tuple[str, dict[str, Any]] | None:
        for domain_service in reversed(self.items):
            if domain_service[2]["entity_id"] == entity_id:
                return domain_service[1], domain_service[2]
        return None

    def clear(self) -> None:
        self.items.clear()


def _states(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.living_temp", "18.0", {"device_class": "temperature"})
    hass.states.async_set("sensor.office_temp", "17.0", {"device_class": "temperature"})
    hass.states.async_set("climate.trv_living", "heat", TRV_ATTRS)
    hass.states.async_set("climate.trv_office", "heat", TRV_ATTRS)
    hass.states.async_set("sensor.hallway_temp", "14.0", {"device_class": "temperature"})
    hass.states.async_set("climate.trv_hallway", "heat", TRV_ATTRS)
    hass.states.async_set("number.trv_living_ext", "16.0", {"min": -10, "max": 50, "step": 0.1})
    hass.states.async_set("binary_sensor.garden_door", "off")
    hass.states.async_set("climate.boiler", "heat", {"temperature": 10})
    hass.states.async_set("switch.ch_enabled", "off")
    hass.states.async_set("input_boolean.somebody_home", "on")


async def _tick(hass: HomeAssistant, seconds: float = 2) -> None:
    """Advance time, then once more so a recompute queued by a fired timer runs too."""
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds + 2))
    await hass.async_block_till_done()


@pytest.fixture
async def setup(hass: HomeAssistant):
    _states(hass)
    calls = Calls()

    async def _fake_call(self, domain, service, data, key=None):
        calls.items.append((domain, service, dict(data)))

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
        _fake_call,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        await _tick(hass)
        yield entry, calls


async def _heat(hass: HomeAssistant, entity_id: str) -> None:
    """Turn a room on at the target it had: turning on alone starts at the room temperature (2.0.6)."""
    target = hass.states.get(entity_id).attributes["temperature"]
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": entity_id, "hvac_mode": "heat", "temperature": target},
        blocking=True,
    )
    await _tick(hass)


async def test_entities_created(hass: HomeAssistant, setup) -> None:
    state = hass.states.get("climate.living")
    assert state is not None
    assert state.state == "off"
    assert state.attributes["preset_mode"] == "warm"
    assert state.attributes["temperature"] == 19.0
    assert hass.states.get("climate.office") is not None
    assert hass.states.get("binary_sensor.living_window") is not None
    assert hass.states.get("binary_sensor.office_window") is None
    assert hass.states.get("sensor.heating_winning_room").state == "Off"


async def test_startup_pushes_external_temperature(hass: HomeAssistant, setup) -> None:
    _, calls = setup
    assert calls.last("number.trv_living_ext") == ("set_value", {"entity_id": "number.trv_living_ext", "value": 18.0})


async def test_winner_gets_buffer_passenger_does_not(hass: HomeAssistant, setup) -> None:
    _, calls = setup
    calls.clear()
    await _heat(hass, "climate.living")  # 19 vs 18: delta 1
    await _heat(hass, "climate.office")  # 18 vs 17: delta 1, Living came first and ties lose
    assert hass.states.get("sensor.heating_winning_room").state == "Living"
    assert calls.last("climate.trv_living")[1]["temperature"] == 20.0
    assert calls.last("climate.trv_office")[1]["temperature"] == 18.0
    assert calls.last("climate.boiler")[1]["temperature"] == 19.0
    assert calls.last("switch.ch_enabled")[0] == "turn_on"
    assert hass.states.get("sensor.heating_winning_room_temperature").state == "18.0"
    assert hass.states.get("climate.living").attributes["hvac_action"] == "heating"
    assert hass.states.get("climate.office").attributes["role"] == "passenger"

    # Office gets colder: it takes over, buffer moves with it
    hass.states.async_set("climate.trv_living", "heat", {**TRV_ATTRS, "temperature": 20})
    hass.states.async_set("climate.trv_office", "heat", {**TRV_ATTRS, "temperature": 18})
    hass.states.async_set("sensor.office_temp", "15.0", {"device_class": "temperature"})
    await _tick(hass)
    assert hass.states.get("sensor.heating_winning_room").state == "Office"
    assert calls.last("climate.trv_office")[1]["temperature"] == 19.0
    assert calls.last("climate.trv_living")[1]["temperature"] == 19.0
    assert calls.last("climate.boiler")[1]["temperature"] == 18.0


async def test_winner_does_not_swap_between_two_equally_cold_rooms(hass: HomeAssistant, setup) -> None:
    """0.1 °C colder is not enough to take over, 0.2 °C is (#561)."""
    _, calls = setup
    await _heat(hass, "climate.living")  # 19 vs 18: delta 1
    await _heat(hass, "climate.office")  # 18 vs 17: delta 1
    calls.clear()

    hass.states.async_set("sensor.office_temp", "16.9", {"device_class": "temperature"})
    await _tick(hass)
    assert hass.states.get("sensor.heating_winning_room").state == "Living"

    hass.states.async_set("sensor.office_temp", "16.8", {"device_class": "temperature"})
    await _tick(hass)
    assert hass.states.get("sensor.heating_winning_room").state == "Office"


async def test_role_uses_the_same_rounding_as_the_winner(hass: HomeAssistant, setup) -> None:
    """0.04 below target rounds to no demand: no winner, and the room doesn't claim to call for heat."""
    _, _calls = setup
    hass.states.async_set("sensor.living_temp", "18.96", {"device_class": "temperature"})
    await _heat(hass, "climate.living")  # warm 19 vs 18.96
    assert hass.states.get("sensor.heating_winning_room").state == "Off"
    assert hass.states.get("climate.living").attributes["role"] == "reached"

    hass.states.async_set("sensor.living_temp", "18.94", {"device_class": "temperature"})
    await _tick(hass)
    assert hass.states.get("sensor.heating_winning_room").state == "Living"
    assert hass.states.get("climate.living").attributes["role"] == "winner"


async def test_room_that_does_not_drive_only_heats_along(hass: HomeAssistant, setup) -> None:
    _, calls = setup
    calls.clear()
    await _heat(hass, "climate.hallway")  # 18 vs 14: the biggest gap, but it may not drive
    assert hass.states.get("sensor.heating_winning_room").state == "Off"
    assert calls.last("climate.trv_hallway")[1]["temperature"] == 18.0
    assert calls.last("climate.boiler") is None
    assert calls.last("switch.ch_enabled") is None
    hallway = hass.states.get("climate.hallway")
    assert hallway.attributes["role"] == "waiting"
    assert hallway.attributes["hvac_action"] == "idle"
    assert hallway.attributes["drives_heat_source"] is False
    assert hass.states.get("climate.living").attributes["drives_heat_source"] is True

    # Living drives the boiler; the hallway heats along without the buffer
    hass.states.async_set("climate.trv_hallway", "heat", {**TRV_ATTRS, "temperature": 18})
    await _heat(hass, "climate.living")
    assert hass.states.get("sensor.heating_winning_room").state == "Living"
    assert calls.last("climate.boiler")[1]["temperature"] == 19.0
    assert calls.last("climate.trv_hallway")[1]["temperature"] == 18.0
    hallway = hass.states.get("climate.hallway")
    assert hallway.attributes["role"] == "passenger"
    assert hallway.attributes["hvac_action"] == "heating"


async def test_window_pauses_and_resumes(hass: HomeAssistant, setup) -> None:
    _, calls = setup
    await _heat(hass, "climate.living")
    hass.states.async_set("climate.boiler", "heat", {"temperature": 19})
    calls.clear()
    hass.states.async_set("binary_sensor.garden_door", "on")
    await _tick(hass, 30)
    assert hass.states.get("binary_sensor.living_paused").state == "off"  # still within delay
    await _tick(hass, 125)
    assert hass.states.get("binary_sensor.living_window").state == "on"
    paused = hass.states.get("binary_sensor.living_paused")
    assert paused.state == "on"
    assert paused.attributes["reason"] == "window"
    assert calls.last("climate.trv_living")[1]["temperature"] == 10.0
    assert calls.last("climate.boiler")[1]["temperature"] == 10.0
    # The room keeps its own mode and target
    living = hass.states.get("climate.living")
    assert living.state == "heat"
    assert living.attributes["temperature"] == 19.0

    hass.states.async_set("climate.trv_living", "heat", {**TRV_ATTRS, "temperature": 10})
    hass.states.async_set("climate.boiler", "heat", {"temperature": 10})
    hass.states.async_set("binary_sensor.garden_door", "off")
    await _tick(hass, 65)
    assert hass.states.get("binary_sensor.living_paused").state == "off"
    assert calls.last("climate.trv_living")[1]["temperature"] == 20.0
    assert calls.last("climate.boiler")[1]["temperature"] == 19.0


async def test_away_off_and_return(hass: HomeAssistant, setup) -> None:
    _, calls = setup
    await _heat(hass, "climate.living")
    hass.states.async_set("climate.boiler", "heat", {"temperature": 19})
    calls.clear()
    hass.states.async_set("input_boolean.somebody_home", "off")
    await _tick(hass)
    assert hass.states.get("binary_sensor.living_paused").attributes["reason"] == "away"
    assert calls.last("switch.ch_enabled") is None or calls.last("switch.ch_enabled")[0] == "turn_off"
    assert calls.last("climate.boiler")[1]["temperature"] == 10.0
    hass.states.async_set("input_boolean.somebody_home", "on")
    hass.states.async_set("climate.boiler", "heat", {"temperature": 10})
    await _tick(hass)
    assert hass.states.get("binary_sensor.living_paused").state == "off"
    assert calls.last("climate.boiler")[1]["temperature"] == 19.0


async def test_presets_and_manual_target(hass: HomeAssistant, setup) -> None:
    await hass.services.async_call(
        "climate", "set_preset_mode", {"entity_id": "climate.living", "preset_mode": "eco"}, blocking=True
    )
    state = hass.states.get("climate.living")
    assert state.attributes["preset_mode"] == "eco"
    assert state.attributes["temperature"] == 15.0
    await hass.services.async_call(
        "climate", "set_temperature", {"entity_id": "climate.living", "temperature": 20.5}, blocking=True
    )
    state = hass.states.get("climate.living")
    assert state.attributes["preset_mode"] == "none"
    assert state.attributes["temperature"] == 20.5


async def test_pause_resume_and_all_off_services(hass: HomeAssistant, setup) -> None:
    await _heat(hass, "climate.living")
    await hass.services.async_call(DOMAIN, "pause_room", {"entity_id": "climate.living"}, blocking=True)
    await _tick(hass)
    assert hass.states.get("binary_sensor.living_paused").attributes["reason"] == "manual"
    await hass.services.async_call(DOMAIN, "resume_room", {"entity_id": "climate.living"}, blocking=True)
    await _tick(hass)
    assert hass.states.get("binary_sensor.living_paused").state == "off"
    await hass.services.async_call(DOMAIN, "set_all_off", {}, blocking=True)
    await _tick(hass)
    assert hass.states.get("climate.living").state == "off"


@pytest.mark.v2_schedules
async def test_config_flow_creates_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "House", "heat_source_type": "switch"}
    )
    assert result["step_id"] == "heat_source"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"heat_source_entity": "switch.boiler", "hysteresis": 0.3}
    )
    # Setup asks only for the heat source and the first room (#120)
    assert result["step_id"] == "room"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], _room_step("Living"))
    assert result["step_id"] == "room_sensors"
    fields = {str(k) for k in result["data_schema"].schema}
    assert "window_sensors" not in fields  # the Windows feature is off on a new system
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"temperature_sensor": "sensor.living_temp", "pump": {}}
    )
    assert result["step_id"] == "room_schedule"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"initial_schedule": "default_week"})
    # The last question: Control now (the default) or start in shadow mode (#312)
    assert result["step_id"] == "start"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"mode": "control"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["mode"] == "control"
    assert "guided_start" not in result["data"]
    assert result["title"] == "House"
    assert result["data"]["heat_source_type"] == "switch"
    entry = result["result"]
    await hass.async_block_till_done()
    [room] = entry.subentries.values()
    assert room.title == "Living"
    week = entry.runtime_data.schedules.data["rooms"][room.subentry_id]["week"]
    assert week[0][0]["preset"] == "eco"
    assert entry.runtime_data.feature("feature_presence") is False
    # Learning starts on for a new system, observing only (#309)
    assert entry.options["learning"] is True
    assert entry.runtime_data.learning is not None
    assert not entry.options.get("learn_auto_apply")
    assert not entry.options.get("learn_curve")


@pytest.mark.v2_schedules
async def test_new_system_learning_fills_what_it_knows(hass: HomeAssistant) -> None:
    """People at home from zone.home, and a DIYLess reads its own telemetry (#309)."""
    hass.states.async_set("zone.home", "1")
    with patch("custom_components.cloudless_multiroom_thermostat.config_flow.diyless_mac", return_value="aabbcc"):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"name": "House", "heat_source_type": "switch"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"heat_source_entity": "switch.boiler", "hysteresis": 0.3}
        )
        result = await hass.config_entries.flow.async_configure(result["flow_id"], _room_step("Living"))
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"temperature_sensor": "sensor.living_temp", "pump": {}}
        )
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"initial_schedule": "default_week"})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"mode": "control"})
    options = result["result"].options
    assert options["learn_people"] == "zone.home"
    assert options["learn_diyless"] is True
    await hass.async_block_till_done()


async def test_switch_heat_source_hysteresis(hass: HomeAssistant) -> None:
    _states(hass)
    hass.states.async_set("switch.boiler", "off")
    calls = Calls()

    async def _fake_call(self, domain, service, data, key=None):
        calls.items.append((domain, service, dict(data)))

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Relay",
        data={
            **SYSTEM,
            "heat_source_type": "switch",
            "heat_source_entity": "switch.boiler",
            "hysteresis": 0.3,
            "ch_switch": None,
        },
        subentries_data=[ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None)],
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call",
        _fake_call,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await _tick(hass)
        await _heat(hass, "climate.living")  # 19 vs 18
        assert calls.last("switch.boiler")[0] == "turn_on"
        hass.states.async_set("switch.boiler", "on")
        hass.states.async_set("sensor.living_temp", "19.0", {"device_class": "temperature"})
        await _tick(hass)
        assert calls.last("switch.boiler")[0] == "turn_off"


async def test_options_flow_clears_optional_entities(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["settings", "mode", "features", "presence"]  # presence in use: on
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "settings"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "heat_source_entity": "climate.boiler",
            "off_temperature": 8,
            "skip_unchanged_writes": True,
            "external_temp_heartbeat": 30,
            "flow": {},
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["ch_switch"] is None
    assert entry.options.get("presence_entity", entry.data["presence_entity"]) == "input_boolean.somebody_home"
    assert entry.runtime_data.off_temp == 8


async def test_learning_page_clears_every_optional_field(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    schema = learning_schema({}, diyless=False)
    optional = cleared_fields(schema, {})
    assert {"learn_min_power", curve_key(CURVE_BANDS[0]), "learn_dhw_rate", "learn_outdoor"} <= optional
    numbers = {"learn_min_power": 8.0, "learn_dhw_rate": 0.02, **{curve_key(band): 45.0 for band in CURVE_BANDS}}
    hass.config_entries.async_update_entry(entry, options={"learning": True, **numbers})
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "learning"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"learn_room": next(iter(entry.subentries))}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert {key: entry.options[key] for key in optional} == dict.fromkeys(optional)


async def test_room_form_clears_gains_and_radiator_output(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    office = next(s for s in entry.subentries.values() if s.title == "Office")
    own = {"flow_kp": 30.0, "flow_ki": 0.01, "flow_kd": 10.0, "emitter_power": 1.5}
    hass.config_entries.async_update_entry(entry, options={"feature_windows": False})
    hass.config_entries.async_update_subentry(entry, office, data={**office.data, **own, "window_sensors": ["x.y"]})
    await hass.async_block_till_done()
    flows = hass.config_entries.subentries
    result = await entry.start_subentry_reconfigure_flow(hass, office.subentry_id)
    result = await flows.async_configure(
        result["flow_id"], {"name": "Office", "eco_temperature": 16, "warm_temperature": 20, "advanced": {}}
    )
    result = await flows.async_configure(result["flow_id"], {"temperature_sensor": "sensor.office_temp", "pump": {}})
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    data = entry.subentries[office.subentry_id].data
    assert not set(own) & set(data)
    assert data["window_sensors"] == ["x.y"]  # Windows off: not on the form, so kept


async def test_state_restored_after_reload(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    await _heat(hass, "climate.living")
    await hass.services.async_call(
        "climate", "set_temperature", {"entity_id": "climate.living", "temperature": 21}, blocking=True
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get("climate.living")
    assert state.state == "heat"
    assert state.attributes["temperature"] == 21


async def _set_living(hass: HomeAssistant, entity_id: str = "climate.living") -> None:
    """Living on, on Eco: nothing like what a room without saved state gets."""
    await _heat(hass, entity_id)
    await hass.services.async_call(
        "climate", "set_preset_mode", {"entity_id": entity_id, "preset_mode": "eco"}, blocking=True
    )
    await hass.services.async_call(DOMAIN, "pause_room", {"entity_id": entity_id}, blocking=True)


def _assert_living_kept(hass: HomeAssistant, entity_id: str = "climate.living") -> None:
    state = hass.states.get(entity_id)
    assert state.state == "heat"
    assert state.attributes["preset_mode"] == "eco"
    assert state.attributes["temperature"] == 15
    assert state.attributes["manual_pause"] is True


async def test_room_keeps_its_state_when_the_entity_id_is_renamed(hass: HomeAssistant, setup) -> None:
    await _set_living(hass)
    er.async_get(hass).async_update_entity("climate.living", new_entity_id="climate.lounge")
    await hass.async_block_till_done()
    _assert_living_kept(hass, "climate.lounge")


@pytest.mark.parametrize("rename", [False, True])
async def test_room_keeps_its_state_without_restore_data(hass: HomeAssistant, setup, rename: bool) -> None:
    """Disabled longer than the 7 days restore data is kept, or renamed while not loaded."""
    entry, _ = setup
    await _set_living(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    restore_state.async_get(hass).last_states.clear()
    entity_id = "climate.lounge" if rename else "climate.living"
    if rename:
        er.async_get(hass).async_update_entity("climate.living", new_entity_id=entity_id)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    _assert_living_kept(hass, entity_id)


async def test_room_states_of_a_newer_version_are_left_alone(
    hass: HomeAssistant, setup, hass_storage: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    entry, _ = setup
    assert await hass.config_entries.async_unload(entry.entry_id)
    newer = {"version": 2, "minor_version": 1, "key": store_key(entry.entry_id), "data": {"new": "shape"}}
    hass_storage[store_key(entry.entry_id)] = newer
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert "saved room states can't be read" in caplog.text
    await _set_living(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert hass_storage[store_key(entry.entry_id)] == newer


async def test_room_states_go_with_the_system(hass: HomeAssistant, setup, hass_storage: dict[str, Any]) -> None:
    entry, _ = setup
    await _set_living(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert store_key(entry.entry_id) in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert store_key(entry.entry_id) not in hass_storage


async def test_fresh_external_input_without_value_gets_written(hass: HomeAssistant) -> None:
    """A new TRV input reports unknown until its first write; it must still get one."""
    _states(hass)
    hass.states.async_set("number.trv_living_ext", "unknown", {"min": -10, "max": 50, "step": 0.1})
    calls = Calls()

    async def _fake_call(self, domain, service, data, key=None):
        calls.items.append((domain, service, dict(data)))

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        subentries_data=[ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None)],
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call",
        _fake_call,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await _tick(hass)
        assert calls.last("number.trv_living_ext") == (
            "set_value",
            {"entity_id": "number.trv_living_ext", "value": 18.0},
        )


ROOM_STEP = {
    k: v
    for k, v in OFFICE.items()
    if k in ("name", "eco_temperature", "warm_temperature", "overshoot_buffer", "min_temp", "max_temp")
}
SENSOR_STEP = {
    k: v
    for k, v in OFFICE.items()
    if k
    in (
        "temperature_sensor",
        "trvs",
        "external_temperature_inputs",
        "window_sensors",
        "window_open_delay",
        "window_close_delay",
    )
} | {"pump": {}}  # the frontend always sends a required section, empty or not (#351)


_ADVANCED = ("overshoot_buffer", "min_temp", "max_temp", "target_temp_step", "manual_change_hours")


def _room_step(name: str, **extra) -> dict:
    """The room form as the frontend sends it: expert fields in the Advanced section (#308)."""
    flat = {**ROOM_STEP, "name": name, "target_temp_step": "0.5", **extra}
    advanced = {k: v for k, v in flat.items() if k in _ADVANCED}
    return {**{k: v for k, v in flat.items() if k not in _ADVANCED}, "advanced": advanced}


@pytest.mark.v2_schedules
async def test_add_room_three_steps(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, "room"), context={"source": config_entries.SOURCE_USER})
    assert result["step_id"] == "user"
    fields = {str(k) for k in result["data_schema"].schema}
    assert "temperature_sensor" not in fields
    assert not {"area", "create_area"} & fields

    result = await flows.async_configure(result["flow_id"], _room_step("office"))
    assert result["errors"] == {"name": "name_exists"}
    result = await flows.async_configure(result["flow_id"], _room_step("Attic", min_temp=20.0, max_temp=18.0))
    assert result["errors"]["max_temp"] == "max_below_min"
    result = await flows.async_configure(result["flow_id"], _room_step("Attic"))
    assert result["step_id"] == "sensors"

    result = await flows.async_configure(result["flow_id"], {**SENSOR_STEP, "trvs": []})
    assert result["step_id"] == "schedule"
    result = await flows.async_configure(result["flow_id"], {"initial_schedule": "default_week"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    sub = next(s for s in entry.subentries.values() if s.title == "Attic")
    assert sub.data["target_temp_step"] == 0.5
    assert "area" not in sub.data
    # Eco and Warm live in the schedule file only (#112)
    assert "warm_temperature" not in sub.data
    assert entry.runtime_data.schedules.data["temperatures"][sub.subentry_id] == {"eco": 15.0, "warm": 18.0}
    # The schedule chosen in step 3: the default week, moved into the file too (#115, 2.0.1)
    assert "initial_schedule" not in sub.data
    week = entry.runtime_data.schedules.data["rooms"][sub.subentry_id]["week"]
    assert [(p["time"], p["preset"]) for p in week[0]] == [("00:00", "eco"), ("07:00", "warm"), ("22:00", "eco")]
    assert hass.states.get("climate.attic") is not None


async def test_edit_room_keeps_device_area_set_in_ha(hass: HomeAssistant, setup) -> None:
    """The user puts the room device in an area from HA; editing the room must not undo it."""
    from homeassistant.helpers import area_registry as ar
    from homeassistant.helpers import device_registry as dr

    entry, _ = setup
    office = next(s for s in entry.subentries.values() if s.title == "Office")
    study = ar.async_get(hass).async_create("Study")
    devices = dr.async_get(hass)
    device = devices.async_get_device_by_identifier((DOMAIN, office.subentry_id), entry.entry_id)
    devices.async_update_device(device.id, area_id=study.id)

    flows = hass.config_entries.subentries
    result = await entry.start_subentry_reconfigure_flow(hass, office.subentry_id)
    assert result["step_id"] == "reconfigure"
    result = await flows.async_configure(result["flow_id"], _room_step("Office", warm_temperature=21.0))
    assert result["step_id"] == "sensors"
    result = await flows.async_configure(result["flow_id"], SENSOR_STEP)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.runtime_data.rooms[office.subentry_id].warm_temp == 21.0  # kept in the schedule file (#112)
    assert devices.async_get_device_by_identifier((DOMAIN, office.subentry_id), entry.entry_id).area_id == study.id


async def test_rename_room_climate_keeps_entity(hass: HomeAssistant, setup) -> None:
    """Renaming a room climate's entity ID re-adds it under the new ID (the room device links to the system device by id)."""
    from homeassistant.helpers import device_registry as dr

    entry, _ = setup
    living = next(s for s in entry.subentries.values() if s.title == "Living")
    devices = dr.async_get(hass)
    system = devices.async_get_device_by_identifier((DOMAIN, entry.entry_id), entry.entry_id)
    room = devices.async_get_device_by_identifier((DOMAIN, living.subentry_id), entry.entry_id)
    assert room.via_device_id == system.id

    er.async_get(hass).async_update_entity("climate.living", new_entity_id="climate.virtual_thermostat_living")
    await hass.async_block_till_done()
    assert hass.states.get("climate.living") is None
    assert hass.states.get("climate.virtual_thermostat_living") is not None


async def test_winner_area_comes_from_device_area(hass: HomeAssistant, setup) -> None:
    from homeassistant.helpers import area_registry as ar
    from homeassistant.helpers import device_registry as dr

    entry, _ = setup
    living = next(s for s in entry.subentries.values() if s.title == "Living")
    lounge = ar.async_get(hass).async_create("Lounge")
    devices = dr.async_get(hass)
    device = devices.async_get_device_by_identifier((DOMAIN, living.subentry_id), entry.entry_id)
    devices.async_update_device(device.id, area_id=lounge.id)
    await _heat(hass, "climate.living")
    assert hass.states.get("sensor.heating_winning_room").attributes["area"] == "Lounge"


async def test_trv_that_is_off_is_set_back_to_heat(hass: HomeAssistant, setup) -> None:
    # The real writer, so the in-flight guard runs; the services are mocked
    with patch.object(HeatingController, "_call", _REAL_CALL):
        modes = async_mock_service(hass, "climate", "set_hvac_mode")
        async_mock_service(hass, "climate", "set_temperature")
        hass.states.async_set("climate.trv_office", "off", {**TRV_ATTRS, "hvac_modes": ["off", "heat"]})
        await _tick(hass)
        assert [(c.data["entity_id"], c.data["hvac_mode"]) for c in modes] == [("climate.trv_office", "heat")]
        # Another recompute before the TRV reports back doesn't resend it
        hass.states.async_set("sensor.office_temp", "17.2", {"device_class": "temperature"})
        await _tick(hass)
        assert len(modes) == 1


async def test_trv_without_heat_mode_is_left_alone(hass: HomeAssistant, setup) -> None:
    _, calls = setup
    calls.clear()
    hass.states.async_set("climate.trv_office", "off", {**TRV_ATTRS, "hvac_modes": ["off", "auto"]})
    await _tick(hass)
    assert not [c for c in calls.items if c[1] == "set_hvac_mode"]


async def test_edited_preset_temperature_applies(hass: HomeAssistant, setup) -> None:
    entry, _ = setup
    await _heat(hass, "climate.living")
    await hass.services.async_call(
        "climate", "set_preset_mode", {"entity_id": "climate.living", "preset_mode": "eco"}, blocking=True
    )
    await hass.services.async_call(
        "climate", "set_temperature", {"entity_id": "climate.office", "temperature": 21}, blocking=True
    )
    await _tick(hass)
    for title, changes in (("Living", {"eco_temperature": 16.0}), ("Office", {"max_temp": 20.0})):
        sub = next(s for s in entry.subentries.values() if s.title == title)
        hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, **changes})
        await hass.async_block_till_done()
    await _tick(hass)
    living = hass.states.get("climate.living")
    assert living.attributes["preset_mode"] == "eco"
    assert living.attributes["temperature"] == 16.0
    # A manual target stays manual, within the new maximum
    office = hass.states.get("climate.office")
    assert office.attributes["preset_mode"] == "none"
    assert office.attributes["temperature"] == 20.0


SELECT_OPTS = {"options": ["local_temperature", "remote_temperature", "remote_source_offline"]}


async def _setup_with_select(hass: HomeAssistant, select_state: str):
    """Living with a TRV sensor select (#160)."""
    _states(hass)
    hass.states.async_set("select.trv_living_sensor", select_state, SELECT_OPTS)
    calls = Calls()

    async def _fake_call(self, domain, service, data, key=None):
        # Keep the in-flight tracking of the real _call, so repeated writes are skipped
        value = data.get("temperature", data.get("value", data.get("option", service)))
        self._sent[key or data["entity_id"]] = (value, time.monotonic())
        calls.items.append((domain, service, dict(data)))

    living = {**LIVING, "external_sensor_selects": ["select.trv_living_sensor"]}
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        subentries_data=[ConfigSubentryData(data=living, subentry_type="room", title="Living", unique_id=None)],
    )
    entry.add_to_hass(hass)
    patcher = patch(
        "custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call",
        _fake_call,
    )
    patcher.start()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await _tick(hass)
    return entry, calls, patcher


async def test_select_on_local_is_put_on_remote(hass: HomeAssistant) -> None:
    _, calls, patcher = await _setup_with_select(hass, "local_temperature")
    try:
        assert calls.last("select.trv_living_sensor") == (
            "select_option",
            {"entity_id": "select.trv_living_sensor", "option": "remote_temperature"},
        )
        assert hass.states.get("climate.living").attributes["external_sensor_ignored"] is True
        # The TRV follows: no more writes, warning gone
        calls.clear()
        hass.states.async_set("select.trv_living_sensor", "remote_temperature", SELECT_OPTS)
        await _tick(hass)
        assert calls.last("select.trv_living_sensor") is None
        assert hass.states.get("climate.living").attributes["external_sensor_ignored"] is False
    finally:
        patcher.stop()


async def test_select_change_on_the_valve_is_undone(hass: HomeAssistant) -> None:
    _, calls, patcher = await _setup_with_select(hass, "remote_temperature")
    try:
        assert calls.last("select.trv_living_sensor") is None
        hass.states.async_set("select.trv_living_sensor", "unknown", SELECT_OPTS)
        await _tick(hass)
        assert calls.last("select.trv_living_sensor")[1]["option"] == "remote_temperature"
    finally:
        patcher.stop()


async def test_select_left_alone_without_room_sensor(hass: HomeAssistant) -> None:
    _, calls, patcher = await _setup_with_select(hass, "remote_temperature")
    try:
        hass.states.async_set("sensor.living_temp", "unavailable")
        await _tick(hass)
        hass.states.async_set("select.trv_living_sensor", "remote_source_offline", SELECT_OPTS)
        await _tick(hass)
        assert calls.last("select.trv_living_sensor") is None
        assert hass.states.get("climate.living").attributes["external_sensor_ignored"] is False
        # Sensor back: the TRV is put back on remote
        hass.states.async_set("sensor.living_temp", "18.5", {"device_class": "temperature"})
        await _tick(hass)
        assert calls.last("select.trv_living_sensor")[1]["option"] == "remote_temperature"
    finally:
        patcher.stop()


@pytest.mark.parametrize("failed", [False, True])
async def test_zha_sensor_switch_follows_the_room_sensor(hass: HomeAssistant, failed: bool) -> None:
    """ZHA has a switch where Zigbee2MQTT has a select (#648): on for the external sensor."""
    _states(hass)
    hass.states.async_set("switch.trv_living_external_sensor", "on" if failed else "off")
    calls = Calls()

    async def _fake_call(self, domain, service, data, key=None):
        self._sent[key or data["entity_id"]] = (service, time.monotonic())
        calls.items.append((domain, service, dict(data)))

    living = {**LIVING, "external_sensor_selects": ["switch.trv_living_external_sensor"]}
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        subentries_data=[ConfigSubentryData(data=living, subentry_type="room", title="Living", unique_id=None)],
    )
    entry.add_to_hass(hass)
    with patch("custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call", _fake_call):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await _tick(hass)
        if failed:
            room = next(r for r in entry.runtime_data.rooms.values() if r.name == "Living")
            room.lost = True
            entry.runtime_data.external.enforce(room)
            await _tick(hass)
        expected = "turn_off" if failed else "turn_on"
        assert calls.last("switch.trv_living_external_sensor")[0] == expected


async def test_select_without_clear_remote_option_is_left_alone(hass: HomeAssistant, caplog) -> None:
    _states(hass)
    hass.states.async_set("select.trv_living_sensor", "a", {"options": ["a", "b"]})
    calls = Calls()

    async def _fake_call(self, domain, service, data, key=None):
        calls.items.append((domain, service, dict(data)))

    living = {**LIVING, "external_sensor_selects": ["select.trv_living_sensor"]}
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        subentries_data=[ConfigSubentryData(data=living, subentry_type="room", title="Living", unique_id=None)],
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call",
        _fake_call,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await _tick(hass)
        assert calls.last("select.trv_living_sensor") is None
        assert hass.states.get("climate.living").attributes["external_sensor_ignored"] is False
        assert caplog.text.count("is clearly the external sensor") == 1


async def test_room_added_during_setup_waits_for_the_next_one(hass: HomeAssistant, setup) -> None:
    """Rooms added in quick succession: a subentry the controller doesn't know yet is skipped, not a crash."""
    from custom_components.cloudless_multiroom_thermostat import binary_sensor, climate

    entry, _ = setup
    office = next(s.subentry_id for s in entry.subentries.values() if s.title == "Office")
    room = entry.runtime_data.rooms.pop(office)
    added: list = []
    try:
        with patch.object(climate.entity_platform, "async_get_current_platform"):
            await climate.async_setup_entry(hass, entry, lambda ents, **kw: added.extend(ents))
        await binary_sensor.async_setup_entry(hass, entry, lambda ents, **kw: added.extend(ents))
    finally:
        entry.runtime_data.rooms[office] = room
    assert added
    assert all(e._room.room_id != office for e in added if hasattr(e, "_room"))


async def test_config_flow_refuses_a_heat_source_already_in_use(hass: HomeAssistant) -> None:
    """One heating system per heat source: a second would fight the first over it."""
    MockConfigEntry(domain=DOMAIN, title="House", data={**SYSTEM, "heat_source_entity": "switch.boiler"}).add_to_hass(
        hass
    )
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "House 2", "heat_source_type": "switch"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"heat_source_entity": "switch.boiler", "hysteresis": 0.3}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"heat_source_entity": "already_configured"}


def _initial_form_data(schema: list[dict[str, Any]]) -> dict[str, Any]:
    """What the frontend's computeInitialHaFormData opens the form with.

    A field's own suggested value wins, then its default; only a field with
    neither (a section) is looked into.
    """
    data: dict[str, Any] = {}
    for field in schema:
        suggested = (field.get("description") or {}).get("suggested_value")
        if suggested is not None:
            data[field["name"]] = suggested
        elif "default" in field:
            data[field["name"]] = field["default"]
        elif field.get("type") == "expandable":
            inner = _initial_form_data(field["schema"])
            if field.get("required") or inner:
                data[field["name"]] = inner
    return data


def test_sections_open_with_the_stored_values() -> None:
    """The forms open with what is stored inside each section, not an empty one (#351)."""
    import probatio  # what Home Assistant serializes a form with (helpers/data_entry_flow.py)
    from homeassistant.helpers import config_validation as cv

    from custom_components.cloudless_multiroom_thermostat.config_flow import (
        ROOM_SCHEMA,
        heat_source_schema,
        nest,
        sensors_schema,
    )

    flow = config_entries.ConfigFlow()
    cases = (
        (heat_source_schema("climate", flow_open=True), {"flow_from_integration": True, "flow_kp": 77.0}, "flow"),
        (ROOM_SCHEMA, {"overshoot_buffer": 0.7}, "advanced"),
        (sensors_schema(windows=False, pump_open=True), {"pump_switch": "switch.floor_pump"}, "pump"),
    )
    for schema, stored, section in cases:
        shown = flow.add_suggested_values_to_schema(schema, nest(schema, stored))
        serialized = probatio.to_field_list(shown, custom_serializer=cv.custom_serializer)
        assert "default" not in next(f for f in serialized if f["name"] == section)
        opened = _initial_form_data(serialized)[section]
        assert {k: opened.get(k) for k in stored} == stored


async def test_climate_reports_each_valve_as_read(hass: HomeAssistant, setup) -> None:
    """The card shows these and has no rule of its own (#530)."""

    def valve() -> dict[str, Any]:
        return hass.states.get("climate.living").attributes["valves"]["climate.trv_living"]

    assert valve() == {"position": None, "open": None}
    hass.states.async_set("climate.trv_living", "heat", {**TRV_ATTRS, "valve_position": 10})
    await _tick(hass)
    assert valve() == {"position": 10.0, "open": False}
    hass.states.async_set("climate.trv_living", "heat", {**TRV_ATTRS, "hvac_action": "heating"})
    await _tick(hass)
    assert valve() == {"position": None, "open": True}
    hass.states.async_remove("climate.trv_living")
    await _tick(hass)
    assert valve() == {"position": None, "open": None}


@pytest.mark.parametrize("presence", ["unknown", "unavailable", None])
async def test_unknown_presence_counts_as_home(hass: HomeAssistant, setup, presence: str | None) -> None:
    """Design rule 2: when in doubt, stay warm."""
    await _heat(hass, "climate.living")
    hass.states.async_set("input_boolean.somebody_home", "off")
    await _tick(hass)
    assert hass.states.get("binary_sensor.living_paused").attributes["reason"] == "away"
    if presence is None:
        hass.states.async_remove("input_boolean.somebody_home")
    else:
        hass.states.async_set("input_boolean.somebody_home", presence)
    await _tick(hass)
    assert hass.states.get("binary_sensor.living_paused").state == "off"
    assert hass.states.get("sensor.heating_winning_room").state == "Living"


async def test_off_with_a_higher_temperature_stays_off(hass: HomeAssistant, setup) -> None:
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": "climate.living", "hvac_mode": "off", "temperature": 22},
        blocking=True,
    )
    await _tick(hass)
    state = hass.states.get("climate.living")
    assert state.state == "off"
    assert state.attributes["temperature"] == 22.0


async def test_heat_source_target_goes_on_its_own_step(hass: HomeAssistant, setup) -> None:
    """20.3 on a 0.5 step thermostat is sent as 20.5, once (#562)."""
    entry, calls = setup
    hass.states.async_set("climate.boiler", "heat", {"temperature": 15.0, "target_temp_step": 0.5})
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": "climate.living", "hvac_mode": "heat", "temperature": 20.3},
        blocking=True,
    )
    await _tick(hass)
    assert calls.last("climate.boiler")[1]["temperature"] == 20.5
    hass.states.async_set("climate.boiler", "heat", {"temperature": 20.5, "target_temp_step": 0.5})
    calls.clear()
    await _tick(hass)
    await entry.runtime_data._async_apply()
    assert calls.last("climate.boiler") is None


async def test_removing_the_system_removes_the_valve_and_trv_repairs(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    registry = ir.async_get(hass)
    keys = (f"valves_closed_{entry.entry_id}", f"trv_not_confirming_{entry.entry_id}")
    for key in keys:
        ir.async_create_issue(
            hass, DOMAIN, key, is_fixable=False, severity=ir.IssueSeverity.WARNING, translation_key="valves_closed"
        )
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not [key for key in keys if registry.async_get_issue(DOMAIN, key)]


async def test_fahrenheit_sensor_is_converted(hass, setup) -> None:
    hass.states.async_set("sensor.living_temp", "68", {"device_class": "temperature", "unit_of_measurement": "°F"})
    await hass.async_block_till_done()
    assert hass.states.get("climate.living").attributes["current_temperature"] == 20.0


async def test_switching_home_assistant_to_fahrenheit_stops_the_system(hass, setup) -> None:
    entry, _ = setup
    await hass.config.async_update(unit_system="us_customary")
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert entry.error_reason_translation_key == "fahrenheit"

    # Back to Celsius, a reload starts it again
    await hass.config.async_update(unit_system="metric")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
