"""A failed room sensor (#529): survival mode on the TRV's temperature, shut down without any."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.cloudless_multiroom_thermostat.const import SENSOR_LOST_AFTER_S
from custom_components.cloudless_multiroom_thermostat.logic import local_option

from .test_integration import TRV_ATTRS, _heat, _tick, setup

__all__ = ["setup"]  # the fixture


def _trv(
    hass: HomeAssistant, temp: float | None, state: str = "heat", modes: tuple[str, ...] = ("heat", "off")
) -> None:
    attrs: dict[str, Any] = {**TRV_ATTRS, "hvac_modes": list(modes)}
    if temp is not None:
        attrs["current_temperature"] = temp
    hass.states.async_set("climate.trv_living", state, attrs)


async def _fail_sensor(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.living_temp", "unavailable")
    await _tick(hass)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=SENSOR_LOST_AFTER_S + 1))
    await hass.async_block_till_done()
    await _tick(hass, SENSOR_LOST_AFTER_S + 5)


def _attrs(hass: HomeAssistant) -> dict[str, Any]:
    return dict(hass.states.get("climate.living").attributes)


async def test_a_short_drop_changes_nothing(hass: HomeAssistant, setup) -> None:
    await _heat(hass, "climate.living")
    _trv(hass, 15.0)
    hass.states.async_set("sensor.living_temp", "unavailable")
    await _tick(hass)
    assert _attrs(hass)["sensor_lost"] is None
    assert _attrs(hass)["current_temperature"] is None
    hass.states.async_set("sensor.living_temp", "19.0")
    await _tick(hass, SENSOR_LOST_AFTER_S + 5)
    assert _attrs(hass)["sensor_lost"] is None


async def test_survival_holds_eco_on_the_trv_and_ends_with_a_reading(hass: HomeAssistant, setup) -> None:
    await _heat(hass, "climate.living")
    _trv(hass, 13.0)
    await _fail_sensor(hass)
    a = _attrs(hass)
    assert a["sensor_lost"] == "trv"
    assert a["current_temperature"] == 13.0
    assert a["decision"]["reason"] == "sensor_lost"
    assert a["effective_target"] == a["decision"]["params"]["eco_temperature"]
    assert a["role"] == "winner"

    hass.states.async_set("sensor.living_temp", "19.0")
    await _tick(hass)
    a = _attrs(hass)
    assert a["sensor_lost"] is None
    assert a["current_temperature"] == 19.0


async def test_no_temperature_at_all_shuts_the_room_down(hass: HomeAssistant, setup) -> None:
    await _heat(hass, "climate.living")
    _trv(hass, None)
    setup[1].clear()
    await _fail_sensor(hass)
    a = _attrs(hass)
    assert a["sensor_lost"] == "off"
    assert a["role"] == "off"
    assert a["decision"]["reason"] == "no_temperature"
    assert setup[1].last("climate.trv_living") == (
        "set_hvac_mode",
        {"entity_id": "climate.trv_living", "hvac_mode": "off"},
    )

    # A temperature returns: back to heat by itself
    _trv(hass, 15.0, state="off")
    setup[1].clear()
    await _tick(hass, 120)
    assert _attrs(hass)["sensor_lost"] == "trv"
    modes = [d.get("hvac_mode") for _d, s, d in setup[1].items if s == "set_hvac_mode"]
    assert "heat" in modes


@pytest.mark.parametrize(
    ("options", "found"),
    [
        (["local_temperature", "remote_temperature", "remote_source_offline"], "local_temperature"),
        (["internal", "external"], "internal"),
        (["a", "b"], None),
        (None, None),
    ],
)
def test_local_option(options: list[str] | None, found: str | None) -> None:
    assert local_option(options) == found
