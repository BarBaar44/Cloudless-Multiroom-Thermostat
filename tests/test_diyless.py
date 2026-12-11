"""Boiler telemetry from a DIYLess thermostat on its stock firmware (#258)."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_mqtt_message

from custom_components.cloudless_multiroom_thermostat.const import (
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_DHW,
    CONF_LEARN_FLAME,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_GAS,
    CONF_LEARN_WATER,
    DOMAIN,
)
from custom_components.cloudless_multiroom_thermostat.diyless import _online, _value, diyless_mac, find_mac

from .test_integration import LIVING, OFFICE, SYSTEM, _states

MAC = "CCDBA79784CC"
STATE_TOPIC = f"diyless_thermostat_{MAC}/stat/things/thermostat/properties"
AVAIL_TOPIC = f"diyless_thermostat_{MAC}/avail"

# Taken from the sample DIYLess posted in #157 (fields the integration doesn't use left out)
SAMPLE: dict[str, Any] = {
    "idx": f"diyless_{MAC}",
    "targetTemperature": 21.5,
    "mode": "heat",
    "CHEnabled": True,
    "CHState": False,
    "CHTemperature": 48,
    "CHPressure": 1.949219,
    "CHRetTemp": 0,
    "DHWState": False,
    "FlameState": False,
    "FlameLevel": 99,
    "FaultState": False,
    "CHSetpoint": 10,
    "chMax": 0,
}
AVAIL = {"climate": "online", "bleSensor": "offline", "ot": "online"}

LEARN = {"learning": True, "learn_diyless": True}


def register_diyless_boiler(hass: HomeAssistant, entity_id: str = "climate.boiler") -> None:
    """The heat source as MQTT discovery creates it: a device named after the board."""
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("mqtt", f"diyless_thermostat_{MAC}")}
    )
    er.async_get(hass).async_get_or_create(
        "climate",
        "test",
        "boiler",
        suggested_object_id=entity_id.removeprefix("climate."),
        device_id=device.id,
        config_entry=source,
    )


@pytest.fixture
def expected_lingering_timers() -> bool:
    """The MQTT client of the mqtt_mock fixture leaves its periodic timer behind."""
    return True


async def _noop(self, domain, service, data, key=None):
    return None


@pytest.fixture(autouse=True)
def _no_device_writes(hass: HomeAssistant, tmp_path):
    hass.config.config_dir = str(tmp_path)
    with patch("custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call", _noop):
        yield


async def _setup(hass: HomeAssistant, options: dict[str, Any], diyless: bool = True) -> MockConfigEntry:
    if diyless:
        register_diyless_boiler(hass)
    _states(hass)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        options=options,
        subentries_data=[
            ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None),
            ConfigSubentryData(data=OFFICE, subentry_type="room", title="Office", unique_id=None),
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _publish(hass: HomeAssistant, topic: str, payload: dict[str, Any] | str) -> None:
    async_fire_mqtt_message(hass, topic, payload if isinstance(payload, str) else json.dumps(payload))


def _state(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state.state


# ------------------------------------------------------------------ helpers


def test_find_mac() -> None:
    assert find_mac(f"diyless_thermostat_{MAC}") == MAC
    assert find_mac(f"diyless_{MAC.lower()}") == MAC
    assert find_mac(f"climate.diyless_thermostat_{MAC.lower()}_heating") == MAC
    assert find_mac("climate.diyless_thermostat") is None
    assert find_mac(f"diyless_thermostat_{MAC}FF") is None  # not a MAC
    assert find_mac(None) is None


def test_values_and_avail() -> None:
    assert _value(None, True) is None
    assert _value(0, True) is False
    assert _value("true", True) is True
    assert _value("48.5", False) == 48.5
    assert _value("n/a", False) is None
    assert _online(json.dumps(AVAIL)) is True
    assert _online(json.dumps({**AVAIL, "ot": "offline"})) is False
    assert _online("offline") is False
    assert _online(json.dumps({"climate": "online"})) is True
    assert _online("{}") is None


async def test_mac_from_device_unique_id_or_entity_id(hass: HomeAssistant) -> None:
    register_diyless_boiler(hass)
    assert diyless_mac(hass, "climate.boiler") == MAC
    er.async_get(hass).async_get_or_create("climate", "mqtt", f"diyless_thermostat_{MAC}_ch", suggested_object_id="ch")
    assert diyless_mac(hass, "climate.ch") == MAC
    assert diyless_mac(hass, f"climate.diyless_thermostat_{MAC.lower()}") == MAC
    assert diyless_mac(hass, "climate.other") is None
    assert diyless_mac(hass, "switch.boiler") is None
    assert diyless_mac(hass, None) is None


# ------------------------------------------------------------------ the sensors


async def test_state_message_feeds_the_sensors(hass: HomeAssistant, mqtt_mock) -> None:
    entry = await _setup(hass, LEARN)
    _publish(hass, AVAIL_TOPIC, AVAIL)
    _publish(hass, STATE_TOPIC, {**SAMPLE, "FlameState": True, "CHState": True})
    await hass.async_block_till_done()

    assert _state(hass, "binary_sensor.heating_boiler_flame") == "on"
    assert _state(hass, "binary_sensor.heating_boiler_central_heating") == "on"
    assert _state(hass, "binary_sensor.heating_boiler_hot_water") == "off"
    assert _state(hass, "binary_sensor.heating_boiler_fault") == "off"
    assert hass.states.get("binary_sensor.heating_boiler_fault").attributes["device_class"] == "problem"
    assert float(_state(hass, "sensor.heating_boiler_flow_temperature")) == 48
    assert float(_state(hass, "sensor.heating_boiler_requested_flow_temperature")) == 10
    assert float(_state(hass, "sensor.heating_boiler_modulation")) == 99
    assert float(_state(hass, "sensor.heating_boiler_water_pressure")) == pytest.approx(1.95, abs=0.01)

    runner = entry.runtime_data.learning
    assert runner._entity(CONF_LEARN_FLAME) == "binary_sensor.heating_boiler_flame"
    assert runner._entity(CONF_LEARN_DHW) == "binary_sensor.heating_boiler_hot_water"
    assert runner._entity(CONF_LEARN_CH_ACTIVE) == "binary_sensor.heating_boiler_central_heating"
    assert runner._entity(CONF_LEARN_WATER) == "sensor.heating_boiler_flow_temperature"
    assert runner._entity(CONF_LEARN_FLOW_REQUEST) == "sensor.heating_boiler_requested_flow_temperature"
    assert runner._entity(CONF_LEARN_GAS) is None  # not in the telemetry
    assert runner._is_on(CONF_LEARN_FLAME)
    assert runner._float(CONF_LEARN_WATER) == 48


async def test_offline_makes_the_sensors_unavailable(hass: HomeAssistant, mqtt_mock) -> None:
    await _setup(hass, LEARN)
    _publish(hass, STATE_TOPIC, SAMPLE)
    _publish(hass, AVAIL_TOPIC, {**AVAIL, "ot": "offline"})
    await hass.async_block_till_done()
    assert _state(hass, "binary_sensor.heating_boiler_flame") == STATE_UNAVAILABLE
    assert _state(hass, "sensor.heating_boiler_flow_temperature") == STATE_UNAVAILABLE

    _publish(hass, AVAIL_TOPIC, AVAIL)
    await hass.async_block_till_done()
    assert _state(hass, "binary_sensor.heating_boiler_flame") == "off"
    assert float(_state(hass, "sensor.heating_boiler_flow_temperature")) == 48


async def test_missing_or_null_fields_stay_unknown(hass: HomeAssistant, mqtt_mock) -> None:
    await _setup(hass, LEARN)
    assert _state(hass, "sensor.heating_boiler_flow_temperature") == STATE_UNKNOWN  # nothing received yet
    message = {k: v for k, v in SAMPLE.items() if k != "CHPressure"}
    _publish(hass, STATE_TOPIC, {**message, "FlameState": None, "CHTemperature": None})
    await hass.async_block_till_done()
    assert _state(hass, "binary_sensor.heating_boiler_flame") == STATE_UNKNOWN
    assert _state(hass, "sensor.heating_boiler_flow_temperature") == STATE_UNKNOWN
    assert _state(hass, "sensor.heating_boiler_water_pressure") == STATE_UNKNOWN
    assert float(_state(hass, "sensor.heating_boiler_modulation")) == 99

    _publish(hass, STATE_TOPIC, "not json")  # ignored, values kept
    await hass.async_block_till_done()
    assert float(_state(hass, "sensor.heating_boiler_modulation")) == 99


async def test_a_field_set_by_hand_wins(hass: HomeAssistant, mqtt_mock) -> None:
    hass.states.async_set("binary_sensor.my_flame", "off")
    entry = await _setup(hass, {**LEARN, "learn_flame": "binary_sensor.my_flame", "learn_water": None})
    _publish(hass, STATE_TOPIC, {**SAMPLE, "FlameState": True})
    await hass.async_block_till_done()
    runner = entry.runtime_data.learning
    assert runner._entity(CONF_LEARN_FLAME) == "binary_sensor.my_flame"
    assert not runner._is_on(CONF_LEARN_FLAME)
    assert runner._entity(CONF_LEARN_WATER) == "sensor.heating_boiler_flow_temperature"


async def test_without_mqtt_nothing_changes(hass: HomeAssistant, caplog: pytest.LogCaptureFixture) -> None:
    entry = await _setup(hass, LEARN)
    assert entry.runtime_data.diyless is not None
    assert not entry.runtime_data.diyless.subscribed
    assert "MQTT is not set up" in caplog.text
    assert _state(hass, "sensor.heating_boiler_flow_temperature") == STATE_UNAVAILABLE
    assert entry.runtime_data.learning is not None


async def test_switch_off_removes_the_sensors(hass: HomeAssistant, mqtt_mock) -> None:
    entry = await _setup(hass, LEARN)
    assert hass.states.get("sensor.heating_boiler_flow_temperature") is not None
    hass.config_entries.async_update_entry(entry, options={**LEARN, "learn_diyless": False})
    await hass.async_block_till_done()
    assert entry.runtime_data.diyless is None
    assert hass.states.get("sensor.heating_boiler_flow_temperature") is None
    assert hass.states.get("binary_sensor.heating_boiler_flame") is None
    assert entry.runtime_data.learning._entity(CONF_LEARN_FLAME) is None


async def test_not_a_diyless_no_telemetry(hass: HomeAssistant, mqtt_mock) -> None:
    entry = await _setup(hass, LEARN, diyless=False)
    assert entry.runtime_data.diyless is None
    assert hass.states.get("sensor.heating_boiler_flow_temperature") is None


async def test_unload_unsubscribes(hass: HomeAssistant, mqtt_mock) -> None:
    entry = await _setup(hass, LEARN)
    telemetry = entry.runtime_data.diyless
    assert telemetry.subscribed
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert not telemetry.subscribed


# ------------------------------------------------------------------ the option


async def _learning_form(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "learning"})
    assert result["step_id"] == "learning"
    return result


async def test_option_shown_only_for_a_diyless(hass: HomeAssistant, mqtt_mock) -> None:
    entry = await _setup(hass, {"learning": True})
    result = await _learning_form(hass, entry)
    fields = {str(k): k for k in result["data_schema"].schema}
    assert "learn_diyless" in fields
    assert fields["learn_diyless"].default() is True
    keys = list(fields)
    assert keys.index("learn_diyless") < keys.index("learn_flame")  # the switch first

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"learn_diyless": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["learn_diyless"] is True
    assert entry.runtime_data.diyless is not None


async def test_option_hidden_for_another_heat_source(hass: HomeAssistant) -> None:
    entry = await _setup(hass, {"learning": True}, diyless=False)
    result = await _learning_form(hass, entry)
    assert "learn_diyless" not in {str(k) for k in result["data_schema"].schema}


async def test_start_failure_keeps_heating(hass: HomeAssistant, mqtt_mock, caplog) -> None:
    from homeassistant.config_entries import ConfigEntryState

    from custom_components.cloudless_multiroom_thermostat import diyless

    with patch.object(diyless.DiylessTelemetry, "async_start", side_effect=RuntimeError("boom")):
        entry = await _setup(hass, LEARN)
    assert entry.state is ConfigEntryState.LOADED
    assert "DIYLess boiler telemetry failed to start" in caplog.text
