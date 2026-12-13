"""Detect the heat source at setup (#310): offered as a choice, always confirmed, never picked silently."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.discovery import heat_sources

from .test_discovery import _suggested


def _device(
    hass: HomeAssistant,
    platform: str,
    name: str,
    entities: list[tuple[str, str, str]],
    identifier: str | None = None,
    manufacturer: str | None = None,
):
    """A device of another integration: (domain, object id, original name) per entity."""
    source = MockConfigEntry(domain=platform)
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id,
        identifiers={(platform, identifier or name)},
        name=name,
        manufacturer=manufacturer,
    )
    registry = er.async_get(hass)
    for domain, object_id, original_name in entities:
        registry.async_get_or_create(
            domain,
            platform,
            f"{name}_{object_id}",
            suggested_object_id=object_id,
            config_entry=source,
            device_id=device.id,
            original_name=original_name,
        )
    return device


def _thermostat_yaml(hass: HomeAssistant) -> None:
    _device(
        hass,
        "esphome",
        "opentherm",
        [
            ("climate", "central_heating", "Central heating"),
            ("number", "ch_flow_setpoint", "Central heating flow setpoint"),
            ("number", "ch_max_flow", "Central heating max flow temperature"),
            ("switch", "ch_flow_mode", "Central heating flow setpoint mode"),
            ("switch", "ch_enabled", "Central Heating enabled"),
            ("switch", "dhw_enabled", "Domestic Hot Water enabled"),
        ],
    )


def _all_kinds(hass: HomeAssistant) -> None:
    _device(hass, "opentherm_gw", "gateway", [("climate", "otgw_thermostat", "Thermostat")])
    _device(hass, "mqtt", "diyless", [("climate", "living", "Living")], identifier="diyless_thermostat_a1b2c3d4e5f6")
    _device(
        hass,
        "mqtt",
        "thermostat",
        [
            ("climate", "thermostat_hc1", "hc1"),
            ("number", "thermostat_hc1_remotetemp", "hc1 remotetemp"),
            ("select", "thermostat_hc1_control", "hc1 control"),
        ],
        identifier="ems-esp-thermostat",
    )
    _thermostat_yaml(hass)
    # Not offered: an ESPHome climate without the flow setpoint could be anything (a TRV)
    _device(hass, "esphome", "trv", [("climate", "esphome_trv", "Radiator")])
    _device(hass, "zha", "trv2", [("climate", "zigbee_trv", "Radiator")])


async def test_finds_each_supported_kind(hass: HomeAssistant) -> None:
    _all_kinds(hass)
    found = {f.entity_id: f for f in heat_sources(hass)}
    assert sorted(found) == [
        "climate.central_heating",
        "climate.living",
        "climate.otgw_thermostat",
        "climate.thermostat_hc1",
    ]
    assert found["climate.otgw_thermostat"].source_type == "otgw"
    assert found["climate.living"].kind == "DIYLess"
    assert found["climate.thermostat_hc1"].fields == {
        "heat_source_room_temperature": "number.thermostat_hc1_remotetemp",
        "heat_source_control": "select.thermostat_hc1_control",
    }
    assert found["climate.central_heating"].fields == {
        "flow_setpoint_entity": "number.ch_flow_setpoint",
        "flow_mode_switch": "switch.ch_flow_mode",
        "ch_switch": "switch.ch_enabled",
    }
    # One already in use by another heating system is left out
    assert "climate.living" not in {f.entity_id for f in heat_sources(hass, ["climate.living"])}


async def test_ems_esp_by_manufacturer_and_label(hass: HomeAssistant) -> None:
    _device(hass, "mqtt", "boiler", [("climate", "hc2", "hc2")], manufacturer="EMS-ESP")
    [found] = heat_sources(hass)
    assert found.kind == "EMS-ESP"
    assert found.fields == {}
    assert found.label(hass) == "EMS-ESP: climate.hc2"
    hass.states.async_set("climate.hc2", "heat", {"friendly_name": "Heating circuit 2"})
    assert found.label(hass) == "EMS-ESP: Heating circuit 2 (climate.hc2)"


async def test_nothing_found_keeps_the_form(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert {str(k) for k in result["data_schema"].schema} == {"name", "heat_source_type"}


async def test_found_source_is_offered_without_a_default_and_preselects(hass: HomeAssistant) -> None:
    _thermostat_yaml(hass)
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    schema = result["data_schema"].schema
    assert {str(k) for k in schema} == {"name", "heat_source_found"}
    key = next(k for k in schema if str(k) == "heat_source_found")
    assert not callable(key.default)  # no default: never picked for the user
    assert not (key.description or {}).get("suggested_value")
    options = [o["value"] for o in schema[key].config["options"]]
    assert options == ["climate.central_heating", "other"]

    result = await flow.async_configure(
        result["flow_id"], {"name": "House", "heat_source_found": "climate.central_heating"}
    )
    assert result["step_id"] == "heat_source"  # still shown: the user checks and saves
    assert _suggested(result["data_schema"]) == {
        "heat_source_entity": "climate.central_heating",
        "ch_switch": "switch.ch_enabled",
        "flow": {"flow_setpoint_entity": "number.ch_flow_setpoint", "flow_mode_switch": "switch.ch_flow_mode"},
    }
    result = await flow.async_configure(
        result["flow_id"], {"heat_source_entity": "climate.central_heating", "flow": {"flow_from_integration": False}}
    )
    assert result["step_id"] == "room"


async def test_something_else_asks_the_type(hass: HomeAssistant) -> None:
    _device(hass, "opentherm_gw", "gateway", [("climate", "otgw_thermostat", "Thermostat")])
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await flow.async_configure(result["flow_id"], {"name": "House", "heat_source_found": "other"})
    assert result["step_id"] == "heat_source_type"
    result = await flow.async_configure(result["flow_id"], {"heat_source_type": "switch"})
    assert result["step_id"] == "heat_source"
    assert _suggested(result["data_schema"]) == {}
    result = await flow.async_configure(result["flow_id"], {"heat_source_entity": "switch.boiler", "hysteresis": 0.3})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "room"


async def test_source_of_another_system_is_not_offered(hass: HomeAssistant) -> None:
    _device(hass, "opentherm_gw", "gateway", [("climate", "otgw_thermostat", "Thermostat")])
    MockConfigEntry(
        domain=DOMAIN, data={"heat_source_type": "otgw", "heat_source_entity": "climate.otgw_thermostat"}
    ).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert {str(k) for k in result["data_schema"].schema} == {"name", "heat_source_type"}
