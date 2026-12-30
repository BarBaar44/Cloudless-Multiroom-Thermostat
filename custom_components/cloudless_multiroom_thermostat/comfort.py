"""Comfort times: a switch point that says "warm by" starts its preset early.

A switch point with mode "by" to a preset warmer than the one in force means:
be at this temperature by then. The room starts heating as late as its
learned warm-up allows: the room's heat-up model (learning features) for
today's outdoor band, run with the flow limit as the flow the radiators get
(a warm-up asks the limit in full), from the room temperature now to the
preset's temperature, plus a margin. Without a model to trust (learning off,
too few warm-ups in this outdoor band, no outdoor temperature or flow limit)
the room starts its fallback time early (60 minutes by default) and says so.

The start is worked out again every 15 minutes while the switch point is
near, because the room keeps cooling meanwhile. Once the early start began
it is kept in the schedule file (`comfort`), so a restart or a room that
warms up doesn't stop it again; the switch point itself ends it.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Final, TypedDict

from homeassistant.util import dt as dt_util

from .const import CONF_COMFORT_FALLBACK, DEFAULT_COMFORT_FALLBACK
from .learning import heatup_core
from .schedule import MODE_BY, next_change

if TYPE_CHECKING:
    from .control.room import Room
    from .scheduler import Scheduler

_LOGGER = logging.getLogger(__name__)

MARGIN_MIN: Final = 10  # minutes added to the model's warm-up time
MAX_LEAD_MIN: Final = 240  # never start more than this early
RECHECK: Final = timedelta(minutes=15)

# Why the fallback time is used (shown in the room's attributes and the card)
WHY_LEARNING_OFF: Final = "learning_off"
WHY_NO_ROOM_TEMP: Final = "no_room_temperature"
WHY_NO_INPUTS: Final = "no_outdoor_or_flow_limit"
WHY_NOT_LEARNED: Final = "not_learned_yet"
WHY_TOO_SLOW: Final = "too_slow"  # the model doesn't get there within MAX_LEAD_MIN


class ComfortPlan(TypedDict):
    point: datetime  # the switch point's instant
    preset: str
    target: float
    starts: datetime
    lead_min: int
    learned: bool  # the start comes from the room's heat-up model
    why: str | None  # why not, or why it starts as early as allowed
    started: bool


def lead_minutes(model: dict[str, Any], rise: float, flow_above: float) -> int | None:
    """Minutes the model needs to raise the room by `rise` with the flow `flow_above` °C above it.

    Includes MARGIN_MIN. None when it doesn't get there within MAX_LEAD_MIN.
    """
    if rise <= 0:
        return 0
    if flow_above <= 0:
        return None
    y = heatup_core.simulate(model, [flow_above] * (MAX_LEAD_MIN + 1))
    reach = next((i for i, v in enumerate(y) if v >= rise), None)
    if reach is None or reach + MARGIN_MIN > MAX_LEAD_MIN:
        return None
    return reach + MARGIN_MIN


class ComfortTimes:
    """Early starts for the "warm by" switch points of one heating system."""

    def __init__(self, scheduler: Scheduler) -> None:
        self.scheduler = scheduler
        self._plans: dict[str, ComfortPlan] = {}

    def fallback_min(self, room: Room) -> int:
        value = int(float(room.config.get(CONF_COMFORT_FALLBACK, DEFAULT_COMFORT_FALLBACK)))
        return min(max(value, 0), MAX_LEAD_MIN)

    def _lead(self, room: Room, target: float) -> tuple[int, bool, str | None]:
        """(minutes early, learned, why) for reaching `target` from the room temperature now."""
        fallback = self.fallback_min(room)
        learning = self.scheduler.controller.learning
        if learning is None:
            return fallback, False, WHY_LEARNING_OFF
        if room.current is None:
            return fallback, False, WHY_NO_ROOM_TEMP
        outdoor, limit = learning.comfort_inputs()
        if outdoor is None or limit is None:
            return fallback, False, WHY_NO_INPUTS
        model = learning.heatup_model(room.room_id, outdoor)
        if model is None:
            return fallback, False, WHY_NOT_LEARNED
        lead = lead_minutes(model, target - room.current, limit - room.current)
        if lead is None:
            return MAX_LEAD_MIN, True, WHY_TOO_SLOW
        return lead, True, None

    def plan(self, room: Room, now: datetime, current_target: float) -> ComfortPlan | None:
        """The early start for the room's next switch point, if that is a "warm by" to a warmer preset."""
        sched = self.scheduler
        found = next_change(sched._week(room), now, sched.tz)
        if found is None:
            return None
        instant, point = found
        if point.get("mode") != MODE_BY or sched.preset_is_off(room, point["preset"]):
            return None
        target = sched.preset_temp(room, point["preset"])
        if target <= current_target:
            return None  # not warmer: nothing to start early
        lead, learned, why = self._lead(room, target)
        return {
            "point": instant,
            "preset": point["preset"],
            "target": target,
            "starts": instant - timedelta(minutes=lead),
            "lead_min": lead,
            "learned": learned,
            "why": why,
            "started": False,
        }

    def early(self, room: Room, now: datetime, current_target: float) -> ComfortPlan | None:
        """The plan when its early start has begun (the room heats to its preset now), else None."""
        data = self.scheduler.loaded
        rid = room.room_id
        plan = self.plan(room, now, current_target)
        began = data["comfort"].get(rid)
        if plan is None:
            self._plans.pop(rid, None)
            if began is not None:
                del data["comfort"][rid]
                self.scheduler.loaded_store.async_delay_save()
            return None
        point_iso = plan["point"].isoformat()
        if began == point_iso or now >= plan["starts"]:
            plan["started"] = True
            if began != point_iso:
                data["comfort"][rid] = point_iso
                self.scheduler.loaded_store.async_delay_save()
                _LOGGER.debug(
                    "%s: comfort time %s, starts %d min early (%s)",
                    room.name,
                    point_iso,
                    plan["lead_min"],
                    "learned" if plan["learned"] else plan["why"],
                )
        elif began is not None:
            del data["comfort"][rid]  # an earlier switch point's
            self.scheduler.loaded_store.async_delay_save()
        self._plans[rid] = plan
        return plan if plan["started"] else None

    def forget(self, room: Room) -> None:
        """The room isn't running its schedule now (override, off, suspended): no plan to show."""
        self._plans.pop(room.room_id, None)

    def moments(self, now: datetime) -> list[datetime]:
        """When to look again: the planned start, every 15 minutes while it is near."""
        out = []
        for plan in self._plans.values():
            if plan["started"] or plan["starts"] <= now:
                continue
            window = plan["point"] - timedelta(minutes=MAX_LEAD_MIN)
            out.append(min(plan["starts"], max(now + RECHECK, window)))
        return out

    def attributes(self, room: Room) -> dict[str, Any] | None:
        plan = self._plans.get(room.room_id)
        if plan is None:
            return None
        return {
            "at": dt_util.as_local(plan["point"]).isoformat(),
            "preset": plan["preset"],
            "starts": dt_util.as_local(plan["starts"]).isoformat(),
            "minutes_early": plan["lead_min"],
            "learned": plan["learned"],
            "why": plan["why"],
            "started": plan["started"],
        }
