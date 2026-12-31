"""The thermostat itself: off, or not in flow setpoint mode (#559).

Either way the rooms ask for heat and nothing comes, so a repair says why. A
thermostat that is off stays off: that may be on purpose. The flow setpoint
mode switch is turned on again when it comes back after being away, not when
somebody switched it off.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from homeassistant.const import STATE_OFF
from homeassistant.core import Event, EventStateChangedData, callback
from homeassistant.helpers import issue_registry as ir

from ..const import (
    CONF_FLOW_MODE_SWITCH,
    CONF_HEAT_SOURCE_ENTITY,
    CONF_HEAT_SOURCE_TYPE,
    DOMAIN,
    HEAT_SOURCE_CLIMATE,
    WRITE_GRACE_S,
)
from ..util import BAD_STATES

if TYPE_CHECKING:
    from ..controller import HeatingController

HEAT_SOURCE_OFF: Final = "heat_source_off"
FLOW_MODE_OFF: Final = "flow_mode_off"


def source_issue_ids(entry_id: str) -> tuple[str, str]:
    return f"{HEAT_SOURCE_OFF}_{entry_id}", f"{FLOW_MODE_OFF}_{entry_id}"


class HeatSource:
    """Watches that the thermostat does what it is sent."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass
        self._turned_on_at = float("-inf")

    @property
    def mode_switch(self) -> str | None:
        """The flow setpoint mode switch, only with Flow from the integration."""
        if not self.ctl.flow.enabled:
            return None
        return self.ctl.settings.get(CONF_FLOW_MODE_SWITCH) or None

    async def async_flow_mode_on(self) -> None:
        self._turned_on_at = self.ctl.clock()
        await self.ctl.flow.async_mode(True)

    @callback
    def on_mode_change(self, event: Event[EventStateChangedData]) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        was_away = old is None or old.state in BAD_STATES
        if self.ctl._started and was_away and new is not None and new.state == STATE_OFF:
            self.hass.async_create_task(self.async_flow_mode_on())
        self.ctl.request_recompute()

    def _is_off(self, entity_id: str | None) -> bool:
        state = self.hass.states.get(entity_id) if entity_id else None
        return state is not None and state.state == STATE_OFF

    def _thermostat_off(self) -> str | None:
        """The thermostat climate that is off. Not with Flow from the integration:
        in flow setpoint mode it doesn't matter, and the other ways don't use it."""
        settings = self.ctl.settings
        if self.ctl.flow.enabled or settings.get(CONF_HEAT_SOURCE_TYPE) != HEAT_SOURCE_CLIMATE:
            return None
        entity_id = settings.get(CONF_HEAT_SOURCE_ENTITY)
        return entity_id if self._is_off(entity_id) else None

    def _flow_mode_off(self) -> str | None:
        # A switch that was just turned on gets time to say so
        if self.ctl.clock() - self._turned_on_at < WRITE_GRACE_S:
            return None
        return self.mode_switch if self._is_off(self.mode_switch) else None

    @callback
    def update_repairs(self) -> None:
        shadow = self.ctl.shadow is not None
        off_ids = source_issue_ids(self.ctl.entry.entry_id)
        found = (self._thermostat_off(), self._flow_mode_off())
        for key, issue_id, entity_id in zip((HEAT_SOURCE_OFF, FLOW_MODE_OFF), off_ids, found, strict=True):
            if shadow or entity_id is None:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key=key,
                translation_placeholders={"system": self.ctl.entry.title, "entity": entity_id},
            )
