"""One check for every form that takes a heat source or radiator valves (#573)."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat.config_flow import heat_source_errors, trv_errors
from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.discovery import _can_be_trv

from .test_discovery import _room_step
from .test_integration import SYSTEM, setup  # noqa: F401


def _own_climate(hass: HomeAssistant) -> str:
    return er.async_get(hass).async_get_or_create("climate", DOMAIN, "a_room").entity_id


def _system(hass: HomeAssistant, source: str, trvs: list[str] | None = None) -> MockConfigEntry:
    room = config_entries.ConfigSubentryData(
        data={"name": "Study", "trvs": trvs or []}, subentry_type="room", title="Study", unique_id=None
    )
    entry = MockConfigEntry(
        domain=DOMAIN, data={**SYSTEM, "heat_source_entity": source}, subentries_data=[room], title=source
    )
    entry.add_to_hass(hass)
    return entry


async def test_heat_source_errors(hass: HomeAssistant) -> None:
    first = _system(hass, "climate.boiler", ["climate.study_trv"])
    field = "heat_source_entity"
    assert heat_source_errors(hass, "climate.boiler") == {field: "already_configured"}
    assert heat_source_errors(hass, "climate.boiler", own=first.entry_id) == {}
    assert heat_source_errors(hass, _own_climate(hass)) == {field: "heat_source_is_cloudless"}
    assert heat_source_errors(hass, "climate.study_trv") == {field: "heat_source_is_trv"}


async def test_trv_errors(hass: HomeAssistant) -> None:
    _system(hass, "climate.boiler")
    assert trv_errors(hass, {"trvs": ["climate.boiler"]}) == {"trvs": "trv_is_heat_source"}
    assert trv_errors(hass, {"trvs": ["climate.new"]}, "climate.new") == {"trvs": "trv_is_heat_source"}
    assert trv_errors(hass, {"trvs": [_own_climate(hass)]}) == {"trvs": "trv_is_cloudless"}
    assert trv_errors(hass, {"trvs": ["climate.study_trv"]}) == {}


@pytest.mark.parametrize(
    ("modes", "expected"),
    [(["off", "heat"], True), (["heat", "auto"], True), (["heat", "cool"], False), (["heat_cool", "heat"], False)],
)
async def test_can_be_trv(hass: HomeAssistant, modes: list[str], expected: bool) -> None:
    registry = er.async_get(hass)
    entry = registry.async_get_or_create("climate", "x", "one", capabilities={"hvac_modes": modes})
    assert _can_be_trv(hass, entry) is expected  # asleep: the registry knows
    hass.states.async_set(entry.entity_id, "off", {"hvac_modes": modes})
    assert _can_be_trv(hass, entry) is expected


async def test_settings_refuse_a_heat_source_in_use(hass: HomeAssistant, setup) -> None:  # noqa: F811
    entry, _ = setup
    _system(hass, "climate.other")
    flows = hass.config_entries.options
    result = await flows.async_init(entry.entry_id)
    result = await flows.async_configure(result["flow_id"], {"next_step_id": "settings"})
    form: dict[str, Any] = {"heat_source_entity": "climate.other", "flow": {}}
    result = await flows.async_configure(result["flow_id"], form)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"heat_source_entity": "already_configured"}
    assert entry.options.get("heat_source_entity") != "climate.other"


async def test_room_form_refuses_the_boiler_thermostat(hass: HomeAssistant, setup) -> None:  # noqa: F811
    entry, _ = setup
    _system(hass, "climate.other")
    flows = hass.config_entries.subentries
    result = await flows.async_init((entry.entry_id, "room"), context={"source": config_entries.SOURCE_USER})
    result = await flows.async_configure(result["flow_id"], _room_step("Shed"))
    assert result["step_id"] == "sensors"
    result = await flows.async_configure(
        result["flow_id"], {"temperature_sensor": "sensor.shed", "trvs": ["climate.other"], "pump": {}}
    )
    assert result["errors"] == {"trvs": "trv_is_heat_source"}
