"""The learning event entity: what used to be a line in the evening report, as an event (#119).

An automation triggers on it to notify; the event type and its data say what happened.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import CMTConfigEntry
from .controller import HeatingController
from .entity import system_device_info
from .learning.runner_common import signal_learning_event
from .learning.runner_live import EVENT_TYPES

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CMTConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    controller = entry.runtime_data
    if controller.learning is not None:
        async_add_entities([LearningEvent(controller)])


class LearningEvent(EventEntity):
    """Warm-ups finished, automatic PID changes, boiler settings, learning progress, files moved aside."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "learning"
    _attr_event_types = EVENT_TYPES
    _attr_icon = "mdi:school-outline"

    def __init__(self, controller: HeatingController) -> None:
        self._controller = controller
        self._attr_unique_id = f"{controller.entry.entry_id}_learning_event"
        self._attr_device_info = system_device_info(controller)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal_learning_event(self._controller.entry.entry_id), self._on_event)
        )

    @callback
    def _on_event(self, event_type: str, data: dict[str, Any]) -> None:
        self._trigger_event(event_type, data)
        self.async_write_ha_state()
