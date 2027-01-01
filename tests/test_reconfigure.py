"""Reconfigure the heat source (#363): another entity or another type, rooms and other settings stay."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN

from .test_detect import _device

CLIMATE = {
    "name": "Heating",
    "heat_source_type": "climate",
    "heat_source_entity": "climate.boiler",
    "ch_switch": "switch.ch",
    "heat_source_room_temperature": "number.remotetemp",
    "flow_from_integration": True,
    "flow_setpoint_entity": "number.flow",
    "flow_max_temperature": 60,
    "flow_kp": 20.0,
    "off_temperature": 6,
}


@pytest.fixture
def no_reload():
    with patch("homeassistant.config_entries.ConfigEntries.async_schedule_reload") as reload:
        yield reload


def _entry(hass: HomeAssistant, data: dict, options: dict | None = None) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data=data, options=options or {}, version=1, minor_version=2)
    entry.add_to_hass(hass)
    return entry


def _suggested(result) -> dict:
    out = {}
    for key, val in result["data_schema"].schema.items():
        if hasattr(val, "schema"):  # a section
            out |= {str(k): (k.description or {}).get("suggested_value") for k in val.schema.schema}
        else:
            out[str(key)] = (key.description or {}).get("suggested_value")
    return {k: v for k, v in out.items() if v is not None}


async def _pick_type(hass: HomeAssistant, entry: MockConfigEntry, source_type: str):
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    return await hass.config_entries.flow.async_configure(result["flow_id"], {"heat_source_type": source_type})


async def test_climate_to_switch_drops_what_a_relay_has_not(hass: HomeAssistant, no_reload) -> None:
    entry = _entry(hass, CLIMATE, {"flow_kp": 30.0, "ch_switch": None, "valve_guard": False})
    result = await _pick_type(hass, entry, "switch")
    assert result["step_id"] == "heat_source"
    assert _suggested(result) == {}  # nothing of a thermostat fits a relay
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"heat_source_entity": "switch.boiler", "hysteresis": 0.4}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data == {
        "name": "Heating",
        "off_temperature": 6,
        "heat_source_type": "switch",
        "heat_source_entity": "switch.boiler",
        "hysteresis": 0.4,
    }
    assert entry.options == {"valve_guard": False}  # options of the heat source went too
    no_reload.assert_called_once_with(entry.entry_id)


async def test_same_type_keeps_the_settings_as_suggestions(hass: HomeAssistant, no_reload) -> None:
    entry = _entry(hass, CLIMATE, {"flow_kp": 30.0})
    result = await _pick_type(hass, entry, "climate")
    suggested = _suggested(result)
    assert suggested["heat_source_entity"] == "climate.boiler"
    assert suggested["flow_kp"] == 30.0  # the option wins over the setup value
    assert suggested["flow_from_integration"] is True
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"heat_source_entity": "climate.other", "flow": {"flow_from_integration": True, "flow_kp": 30.0}},
    )
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["heat_source_entity"] == "climate.other"
    assert entry.data["flow_kp"] == 30.0
    assert entry.data["ch_switch"] is None  # left empty: cleared
    assert entry.data["heat_source_room_temperature"] is None
    assert entry.options == {}


async def test_new_type_offers_what_was_found(hass: HomeAssistant, no_reload) -> None:
    _device(hass, "opentherm_gw", "gateway", [("climate", "otgw_thermostat", "Thermostat")])
    entry = _entry(hass, {"heat_source_type": "switch", "heat_source_entity": "switch.boiler", "hysteresis": 0.3})
    result = await _pick_type(hass, entry, "otgw")
    assert _suggested(result) == {"heat_source_entity": "climate.otgw_thermostat"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"heat_source_entity": "climate.otgw_thermostat", "flow": {}}
    )
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["heat_source_type"] == "otgw"
    assert entry.data["heat_source_entity"] == "climate.otgw_thermostat"
    assert entry.data["flow_from_integration"] is False  # the form's defaults
    assert "hysteresis" not in entry.data


async def test_climate_to_otgw_keeps_the_flow_tuning(hass: HomeAssistant, no_reload) -> None:
    entry = _entry(hass, CLIMATE)
    result = await _pick_type(hass, entry, "otgw")
    suggested = _suggested(result)
    assert "heat_source_entity" not in suggested  # an OTGW form offers only OTGW climates
    assert "flow_setpoint_entity" not in suggested  # an OTGW needs none
    assert suggested["flow_kp"] == 20.0
    assert suggested["ch_switch"] == "switch.ch"


async def test_heat_source_of_another_system_is_refused(hass: HomeAssistant, no_reload) -> None:
    _entry(hass, {"heat_source_type": "switch", "heat_source_entity": "switch.other"})
    entry = _entry(hass, {"heat_source_type": "switch", "heat_source_entity": "switch.boiler"})
    result = await _pick_type(hass, entry, "switch")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"heat_source_entity": "switch.other", "hysteresis": 0.3}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"heat_source_entity": "already_configured"}
    assert _suggested(result)["heat_source_entity"] == "switch.other"  # what was typed stays
    # Its own heat source is fine
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"heat_source_entity": "switch.boiler", "hysteresis": 0.5}
    )
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["hysteresis"] == 0.5
    no_reload.assert_called_once()


@pytest.mark.parametrize("new_entity", ["switch.other", "switch.boiler"])
async def test_running_system_reloads_without_a_deprecation(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture, new_entity: str
) -> None:
    """The update listener reloads a running system; asking for a reload too is deprecated (#504)."""
    entry = _entry(hass, {"heat_source_type": "switch", "heat_source_entity": "switch.boiler", "hysteresis": 0.3})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await _pick_type(hass, entry, "switch")
    with patch("homeassistant.config_entries.ConfigEntries.async_reload") as reload:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"heat_source_entity": new_entity, "hysteresis": 0.3}
        )
        await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert entry.data["heat_source_entity"] == new_entity
    assert reload.call_count == (new_entity != "switch.boiler")  # nothing changed: nothing to reload
    assert "has an update listener" not in caplog.text
