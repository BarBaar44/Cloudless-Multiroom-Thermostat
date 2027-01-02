"""Easier setup (#308): collapsed sections and suggestions from what Home Assistant knows."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, section
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat import discovery
from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.discovery import heat_sources, learning_suggestions

from .test_integration import _room_step, setup  # noqa: F401 - fixture


def _suggested(schema: Any) -> dict[str, Any]:
    """Suggested values of a form, sections included."""
    found: dict[str, Any] = {}
    for key, val in schema.schema.items():
        if isinstance(val, section):
            if inner := _suggested(val.schema):
                found[str(key)] = inner
        elif (key.description or {}).get("suggested_value") is not None:
            found[str(key)] = key.description["suggested_value"]
    return found


def _device(hass: HomeAssistant, name: str, entities: list[tuple[str, str, dict[str, Any]]], area: str | None = None):
    """A device with entities, as another integration would register them."""
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("test", name)}, name=name
    )
    if area:
        dr.async_get(hass).async_update_device(device.id, area_id=area)
    registry = er.async_get(hass)
    for domain, object_id, extra in entities:
        registry.async_get_or_create(
            domain,
            "test",
            f"{name}_{object_id}",
            suggested_object_id=object_id,
            config_entry=source,
            device_id=device.id,
            **extra,
        )
    return device


async def test_room_form_shows_four_fields(hass: HomeAssistant, setup) -> None:  # noqa: F811
    entry, _ = setup
    result = await hass.config_entries.subentries.async_init((entry.entry_id, "room"), context={"source": "user"})
    schema = result["data_schema"].schema
    assert [str(k) for k in schema] == [
        "name",
        "eco_temperature",
        "warm_temperature",
        "drives_heat_source",
        "advanced",
    ]
    advanced = next(v for k, v in schema.items() if str(k) == "advanced")
    assert advanced.options["collapsed"] is True
    # Settings stay flat in the room data
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], _room_step("Attic", overshoot_buffer=0.4)
    )
    assert result["step_id"] == "sensors"


async def test_heat_source_flow_section(hass: HomeAssistant) -> None:
    hass.states.async_set("climate.boiler", "heat")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "House", "heat_source_type": "climate"}
    )
    schema = result["data_schema"].schema
    assert [str(k) for k in schema] == [
        "heat_source_entity",
        "ch_switch",
        "heat_source_room_temperature",
        "heat_source_control",
        "flow",
    ]
    flow = next(v for k, v in schema.items() if str(k) == "flow")
    assert flow.options["collapsed"] is True
    assert "flow_kp" in {str(k) for k in flow.schema.schema}


async def test_settings_open_flow_section_when_on(hass: HomeAssistant, setup) -> None:  # noqa: F811
    entry, _ = setup
    flows = hass.config_entries.options
    result = await flows.async_init(entry.entry_id)
    result = await flows.async_configure(result["flow_id"], {"next_step_id": "settings"})
    result = await flows.async_configure(
        result["flow_id"],
        {
            "heat_source_entity": "climate.boiler",
            "flow": {"flow_from_integration": True, "flow_setpoint_entity": "number.flow_setpoint", "flow_kp": 60},
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["flow_from_integration"] is True
    assert entry.options["flow_kp"] == 60
    assert entry.options["flow_mode_switch"] is None  # cleared inside a section really clears
    result = await flows.async_init(entry.entry_id)
    result = await flows.async_configure(result["flow_id"], {"next_step_id": "settings"})
    flow = next(v for k, v in result["data_schema"].schema.items() if str(k) == "flow")
    assert flow.options["collapsed"] is False
    assert _suggested(result["data_schema"])["flow"]["flow_setpoint_entity"] == "number.flow_setpoint"


async def test_learning_page_filled_from_the_heat_source_device(hass: HomeAssistant) -> None:
    from .test_integration import LIVING, SYSTEM, _states

    _device(
        hass,
        "otbox",
        [
            ("climate", "boiler", {}),
            ("binary_sensor", "otbox_flame_on", {}),
            ("binary_sensor", "otbox_domestic_hot_water_active", {}),
            ("binary_sensor", "otbox_domestic_hot_water_enabled", {}),
            ("binary_sensor", "otbox_central_heating_active", {}),
            ("binary_sensor", "otbox_central_heating_enabled", {}),
            ("sensor", "otbox_return_water_temperature", {"original_device_class": "temperature"}),
            ("sensor", "otbox_maximum_allowable_ch_water_setpoint", {}),
            ("sensor", "otbox_upper_bound_for_adjustement_of_max_ch_setpoint", {}),
            ("number", "otbox_central_heating_kp", {}),
            # Two fit the outdoor field: no guess
            ("sensor", "otbox_outside_temperature", {"original_device_class": "temperature"}),
            ("sensor", "otbox_outdoor_temperature_from_ha", {"original_device_class": "temperature"}),
        ],
    )
    _states(hass)  # after the registry: a state in use would push the entity id to climate.boiler_2
    hass.states.async_set("weather.home", "sunny")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data={**SYSTEM, "heat_source_entity": "climate.boiler"},
        options={"learning": True, "learn_return": None},  # return cleared by the user before
        subentries_data=[
            config_entries.ConfigSubentryData(data=LIVING, subentry_type="room", title="Living", unique_id=None)
        ],
    )
    entry.add_to_hass(hass)
    with patch("custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call"):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        result = await hass.config_entries.options.async_init(entry.entry_id)
        result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "learning"})
        suggested = _suggested(result["data_schema"])
        await hass.config_entries.async_unload(entry.entry_id)
    assert suggested["learn_flame"] == "binary_sensor.otbox_flame_on"
    assert suggested["learn_dhw"] == "binary_sensor.otbox_domestic_hot_water_active"
    assert suggested["learn_ch_active"] == "binary_sensor.otbox_central_heating_active"
    assert suggested["learn_max_ch"] == "sensor.otbox_maximum_allowable_ch_water_setpoint"
    assert suggested["learn_kp"] == "number.otbox_central_heating_kp"
    assert suggested["learn_weather"] == "weather.home"
    assert "learn_return" not in suggested
    assert "learn_outdoor" not in suggested


async def test_new_room_suggested_from_area(hass: HomeAssistant, setup) -> None:  # noqa: F811
    entry, _ = setup
    attic = ar.async_get(hass).async_create("Attic")
    trv = _device(
        hass,
        "trvzb",
        [
            ("climate", "attic_trv", {"capabilities": {"hvac_modes": ["off", "heat"]}}),
            ("sensor", "attic_trv_temperature", {"original_device_class": "temperature"}),
            ("number", "attic_trv_external_temperature_input", {}),
            ("select", "attic_trv_temperature_sensor_select", {}),
            ("select", "attic_trv_child_lock", {}),
        ],
        area=attic.id,
    )
    assert trv
    hass.states.async_set(
        "select.attic_trv_temperature_sensor_select", "internal", {"options": ["internal", "external"]}
    )
    hass.states.async_set("select.attic_trv_child_lock", "off", {"options": ["on", "off"]})
    _device(hass, "aqara", [("sensor", "attic_temperature", {"original_device_class": "temperature"})], area=attic.id)

    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, "room"), context={"source": config_entries.SOURCE_USER})
    assert result["step_id"] == "area"
    result = await flows.async_configure(result["flow_id"], {})  # empty room: no area
    assert result["step_id"] == "user"
    assert _suggested(result["data_schema"]) == {}
    result = await flows.async_configure(result["flow_id"], _room_step("attic"))
    assert _suggested(result["data_schema"]) == {
        "temperature_sensor": "sensor.attic_temperature",
        "trvs": ["climate.attic_trv"],
        "external_temperature_inputs": ["number.attic_trv_external_temperature_input"],
        "external_sensor_selects": ["select.attic_trv_temperature_sensor_select"],
    }


async def test_room_without_area_gets_no_suggestions(hass: HomeAssistant, setup) -> None:  # noqa: F811
    entry, _ = setup
    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, "room"), context={"source": config_entries.SOURCE_USER})
    result = await flows.async_configure(result["flow_id"], _room_step("Shed"))
    assert _suggested(result["data_schema"]) == {}


async def test_add_room_from_picked_area(hass: HomeAssistant, setup) -> None:  # noqa: F811
    """#362: the picked area fills the name and the suggestions, even when the room is renamed."""
    entry, _ = setup
    areas = ar.async_get(hass)
    attic = areas.async_create("Attic")
    areas.async_create("Cellar")
    _device(hass, "aqara", [("sensor", "attic_temperature", {"original_device_class": "temperature"})], area=attic.id)

    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, "room"), context={"source": config_entries.SOURCE_USER})
    assert result["step_id"] == "area"
    result = await flows.async_configure(result["flow_id"], {"area_choice": attic.id})
    assert result["step_id"] == "user"
    assert _suggested(result["data_schema"])["name"] == "Attic"
    result = await flows.async_configure(result["flow_id"], _room_step("Zolder"))
    assert result["step_id"] == "sensors"
    assert _suggested(result["data_schema"]) == {"temperature_sensor": "sensor.attic_temperature"}


async def test_unusual_identifiers_do_not_break_setup(hass: HomeAssistant) -> None:
    """#574: another integration's identifiers can have three parts, or one."""
    source = MockConfigEntry(domain="test")
    source.add_to_hass(hass)
    devices = dr.async_get(hass)
    for name, identifiers, climate in (
        ("valve", {("test", "bus", 3), ("test",)}, "valve"),
        ("ems", {("test", "gw", "ems-esp")}, "ems_boiler"),
        ("diy", {("test", "x", "diyless_thermostat_aabbccddeeff")}, "diy_boiler"),
    ):
        device = devices.async_get_or_create(config_entry_id=source.entry_id, identifiers={("test", name)})
        devices.async_update_device(device.id, new_identifiers=identifiers)
        er.async_get(hass).async_get_or_create(
            "climate", "test", name, suggested_object_id=climate, config_entry=source, device_id=device.id
        )

    assert {(f.entity_id, f.kind) for f in heat_sources(hass)} == {
        ("climate.ems_boiler", "EMS-ESP"),
        ("climate.diy_boiler", "DIYLess"),
    }


async def test_learning_suggestions_skip_disabled_entities(hass: HomeAssistant) -> None:
    """#574: a disabled entity is neither suggested nor in the way of the right one."""
    off = {"disabled_by": er.RegistryEntryDisabler.USER}
    _device(
        hass,
        "otbox",
        [
            ("climate", "boiler", {}),
            ("binary_sensor", "otbox_flame_on", {}),
            ("binary_sensor", "otbox_flame_old", off),
            ("number", "otbox_kp", off),
        ],
    )

    assert learning_suggestions(hass, "climate.boiler") == {"learn_flame": "binary_sensor.otbox_flame_on"}


async def test_failed_search_still_opens_the_form(hass: HomeAssistant, caplog) -> None:
    """#574: a search that fails gives no suggestions instead of an unknown error."""
    with patch(f"{discovery.__name__}.diyless_mac", side_effect=ValueError("boom")):
        er.async_get(hass).async_get_or_create("climate", "test", "x", suggested_object_id="boiler")
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.FORM
        assert heat_sources(hass) == []
    assert "Could not search for suggestions" in caplog.text
