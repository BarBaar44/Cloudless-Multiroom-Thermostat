"""Fix flows for the what's-missing repairs (#311): pick the missing entity right in the repair."""

from __future__ import annotations

from typing import Any

import probatio as vol
from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.helpers import selector

from .missing import FIXABLE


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


async def async_create_fix_flow(hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None) -> RepairsFlow:
    data = data or {}
    return MissingEntityFlow(str(data.get("entry_id")), str(data.get("key")))
