"""What is sent to the boiler stays within the entity's own limits (#550).

Real Home Assistant entities: they refuse a value outside their range, the fakes accept everything.
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.cloudless_multiroom_thermostat.util import within

from .test_flow import _heat, _house


def test_within() -> None:
    assert within(7.0, 10, 30) == 10.0
    assert within(35.0, 10, 30) == 30.0
    assert within(20.0, 10, 30) == 20.0
    assert within(7.0, None, None) == 7.0


async def _boiler(hass: HomeAssistant) -> None:
    """A real climate entity that accepts 10 to 30."""
    hass.states.async_set("switch.burner", "off")
    hass.states.async_set("sensor.boiler_temp", "20", {"device_class": "temperature"})
    config = {
        "platform": "generic_thermostat",
        "name": "Real boiler",
        "heater": "switch.burner",
        "target_sensor": "sensor.boiler_temp",
        "min_temp": 10,
        "max_temp": 30,
        "initial_hvac_mode": "heat",
        "target_temp": 18,
    }
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "climate", {"climate": config})
    await hass.async_block_till_done()


async def test_off_temperature_below_the_heat_source_minimum(hass: HomeAssistant) -> None:
    await _boiler(hass)
    entry = await _house(hass, {}, {"heat_source_entity": "climate.real_boiler", "off_temperature": 7.0})
    ctl = entry.runtime_data
    for room in ctl.rooms.values():
        ctl.set_room_state(room.room_id, hvac_on=False)
    await ctl._async_apply()
    await hass.async_block_till_done()
    assert hass.states.get("climate.real_boiler").attributes["temperature"] == 10


async def test_flow_request_and_a_climate_flow_setpoint(hass: HomeAssistant) -> None:
    await _boiler(hass)  # here the flow setpoint: 10 to 30, as with DIYLess's manual mode climate
    entry = await _house(hass, {"flow_setpoint_entity": "climate.real_boiler"})
    ctl = entry.runtime_data
    await _heat(hass, "climate.living", 19.0)  # asks for the 55 limit: the entity's maximum
    state = hass.states.get("climate.real_boiler")
    assert (state.state, state.attributes["temperature"]) == ("heat", 30)
    await ctl.flow._async_write(7.0)  # below the minimum: no heat, not 10
    await hass.async_block_till_done()
    assert hass.states.get("climate.real_boiler").state == "off"


async def test_flow_request_and_a_number_flow_setpoint(hass: HomeAssistant) -> None:
    config = {"flow": {"min": 10, "max": 40, "initial": 35}}
    assert await async_setup_component(hass, "input_number", {"input_number": config})
    entry = await _house(hass, {"flow_setpoint_entity": "input_number.flow"})
    ctl = entry.runtime_data
    for value, sent in ((55.0, 40.0), (0.0, 10.0)):  # it has no "off": the least it takes
        await ctl.flow._async_write(value)
        await hass.async_block_till_done()
        assert float(hass.states.get("input_number.flow").state) == sent
