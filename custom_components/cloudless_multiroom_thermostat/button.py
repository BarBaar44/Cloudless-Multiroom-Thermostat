"""One-click learning data export: writes the anonymized file and links a prefilled issue (#238).

Nothing is sent: the button only writes the file on this Home Assistant, like the action.
"""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import CMTConfigEntry
from .controller import HeatingController
from .entity import system_device_info
from .learning.export import async_export_and_notify

PARALLEL_UPDATES = 1
EXPORT_DAYS = 14


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CMTConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    controller = entry.runtime_data
    if controller.learning is not None:
        async_add_entities([ExportLearningDataButton(controller)])


class ExportLearningDataButton(ButtonEntity):
    """Export the last two weeks of learning data, anonymized, to a local file."""

    _attr_has_entity_name = True
    _attr_translation_key = "export_learning_data"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:file-export-outline"

    def __init__(self, controller: HeatingController) -> None:
        self._controller = controller
        self._attr_unique_id = f"{controller.entry.entry_id}_export_learning_data"
        self._attr_device_info = system_device_info(controller)

    async def async_press(self) -> None:
        runner = self._controller.learning
        if runner is not None:
            await async_export_and_notify(runner, EXPORT_DAYS, {})
