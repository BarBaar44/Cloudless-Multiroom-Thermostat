"""Fahrenheit (#580): a °F Home Assistant is refused, a °F sensor on a °C one is converted."""

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import State
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.cloudless_multiroom_thermostat.const import DOMAIN
from custom_components.cloudless_multiroom_thermostat.util import to_celsius


def test_to_celsius() -> None:
    fahrenheit = State("sensor.room", "68", {"unit_of_measurement": "°F"})
    assert to_celsius(68.0, fahrenheit) == 20.0
    assert to_celsius(None, fahrenheit) is None
    assert to_celsius(20.0, State("sensor.room", "20", {"unit_of_measurement": "°C"})) == 20.0
    assert to_celsius(3.0, None) == 3.0


async def test_config_flow_refuses_fahrenheit(hass) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "fahrenheit"
