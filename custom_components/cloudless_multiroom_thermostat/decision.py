"""Why a room has its target: the rule that won, its parameters and what was added on top.

Worked out from the same state that sets the target (controller and scheduler), in the
same order: the room off, a pause, a preset that means Off, away, then what set the room's
own target. Nothing is stored; the decision sensor and the room's `decision` attribute
read it on every update.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final

from homeassistant.util import dt as dt_util

from .const import (
    AWAY_ECO,
    PAUSE_AWAY,
    PAUSE_MANUAL,
    PAUSE_WINDOW,
    SCHEDULE_ACTIVE,
    SCHEDULE_BLOCKED,
    SCHEDULE_NONE,
    SCHEDULE_OFF,
)
from .features import FEATURE_PRESENCE
from .util import parse_dt

if TYPE_CHECKING:
    from .control.room import Room
    from .controller import HeatingController

# Reason keys, in the order they win. The sensor's states; translated in en.json and nl.json.
BYPASS: Final = "bypass"  # always open: the TRVs are held fully open
NO_TEMPERATURE: Final = "no_temperature"  # sensor failed and no TRV temperature: shut down
OFF: Final = "off"  # the room is switched off
WINDOW: Final = "window"  # a window or door is open
PAUSED: Final = "paused"  # paused by hand (pause_room)
AWAY: Final = "away"  # everybody is away and rooms go off
SENSOR_LOST: Final = "sensor_lost"  # survival mode: Eco on the TRV's temperature
PRESET_OFF: Final = "preset_off"  # its preset means Off (Off, or a preset this room doesn't use)
FROST_GUARD: Final = "frost_guard"  # preset Off, but below the off temperature: heats to it
AWAY_ECO_REASON: Final = "away_eco"  # everybody is away and rooms are lowered to eco
OVERRIDE: Final = "override"  # a change by hand on a room with a schedule
SUN_ASSIST: Final = "sun_assist"  # the preset waits for the sun
COMFORT_TIME: Final = "comfort_time"  # warm by: the next preset started early
SCHEDULE: Final = "schedule"  # the schedule's switch point
MANUAL: Final = "manual"  # scheduling off, a change by hand that ends by itself
SCHEDULING_OFF: Final = "scheduling_off"  # scheduling off: the target the user set
NO_SCHEDULE: Final = "no_schedule"  # no schedule yet: the temperature without schedule
SUSPENDED: Final = "suspended"  # schedules suspended: the temperature without schedule
SCHEDULES_BLOCKED: Final = "schedules_blocked"  # the schedule file can't be used

REASONS: Final = [
    BYPASS,
    NO_TEMPERATURE,
    OFF,
    WINDOW,
    PAUSED,
    AWAY,
    SENSOR_LOST,
    PRESET_OFF,
    FROST_GUARD,
    AWAY_ECO_REASON,
    OVERRIDE,
    SUN_ASSIST,
    COMFORT_TIME,
    SCHEDULE,
    MANUAL,
    SCHEDULING_OFF,
    NO_SCHEDULE,
    SUSPENDED,
    SCHEDULES_BLOCKED,
]

_PAUSES: Final = {PAUSE_WINDOW: WINDOW, PAUSE_MANUAL: PAUSED, PAUSE_AWAY: AWAY}
_SCHEDULE_STATES: Final = {
    SCHEDULE_NONE: NO_SCHEDULE,
    SCHEDULE_BLOCKED: SCHEDULES_BLOCKED,
}


@dataclass(frozen=True)
class Decision:
    """The rule that set a room's target, and what was added on top."""

    reason: str
    target: float
    preset: str | None
    params: dict[str, Any] = field(default_factory=dict)
    adjustments: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "reason": self.reason,
            "params": self.params,
            "target": self.target,
            "preset": self.preset,
            "adjustments": self.adjustments,
        }


def _local(iso: str | None) -> str | None:
    return None if iso is None else dt_util.as_local(parse_dt(iso)).isoformat()


def room_decision(ctl: HeatingController, room: Room) -> Decision:
    """Why the room has the target the controller sends now."""
    if room.bypass:
        return Decision(BYPASS, ctl.effective_target(room), room.preset, {}, _adjustments(ctl, room))
    target = ctl.effective_target(room)
    reason, params = _held(ctl, room) or _own(ctl, room)
    return Decision(reason, target, room.preset, params, _adjustments(ctl, room))


def _held(ctl: HeatingController, room: Room) -> tuple[str, dict[str, Any]] | None:
    """A rule above the room's own target: a failed sensor, off, a pause, a preset that means Off, away."""
    if room.dead:
        return NO_TEMPERATURE, {}
    if not room.hvac_on:
        return OFF, {}
    pause = ctl.pause_reason(room)
    if pause is not None:
        return _PAUSES[pause], {}
    if room.survival:
        return SENSOR_LOST, {"eco_temperature": room.eco_temp}
    if room.preset is not None and ctl.scheduler.preset_is_off(room, room.preset):
        if ctl.preset_off(room):
            return PRESET_OFF, {"preset": room.preset}
        return FROST_GUARD, {"preset": room.preset, "off_temperature": ctl.off_temp}
    if _away_lowers(ctl, room):
        return AWAY_ECO_REASON, {"eco_temperature": room.eco_temp}
    return None


def _away_lowers(ctl: HeatingController, room: Room) -> bool:
    return (
        not ctl.present
        and ctl.away_mode == AWAY_ECO
        and not ctl.scheduler.keeps_when_away(room)
        and room.eco_temp < room.target
    )


def _own(ctl: HeatingController, room: Room) -> tuple[str, dict[str, Any]]:
    """What set the room's own target: the schedule and what changes it, or the user."""
    sched = ctl.scheduler
    state = sched.state(room)
    if state == SCHEDULE_OFF:
        return _scheduling_off(ctl, room)
    if state != SCHEDULE_ACTIVE:
        return _SCHEDULE_STATES.get(state, SUSPENDED), {"temperature": sched.no_schedule_temp}
    override = sched.override(room)
    if override is not None:
        return OVERRIDE, {
            "preset": override.get("preset"),
            "until": _local(override["until"]),
            "keep_when_away": bool(override.get("keep_away")),
        }
    sun = sched.sun.attributes(room)
    if sun is not None:
        return SUN_ASSIST, {"preset": room.preset, **sun}
    comfort = sched.comfort.attributes(room)
    if comfort is not None and comfort["started"]:
        return COMFORT_TIME, {"preset": room.preset, **comfort}
    change = sched.next_change(room)
    return SCHEDULE, {
        "preset": room.preset,
        "next_change": None if change is None else dt_util.as_local(change[0]).isoformat(),
        "next_preset": None if change is None else change[1],
    }


def _scheduling_off(ctl: HeatingController, room: Room) -> tuple[str, dict[str, Any]]:
    manual = ctl.scheduler.manual(room)
    if manual is None:
        return SCHEDULING_OFF, {"preset": room.preset}
    back = manual["restore"]
    return MANUAL, {
        "preset": room.preset,
        "until": _local(manual["until"]),
        "then": {"on": back["hvac_on"], "target": back["target"], "preset": back["preset"]},
    }


def _adjustments(ctl: HeatingController, room: Room) -> list[str]:
    """What changes the target on its way to the TRVs and the heat source, or who counts."""
    out = ["shadow"] if ctl.shadow is not None else []  # what it would do; nothing is sent (#282)
    if ctl.driving_room_id == room.room_id:
        out.append("winner")
    if ctl.holds_buffer(room.room_id) and room.buffer:
        out.append("overshoot_buffer")
    if not room.drives:
        out.append("heats_along")
    out.extend(_excess(ctl, room))
    if ctl.early_stop(room.room_id):
        out.append("early_stop")
    if ctl.exercise.room_id == room.room_id:
        out.extend(_exercised(ctl, room))
    if ctl.valve_guard.stopped and ctl.is_heating(room):
        out.append("valves_closed")
    if ctl.feature(FEATURE_PRESENCE) and not ctl.presence_home and ctl.scheduler.guest_active():
        out.append("guest_mode")
    if not ctl.present and ctl.scheduler.keeps_when_away(room):
        out.append("kept_when_away")
    return out


def _excess(ctl: HeatingController, room: Room) -> list[str]:
    """Excess heat (#344): this room opens along with a small room, or is the small room that waits."""
    if room.room_id in ctl.excess.takers:
        return ["takes_excess_heat"]
    if ctl.excess.waiting and ctl.excess_waiting_room == room.room_id:
        return ["waits_for_excess_heat"]
    return []


def _exercised(ctl: HeatingController, room: Room) -> list[str]:
    """What the weekly run moves, so the card can say why valves open or the floor runs."""
    out = []
    moved = room.exercised(ctl.valves.exercise_on())
    if any(entity_id != room.pump for entity_id in moved):
        out.append("valve_exercise")
    if room.pump_run:
        out.append("pump_run")
    return out
