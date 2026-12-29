"""Per room binary sensors (window open, debounced, and paused) and the DIYLess boiler states."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.binary_sensor.const import BinarySensorDeviceClass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import CMTConfigEntry
from .const import CONF_WINDOWS, SUBENTRY_ROOM, signal_update
from .control.room import Room
from .controller import HeatingController
from .diyless import BINARY_FIELDS, signal_diyless, unique_id
from .entity import remove_entity, room_device_info, system_device_info
from .features import FEATURE_WINDOWS

# Entities only change the integration's own state; nothing to throttle
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CMTConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    controller = entry.runtime_data
    for sub_id, sub in entry.subentries.items():
        # A room added while this setup was running is in the next one (the add reloads)
        if sub.subentry_type != SUBENTRY_ROOM or sub_id not in controller.rooms:
            continue
        room = controller.rooms[sub_id]
        entities: list[BinarySensorEntity] = [PausedSensor(controller, room)]
        if room.config.get(CONF_WINDOWS) and controller.feature(FEATURE_WINDOWS):
            entities.append(WindowSensor(controller, room))
        else:
            remove_entity(hass, "binary_sensor", f"{sub_id}_window")
        async_add_entities(entities, config_subentry_id=sub_id)
    if controller.diyless is not None:
        async_add_entities([DiylessBinarySensor(controller, key) for key in BINARY_FIELDS])
    else:
        for key in BINARY_FIELDS:
            remove_entity(hass, "binary_sensor", unique_id(controller.entry.entry_id, key))


class _RoomBinary(BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, controller: HeatingController, room: Room, key: str) -> None:
        self._controller = controller
        self._room = room
        self._attr_translation_key = key
        self._attr_unique_id = f"{room.room_id}_{key}"
        self._attr_device_info = room_device_info(controller, room)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal_update(self._controller.entry.entry_id), self._refresh)
        )

    @callback
    def _refresh(self) -> None:
        self.async_write_ha_state()


class WindowSensor(_RoomBinary):
    """Window state after the open/close delays, as the engine sees it."""

    _attr_device_class = BinarySensorDeviceClass.WINDOW

    def __init__(self, controller: HeatingController, room: Room) -> None:
        super().__init__(controller, room, "window")

    @property
    def is_on(self) -> bool:
        return self._room.window_open


class PausedSensor(_RoomBinary):
    """On while the room is set to heat but held off (window, away, manual)."""

    def __init__(self, controller: HeatingController, room: Room) -> None:
        super().__init__(controller, room, "paused")

    @property
    def is_on(self) -> bool:
        return self._controller.pause_reason(self._room) is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"reason": self._controller.pause_reason(self._room)}


class DiylessBinarySensor(BinarySensorEntity):
    """Burner, hot water, central heating and fault state read from a DIYLess thermostat over MQTT."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, controller: HeatingController, key: str) -> None:
        self._telemetry = controller.diyless
        self._key = key
        self._attr_translation_key = f"diyless_{key}"
        self._attr_unique_id = unique_id(controller.entry.entry_id, key)
        self._attr_device_info = system_device_info(controller)
        if key == "fault":
            self._attr_device_class = BinarySensorDeviceClass.PROBLEM

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal_diyless(self._telemetry.entry_id), self.async_write_ha_state)
        )

    @property
    def available(self) -> bool:
        return bool(self._telemetry.available)

    @property
    def is_on(self) -> bool | None:
        value = self._telemetry.values.get(self._key)
        return None if value is None else bool(value)
