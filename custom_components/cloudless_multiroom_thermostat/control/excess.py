"""Excess heat (#344): opted-in rooms open along when a small room alone cannot take the boiler's minimum output."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.event import async_call_later

from ..logic import ExcessPlan, ExcessRoom, excess_plan
from .boiler import boiler_min_power

if TYPE_CHECKING:
    from ..controller import HeatingController


EXCESS_MAX_WAIT_MIN = 30  # a small room waits at most this long for opted-in rooms (#344)
EXCESS_MAX_DELTA = 1.0  # and not once it is this many degrees below its target


class ExcessHeat:
    """Plans which rooms take excess heat, and how long a small room waits for them."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass
        self._wait_since: float | None = None
        self._timer: CALLBACK_TYPE | None = None

    def plan(self) -> ExcessPlan:
        """Which opted-in rooms take the excess heat, or that the small winner waits; empty when nothing applies."""
        if not any(room.takes_excess for room in self.ctl.rooms.values()) or self.ctl.winner.room_id is None:
            self._wait_since = None
            self._arm_timer(None)
            return ExcessPlan()
        rooms = [
            ExcessRoom(
                room.room_id,
                self.ctl.is_heating(room),
                room.drives,
                self.ctl.effective_target(room),
                room.warm_temp,
                room.current,
                room.emitter_kw,
                room.takes_excess and not room.lost,
            )
            for room in self.ctl.rooms.values()
        ]
        plan = excess_plan(self.ctl.winner.room_id, rooms, boiler_min_power(self.ctl))
        if not plan.waiting:
            self._wait_since = None
            self._arm_timer(None)
            return plan
        now = self.ctl.clock()
        if self._wait_since is None:
            self._wait_since = now
            self._arm_timer(60.0 * EXCESS_MAX_WAIT_MIN)  # the wait ends by itself, whatever the sensors do
        if now - self._wait_since >= 60.0 * EXCESS_MAX_WAIT_MIN or self.ctl.winner.delta >= EXCESS_MAX_DELTA:
            return ExcessPlan()  # waited long enough, or too cold: the room gets its heat
        return plan

    def _arm_timer(self, seconds: float | None) -> None:
        if self._timer is not None:
            self._timer()
            self._timer = None
        if seconds is not None:
            self._timer = async_call_later(self.hass, seconds + 1, self._due)

    @callback
    def _due(self, _now: Any) -> None:
        self._timer = None
        self.ctl.request_recompute()

    def stop(self) -> None:
        """Cancel the timer."""
        if self._timer is not None:
            self._timer()
            self._timer = None
