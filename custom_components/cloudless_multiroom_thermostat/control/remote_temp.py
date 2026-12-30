"""The Winning room temperature on a climate heat source, in place of its own sensor (beta)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_UNAVAILABLE
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later

from ..const import (
    CONF_HEAT_SOURCE_TYPE,
    CONF_SOURCE_CONTROL,
    CONF_SOURCE_ROOM_TEMP,
    DOMAIN,
    HEAT_SOURCE_CLIMATE,
    REMOTE_TEMP_MIN_INTERVAL_S,
    REMOTE_TEMP_RELEASE,
)
from ..util import number_value, to_float

if TYPE_CHECKING:
    from ..controller import HeatingController


def remote_issue_id(entry_id: str) -> str:
    """Repairs issue: the thermostat is not on the remote room temperature."""
    return f"remote_control_off_{entry_id}"


class RemoteTemperature:
    """Sends the Winning room temperature to the thermostat and gives it back when the system stops."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass
        self._sent_at = float("-inf")
        self._timer: CALLBACK_TYPE | None = None
        self._last: float | None = None
        self.repeat = False  # send the next value even if it looks unchanged (#555)

    @callback
    def on_control_change(self, _event: Event[EventStateChangedData]) -> None:
        self.update_repair()
        self.ctl._notify()

    @callback
    def on_temp_change(self, event: Event[EventStateChangedData]) -> None:
        """The input lost what was sent, for example after EMS-ESP restarted: send it again."""
        old, new = event.data["old_state"], event.data["new_state"]
        if new is None or (old is not None and old.state == new.state):
            return
        if to_float(new.state) != self._last:
            self.repeat = True
            self.ctl.request_recompute()

    @property
    def temp_entity(self) -> str | None:
        """Number on a climate heat source that takes the Winning room temperature."""
        if self.ctl.settings.get(CONF_HEAT_SOURCE_TYPE) != HEAT_SOURCE_CLIMATE:
            return None
        return self.ctl.settings.get(CONF_SOURCE_ROOM_TEMP) or None

    @property
    def control_entity(self) -> str | None:
        """Select that puts the thermostat on the remote room temperature."""
        if self.temp_entity is None:
            return None
        return self.ctl.settings.get(CONF_SOURCE_CONTROL) or None

    def control_off(self) -> bool:
        """The thermostat regulates on its own sensor: what is sent is ignored."""
        entity_id = self.control_entity
        state = self.hass.states.get(entity_id) if entity_id else None
        return state is not None and state.state.lower() == STATE_OFF

    @callback
    def update_repair(self) -> None:
        issue_id = remote_issue_id(self.ctl.entry.entry_id)
        if self.ctl.shadow is not None or not self.control_off():
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="remote_control_off",
            translation_placeholders={"system": self.ctl.entry.title, "entity": str(self.control_entity)},
        )

    def sync(self, force: bool) -> None:
        """Send the Winning room temperature to the thermostat, at most once a minute.

        With no winner it is the temperature of the room closest to its target,
        so the thermostat sees no demand against the off temperature it gets.
        """
        entity_id = self.temp_entity
        current = self.ctl.winner.current
        if entity_id is None or current is None:
            return
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        value = number_value(state, current)
        if not (force or self.repeat) and value in (to_float(state.state), self._last):
            return
        wait = REMOTE_TEMP_MIN_INTERVAL_S - (self.ctl.clock() - self._sent_at)
        if wait > 0:
            if self._timer is None:
                self._timer = async_call_later(self.hass, wait, self._due)
            return
        self._sent_at = self.ctl.clock()
        self._last = value
        self.repeat = False
        self.hass.async_create_task(self.ctl._call("number", "set_value", {ATTR_ENTITY_ID: entity_id, "value": value}))

    @callback
    def _due(self, _now: Any) -> None:
        self._timer = None
        self.sync(force=False)

    async def release(self) -> None:
        """Hand the thermostat back to its own sensor when the system stops."""
        entity_id = self.temp_entity
        state = self.hass.states.get(entity_id) if entity_id else None
        if entity_id is None or state is None or state.state == STATE_UNAVAILABLE:
            return
        await self.ctl._call("number", "set_value", {ATTR_ENTITY_ID: entity_id, "value": REMOTE_TEMP_RELEASE})

    def stop(self) -> None:
        """Cancel the timer."""
        if self._timer is not None:
            self._timer()
            self._timer = None
