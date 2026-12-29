"""Inputs that go unavailable, presence and devices (quality scale Silver)."""

from __future__ import annotations

from unittest.mock import PropertyMock, patch

from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN

from .test_integration import OFFICE, SYSTEM, TRV_ATTRS, _states, setup

__all__ = ["setup"]  # the fixture


async def test_unavailable_input_logged_once_each_way(hass: HomeAssistant, setup, caplog) -> None:
    """Quality scale log-when-unavailable: one line on loss, one on return, none in between."""
    caplog.set_level("INFO", logger="custom_components.cloudless_multiroom_thermostat.control.inputs")
    caplog.clear()
    for _ in range(3):
        hass.states.async_set("sensor.living_temp", "unavailable")
        hass.states.async_set("climate.boiler", "unavailable")
        await hass.async_block_till_done()
    hass.states.async_set("sensor.living_temp", "unknown")  # a missing value, not a lost sensor
    await hass.async_block_till_done()
    lost = [r.getMessage() for r in caplog.records if "is unavailable" in r.getMessage()]
    assert lost == [
        "Living temperature sensor sensor.living_temp is unavailable",
        "Heat source climate.boiler is unavailable",
    ]
    assert all(r.levelname == "INFO" for r in caplog.records if "unavailable" in r.getMessage())

    caplog.clear()
    hass.states.async_set("climate.boiler", "heat", {"temperature": 10})
    hass.states.async_set("climate.boiler", "heat", {"temperature": 11})
    hass.states.async_set("climate.trv_office", "unavailable", TRV_ATTRS)
    await hass.async_block_till_done()
    messages = [
        r.getMessage() for r in caplog.records if " available" in r.getMessage() or "unavailable" in r.getMessage()
    ]
    assert messages == [
        "Heat source climate.boiler is available again",
        "Office TRV climate.trv_office is unavailable",
    ]
    # The climate stays available: the target can still be set, the temperature is unknown
    assert hass.states.get("climate.living").state != "unavailable"


async def test_input_missing_at_start_is_logged_once_started(hass: HomeAssistant, caplog) -> None:
    _states(hass)
    hass.states.async_remove("sensor.office_temp")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Heating",
        data=SYSTEM,
        subentries_data=[ConfigSubentryData(data=OFFICE, subentry_type="room", title="Office", unique_id=None)],
    )
    entry.add_to_hass(hass)
    caplog.set_level("INFO", logger="custom_components.cloudless_multiroom_thermostat.control.inputs")
    with patch(
        "custom_components.cloudless_multiroom_thermostat.controller.HeatingController._call",
        lambda *a, **k: _noop(),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert "Office temperature sensor sensor.office_temp is unavailable" in caplog.text
        await hass.config_entries.async_unload(entry.entry_id)


async def _noop() -> None:
    return None


def test_room_device_before_the_system_device() -> None:
    from types import SimpleNamespace

    from custom_components.cloudless_multiroom_thermostat.entity import room_device_info

    info = room_device_info(SimpleNamespace(system_device_id=None), SimpleNamespace(room_id="r1", name="Living"))
    assert info["identifiers"] == {(DOMAIN, "r1")}
    assert "via_device_id" not in info


async def test_presence_from_any_kind_of_entity(hass: HomeAssistant, setup) -> None:
    entry, _calls = setup
    ctl = entry.runtime_data
    cases = [
        ("input_boolean.somebody_home", "unavailable", True),  # unknown presence keeps the house warm
        ("input_boolean.somebody_home", "off", False),
        ("zone.home", "0", False),
        ("zone.home", "2", True),
        ("person.dana", "work", False),  # in another zone: away
    ]
    for entity_id, state, home in cases:
        hass.states.async_set(entity_id, state)
        settings = {**ctl.settings, "presence_entity": entity_id}
        with patch.object(type(ctl), "settings", new_callable=PropertyMock, return_value=settings):
            assert ctl.inputs.read_presence() is home, (entity_id, state)
    with patch.object(
        type(ctl), "settings", new_callable=PropertyMock, return_value={**ctl.settings, "presence_entity": None}
    ):
        assert ctl.inputs.read_presence() is True
