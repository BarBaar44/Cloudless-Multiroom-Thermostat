"""Boiler telemetry from a DIYLess thermostat on its stock firmware.

The stock firmware publishes its state as one JSON message on
``diyless_thermostat_<MAC>/stat/things/thermostat/properties`` and whether it
is online on ``diyless_thermostat_<MAC>/avail``. With the learning option on,
the integration subscribes to both through Home Assistant's MQTT integration
and keeps its own sensors, so nobody has to write 80 lines of MQTT YAML.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import (
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_DHW,
    CONF_LEARN_FLAME,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_WATER,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

# diyless_thermostat_<MAC> in topics and device identifiers, diyless_<MAC> as "idx"
_MAC = re.compile(r"diyless(?:_thermostat)?_([0-9a-f]{12})(?![0-9a-f])", re.IGNORECASE)

# key -> JSON field, for the binary sensors and the sensors
BINARY_FIELDS: dict[str, str] = {
    "flame": "FlameState",
    "dhw": "DHWState",
    "ch_active": "CHState",
    "fault": "FaultState",
}
SENSOR_FIELDS: dict[str, str] = {
    "flow": "CHTemperature",
    "flow_request": "CHSetpoint",
    "modulation": "FlameLevel",
    "pressure": "CHPressure",
}

# learning field -> (platform, key) of the sensor that feeds it when the field is empty
FEEDS: dict[str, tuple[str, str]] = {
    CONF_LEARN_FLAME: ("binary_sensor", "flame"),
    CONF_LEARN_DHW: ("binary_sensor", "dhw"),
    CONF_LEARN_CH_ACTIVE: ("binary_sensor", "ch_active"),
    CONF_LEARN_WATER: ("sensor", "flow"),
    CONF_LEARN_FLOW_REQUEST: ("sensor", "flow_request"),
}


def find_mac(text: str | None) -> str | None:
    """The MAC in a DIYLess name, upper case as in its topics."""
    match = _MAC.search(text or "")
    return match.group(1).upper() if match else None


def diyless_mac(hass: HomeAssistant, entity_id: str | None) -> str | None:
    """The MAC of the DIYLess thermostat behind a climate entity, or None.

    Looked for in the device identifiers first (MQTT discovery), then in the
    entity's unique id and entity id.
    """
    if not entity_id or not entity_id.startswith("climate."):
        return None
    entry = er.async_get(hass).async_get(entity_id)
    if entry is not None:
        device = dr.async_get(hass).async_get(entry.device_id) if entry.device_id else None
        # Another integration's identifier can have any number of parts (#574)
        for identifier in device.identifiers if device else ():
            if mac := find_mac(" ".join(map(str, identifier[1:]))):
                return mac
        if mac := find_mac(entry.unique_id):
            return mac
    return find_mac(entity_id)


def unique_id(entry_id: str, key: str) -> str:
    return f"{entry_id}_diyless_{key}"


def _value(raw: Any, binary: bool) -> Any:
    """A JSON value as a state: missing or null stays unknown."""
    if raw is None:
        return None
    if binary:
        if isinstance(raw, str):
            return raw.strip().lower() in ("true", "on", "1")
        return bool(raw)
    try:
        return float(raw)
    except TypeError, ValueError:
        return None


def _online(payload: str) -> bool | None:
    """The OpenTherm side of the avail message; None when it doesn't say."""
    try:
        data = json.loads(payload)
    except ValueError:
        data = payload
    if isinstance(data, dict):
        data = data.get("ot", data.get("climate"))
    if isinstance(data, str) and data.strip().lower() in ("online", "offline"):
        return data.strip().lower() == "online"
    return None


def signal_diyless(entry_id: str) -> str:
    return f"{DOMAIN}_diyless_{entry_id}"


class DiylessTelemetry:
    """Subscribes to the thermostat's state and avail topics and keeps the values."""

    def __init__(self, hass: HomeAssistant, entry_id: str, mac: str) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.mac = mac
        self.prefix = f"diyless_thermostat_{mac}"
        self.values: dict[str, Any] = {}
        # Unknown until the avail topic says otherwise: a retained message comes at once
        self.available = True
        self.subscribed = False
        self._unsubs: list[Callable[[], None]] = []

    @property
    def state_topic(self) -> str:
        return f"{self.prefix}/stat/things/thermostat/properties"

    @property
    def avail_topic(self) -> str:
        return f"{self.prefix}/avail"

    async def async_start(self) -> None:
        """Subscribe; without MQTT set up the sensors stay unavailable and nothing else changes."""
        from homeassistant.components import mqtt

        if not await mqtt.async_wait_for_mqtt_client(self.hass):
            _LOGGER.warning("DIYLess boiler telemetry is on, but MQTT is not set up in Home Assistant")
            self.available = False
            self._changed()
            return
        self._unsubs.append(await mqtt.async_subscribe(self.hass, self.state_topic, self._on_state))
        self._unsubs.append(await mqtt.async_subscribe(self.hass, self.avail_topic, self._on_avail))
        self.subscribed = True

    @callback
    def async_stop(self) -> None:
        while self._unsubs:
            self._unsubs.pop()()
        self.subscribed = False

    @callback
    def _on_state(self, msg: Any) -> None:
        try:
            data = json.loads(msg.payload)
        except TypeError, ValueError:
            _LOGGER.debug("DIYLess state message is not JSON: %s", msg.payload)
            return
        if not isinstance(data, dict):
            return
        values = {key: _value(data.get(field), True) for key, field in BINARY_FIELDS.items()}
        values.update({key: _value(data.get(field), False) for key, field in SENSOR_FIELDS.items()})
        self.values = values
        self._changed()

    @callback
    def _on_avail(self, msg: Any) -> None:
        online = _online(msg.payload)
        if online is not None and online != self.available:
            self.available = online
            self._changed()

    @callback
    def _changed(self) -> None:
        async_dispatcher_send(self.hass, signal_diyless(self.entry_id))

    def entity_for(self, key: str) -> str | None:
        """The entity id of this telemetry's sensor that feeds a learning field."""
        feed = FEEDS.get(key)
        if feed is None:
            return None
        platform, sensor = feed
        return er.async_get(self.hass).async_get_entity_id(platform, DOMAIN, unique_id(self.entry_id, sensor))
