"""Fix flows: pick a missing entity right in the repair (#311), or switch from shadow mode to Control (#312)."""

from __future__ import annotations

from typing import Any

import probatio as vol
from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.helpers import selector

from .const import CONF_MODE, DOCS_SHADOW_URL, MODE_CONTROL
from .missing import FIXABLE, SHADOW_READY


class MissingEntityFlow(RepairsFlow):
    """Ask for the one entity the repair is about and store it in the learning options."""

    def __init__(self, entry_id: str, key: str) -> None:
        self._entry_id = entry_id
        self._option, self._domain, self._device_class = FIXABLE[key]

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None:
            return self.async_abort(reason="system_gone")
        if user_input is not None:
            # The options listener reloads the system; the repair goes once the entity is set
            self.hass.config_entries.async_update_entry(
                entry, options={**entry.options, self._option: user_input[self._option]}
            )
            return self.async_create_entry(data={})
        config = selector.EntitySelectorConfig(domain=self._domain)
        if self._device_class:
            config["device_class"] = self._device_class
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required(self._option): selector.EntitySelector(config)}),
            description_placeholders={"system": entry.title},
        )


class SwitchToControlFlow(RepairsFlow):
    """Shadow mode learned enough: one confirm, and the system controls the heating (#312)."""

    def __init__(self, entry_id: str) -> None:
        self._entry_id = entry_id

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None:
            return self.async_abort(reason="system_gone")
        if user_input is not None:
            # The options listener reloads the system in Control; the repair goes with shadow mode
            self.hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_MODE: MODE_CONTROL})
            return self.async_create_entry(data={})
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({}),
            description_placeholders={"system": entry.title, "docs_url": DOCS_SHADOW_URL},
        )


async def async_create_fix_flow(hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None) -> RepairsFlow:
    data = data or {}
    if data.get("key") == SHADOW_READY:
        return SwitchToControlFlow(str(data.get("entry_id")))
    return MissingEntityFlow(str(data.get("entry_id")), str(data.get("key")))
