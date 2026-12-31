"""The valves as a group: no heat request into a closed circuit (#186), and the weekly exercise (#217)."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from ..const import (
    CONF_TRVS,
    CONF_VALVE_DELAY_MIN,
    CONF_VALVE_EXERCISE,
    CONF_VALVE_GUARD,
    DEFAULT_VALVE_DELAY_MIN,
    DEFAULT_VALVE_GUARD,
    DOMAIN,
)
from ..exercise import OPEN_FOR, QUIET_BEFORE_CHANGE, due, quiet_hour
from ..logic import RoomDemand
from ..util import BAD_STATES
from ..valves import trv_closed

if TYPE_CHECKING:
    from ..controller import HeatingController
    from .room import Room

_LOGGER = logging.getLogger(__name__)


def _below_target(demands: list[RoomDemand]) -> bool:
    """A room that drives the heat source is still below its target, however little."""
    return any(
        d.heating and d.drives and d.target is not None and d.current is not None and d.current < d.target
        for d in demands
    )


def valves_issue_id(entry_id: str) -> str:
    """Repairs issue: every valve is closed."""
    return f"valves_closed_{entry_id}"


class ValveControl:
    """Watches for every valve being closed, and exercises valves and pumps once a week."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass
        self._guard_timer: CALLBACK_TYPE | None = None
        self._exercise_timer: CALLBACK_TYPE | None = None

    def all_closed(self, demands: list[RoomDemand]) -> bool:
        """Update the guard: True while the heat request must stop because every valve is closed."""
        guard = self.ctl.valve_guard
        # In shadow mode there is no heat request to stop; the report counts closed valves instead
        on = bool(self.ctl.settings.get(CONF_VALVE_GUARD, DEFAULT_VALVE_GUARD)) and self.ctl.shadow is None
        delay = 60.0 * float(self.ctl.settings.get(CONF_VALVE_DELAY_MIN, DEFAULT_VALVE_DELAY_MIN))
        open_path, closed = self.paths()
        now = self.ctl.clock()
        was = guard.stopped
        # A flow request at target counts too: there is no winner then (#544). The stop takes that
        # request away itself, so while stopped the rooms still below target hold it (#553)
        asked = self.ctl.driving_room_id is not None or (was and self.ctl.flow.enabled and _below_target(demands))
        stop = guard.update(on and asked, open_path, closed, now, delay)
        if stop and not was:
            _LOGGER.warning("Every valve closed, heat request stopped: %s", closed)
        elif was and not stop:
            _LOGGER.info("A valve is open again, or no heat is asked: heat request back")
        self._update_repair()
        self._arm_guard_timer(guard.due_in(now, delay))
        return stop

    def paths(self) -> tuple[bool, list[str]]:
        """Whether water has a way through, and the TRVs that say they are closed."""
        closed: list[str] = []
        for room in self.ctl.rooms.values():
            trvs = room.config.get(CONF_TRVS) or []
            if not trvs or room.bypass:
                return True, []  # a radiator without a TRV, or a bypass room, is always open
            for trv in trvs:
                state = self.hass.states.get(trv)
                if state is None or state.state in BAD_STATES or not trv_closed(dict(state.attributes)):
                    return True, []  # open, or it can't say: never stop on an unknown
                closed.append(trv)
        return False, closed

    def _arm_guard_timer(self, due: float | None) -> None:
        if self._guard_timer is not None:
            self._guard_timer()
            self._guard_timer = None
        if due is not None:
            self._guard_timer = async_call_later(self.hass, due + 1, self._guard_due)

    @callback
    def _guard_due(self, _now: Any) -> None:
        self._guard_timer = None
        self.ctl.request_recompute()

    def _update_repair(self) -> None:
        issue_id = valves_issue_id(self.ctl.entry.entry_id)
        if not self.ctl.valve_guard.stopped:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="valves_closed",
            translation_placeholders={
                "system": self.ctl.entry.title,
                "trvs": ", ".join(self.ctl.valve_guard.closed_trvs),
            },
        )

    def exercise_step(self) -> None:
        """Start, keep or end a valve exercise. Any heat demand ends it at once. Never in shadow mode."""
        ex = self.ctl.exercise
        if self.ctl.shadow is not None:
            ex.stop()
            return
        now = dt_util.utcnow()
        if ex.room_id is not None:
            room = self.ctl.rooms.get(ex.room_id)
            if room is None or self.ctl.driving_room_id is not None or not room.exercised(self.exercise_on()):
                _LOGGER.info("Valve exercise stopped: heat is asked, or it was switched off")
                ex.stop()
            elif ex.until is not None and now >= ex.until:
                _LOGGER.info("%s: valves exercised", room.name)
                ex.finish(room.exercised(self.exercise_on()), now)
            return
        room = self._exercise_candidate(now)
        if room is not None:
            _LOGGER.info(
                "%s: exercising its valves and pump (open or running for a few minutes, the boiler stays off)",
                room.name,
            )
            ex.start(room.room_id, now)
            if self._exercise_timer is not None:
                self._exercise_timer()
            self._exercise_timer = async_call_later(self.hass, OPEN_FOR.total_seconds() + 5, self._exercise_due)

    @callback
    def _exercise_due(self, _now: Any) -> None:
        self._exercise_timer = None
        self.ctl.request_recompute()

    def exercise_on(self) -> bool:
        return bool(self.ctl.settings.get(CONF_VALVE_EXERCISE, False))

    def _exercise_candidate(self, now: Any) -> Room | None:
        """The room whose valves are due, at a quiet moment: daytime, no heat asked, no schedule change soon."""
        valves = self.exercise_on()
        if not self.ctl._started or self.ctl.driving_room_id is not None:
            return None
        if not valves and not any(room.pump_run for room in self.ctl.rooms.values()):
            return None
        if not quiet_hour(dt_util.as_local(now)):
            return None
        for room in self.ctl.rooms.values():
            change = self.ctl.scheduler.next_change(room, now)
            if change is not None and change[0] - now < QUIET_BEFORE_CHANGE:
                return None
        candidates = [
            room
            for room in self.ctl.rooms.values()
            if room.exercised(valves) and due(room.exercised(valves), self.ctl.exercise.last, now)
        ]
        # The room that waited longest first
        return min(
            candidates, key=lambda r: min(self.ctl.exercise.last.get(t, "") for t in r.exercised(valves)), default=None
        )

    def stop(self) -> None:
        """Cancel the timers."""
        if self._guard_timer is not None:
            self._guard_timer()
            self._guard_timer = None
        if self._exercise_timer is not None:
            self._exercise_timer()
            self._exercise_timer = None
