"""Writes to the TRVs' external temperature inputs, held back so a TRV can keep up (#525).

Some TRVs are slow to answer (a Shelly BLU TRV behind its gateway can take a
minute). So each input has at most one write in flight, and a changed room
temperature is sent at most once per EXT_TEMP_MIN_INTERVAL_S. Whatever the
room reads by then is what gets sent. Startup and the heartbeat skip the wait,
but never send on top of a pending write.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.event import async_call_later

from .const import EXT_TEMP_MIN_INTERVAL_S

if TYPE_CHECKING:
    from .control.room import Room
    from .controller import HeatingController


@dataclass
class _Input:
    """What is going on with one external temperature input."""

    sent_at: float = float("-inf")
    pending: bool = False
    timer: CALLBACK_TYPE | None = None

    def cancel_timer(self) -> None:
        if self.timer is not None:
            self.timer()
            self.timer = None


class ExternalTemperatureWriter:
    """One write at a time per input, with a minimum time between changes."""

    def __init__(
        self,
        ctl: HeatingController,
        read: Callable[[Room, str], tuple[float, bool] | None],
        clock: Callable[[], float],
    ) -> None:
        """read gives (value to send, input already holds it), or None when there is nothing to send."""
        self._ctl = ctl
        self._read = read
        self._clock = clock
        self._inputs: dict[str, _Input] = {}
        self._stopped = False

    def owns(self, entity_id: str) -> bool:
        return entity_id in self._inputs

    @callback
    def push(self, room: Room, entity_id: str, *, force: bool) -> None:
        """Send the room temperature now, later or not at all."""
        item = self._inputs.setdefault(entity_id, _Input())
        # A pending write looks at the room again when it ends
        if self._stopped or item.pending:
            return
        found = self._read(room, entity_id)
        if found is None:
            return
        value, unchanged = found
        if not force:
            if unchanged:
                return
            wait = EXT_TEMP_MIN_INTERVAL_S - (self._clock() - item.sent_at)
            if wait > 0:
                if item.timer is None:
                    item.timer = self._later(wait, room, entity_id)
                return
        item.cancel_timer()
        item.pending = True
        item.sent_at = self._clock()
        self._ctl.entry.async_create_background_task(
            self._ctl.hass, self._write(room, entity_id, value), f"external temperature {entity_id}"
        )

    def _later(self, wait: float, room: Room, entity_id: str) -> CALLBACK_TYPE:
        @callback
        def _due(_now: datetime) -> None:
            self._inputs[entity_id].timer = None
            self.push(room, entity_id, force=False)

        return async_call_later(self._ctl.hass, wait, _due)

    async def _write(self, room: Room, entity_id: str, value: float) -> None:
        try:
            await self._ctl._call("number", "set_value", {ATTR_ENTITY_ID: entity_id, "value": value})
        finally:
            self._inputs[entity_id].pending = False
        # The room may have moved on meanwhile; after a failure this also retries
        self.push(room, entity_id, force=False)

    @callback
    def stop(self) -> None:
        """Drop the waiting writes."""
        self._stopped = True
        for item in self._inputs.values():
            item.cancel_timer()
