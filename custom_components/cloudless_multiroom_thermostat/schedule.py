"""Schedule data model: presets, week schedules, overrides.

Pure functions on plain dicts, no Home Assistant imports, so the rules can be
tested on their own. `schedule_store.py` keeps the data in an HA Store.

Layout of the data (schema version 1):

    {
      "presets": [{"id": "eco", "name": "Eco", "builtin": true}, ...],
      "temperatures": {room_id: {preset_id: 15.0 | None}},   # None: not used
      "rooms": {room_id: {"scheduling": "on" | "off", "week": [[point, ...] x 7]}},
      "overrides": {room_id: {...}},
      "suspended": false,
      "unsuspended": [room_id, ...],   # taken out of the suspend by a change by hand
      "guest": None | {"until": iso | None},  # someone is home, whatever presence says
      "sun": {room_id: {"point": iso, "status": ..., "check_at": iso | None}},  # sun assist
      "comfort": {room_id: iso},   # comfort time whose early start began (its switch point)
    }

A point is {"time": "HH:MM", "preset": preset_id | "off", "mode": "at" | "by"}.
"by" (a comfort time) means the room must be at the preset's temperature by
then; it starts early (`comfort.py`).
The week starts on Monday (index 0). A room missing from "rooms" has no schedule.
Everything is keyed on the room id (the room's subentry id), never its name.
"""

from __future__ import annotations

import copy
import math
import re
from collections.abc import Mapping
from datetime import UTC, date, datetime, timedelta, tzinfo
from datetime import time as dt_time
from typing import Any, Final, NotRequired, TypedDict

SCHEMA_VERSION: Final = 1


class Preset(TypedDict):
    id: str
    name: str
    builtin: bool
    color: NotRequired[str]


class SwitchPoint(TypedDict):
    time: str  # HH:MM, local wall time
    preset: str  # a preset id or "off"
    mode: str  # "at" or "by"


type Week = list[list[SwitchPoint]]  # Monday first


class RoomSchedule(TypedDict):
    scheduling: str  # "on" or "off"
    week: Week | None


class Override(TypedDict):
    """A change by hand on a scheduled room."""

    target: float
    preset: str | None
    until: str | None  # ISO; None: until changed
    keep_away: bool


class Guest(TypedDict):
    until: str | None


class SunRecord(TypedDict):
    """Sun assist's decision for one switch point."""

    point: str  # ISO instant of the switch point
    status: str  # pending, holding or started
    check_at: str | None
    retries: NotRequired[int]
    retry_at: NotRequired[str | None]


class Restore(TypedDict):
    hvac_on: bool
    target: float
    preset: str | None


class ManualChange(TypedDict):
    """A change by hand on a room with scheduling off: it ends and the room goes back."""

    until: str | None
    restore: Restore


class ScheduleData(TypedDict):
    presets: list[Preset]
    temperatures: dict[str, dict[str, float | None]]  # room id -> preset id -> value; None: not used
    rooms: dict[str, RoomSchedule]
    overrides: dict[str, Override]
    suspended: bool
    unsuspended: list[str]
    guest: Guest | None
    sun: dict[str, SunRecord]
    manual: dict[str, ManualChange]
    comfort: dict[str, str]


# Limits. Constants, not settings: raising later is easy,
# lowering breaks schedules people already made.
MAX_PRESETS: Final = 10  # Eco and Warm included
MAX_POINTS_PER_DAY: Final = 12
RESOLUTION_MIN: Final = 15
DAYS: Final = 7

PRESET_OFF: Final = "off"  # fixed, uses the system off temperature; never in the preset list
BUILTIN_PRESETS: Final = (("eco", "Eco"), ("warm", "Warm"))

MODE_AT: Final = "at"  # the preset starts at the time
MODE_BY: Final = "by"  # warm by the time: the preset starts early enough (comfort times)
POINT_MODES: Final = (MODE_AT, MODE_BY)

SCHEDULING_ON: Final = "on"
SCHEDULING_OFF: Final = "off"  # the room is the user's: presets and targets by hand, no overrides

_PRESET_ID = re.compile(r"^[a-z0-9_]{1,32}$")
_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
_TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


class ScheduleError(ValueError):
    """Data that breaks a schedule rule.

    The message is English, for the log. `key` and `placeholders` name the
    translated message a service call shows (exceptions in the translations).
    """

    def __init__(self, message: str, key: str = "invalid_schedule_data", **placeholders: str) -> None:
        super().__init__(message)
        self.key = key
        self.placeholders = placeholders


# ------------------------------------------------------------------ presets
def builtin_presets() -> list[Preset]:
    return [{"id": pid, "name": name, "builtin": True} for pid, name in BUILTIN_PRESETS]


def validate_presets(presets: Any) -> list[Preset]:
    """Check the system preset list and return a clean copy."""
    if not isinstance(presets, list):
        raise ScheduleError("Presets must be a list", "presets_not_list")
    if len(presets) > MAX_PRESETS:
        raise ScheduleError(
            f"At most {MAX_PRESETS} presets, Eco and Warm included", "too_many_presets", max=str(MAX_PRESETS)
        )
    clean: list[Preset] = []
    seen: set[str] = set()
    names: set[str] = set()
    for preset in presets:
        item = _clean_preset(preset, seen, names)
        seen.add(item["id"])
        names.add(item["name"].casefold())
        clean.append(item)
    for pid, _ in BUILTIN_PRESETS:
        if pid not in seen:
            raise ScheduleError(f"The built in preset {pid!r} can't be removed", "builtin_preset_removed", preset=pid)
    return clean


def _clean_preset(preset: Any, seen: set[str], names: set[str]) -> Preset:
    """One checked preset; `seen` and `names` are the ids and folded names before it."""
    if not isinstance(preset, Mapping):
        raise ScheduleError("A preset must be an object with an id and a name", "preset_not_object")
    pid = _preset_id(preset.get("id"), seen)
    name = str(preset.get("name", "")).strip()
    if not name:
        raise ScheduleError(f"Preset {pid!r} needs a name", "preset_no_name", preset=pid)
    if name.casefold() in names:
        raise ScheduleError(f"Two presets are called {name!r}", "preset_name_twice", name=name)
    color = preset.get("color")
    if color not in (None, "") and (not isinstance(color, str) or not _COLOR.match(color)):
        raise ScheduleError(f"Colour of {name} must be like #ff5722", "preset_colour", name=name)
    item: Preset = {"id": pid, "name": name, "builtin": pid in dict(BUILTIN_PRESETS)}
    if color:
        item["color"] = color
    return item


def _preset_id(pid: Any, seen: set[str]) -> str:
    if not isinstance(pid, str) or not _PRESET_ID.match(pid):
        raise ScheduleError(
            f"Preset id {pid!r} must be lower case letters, digits or _", "preset_id_invalid", preset=str(pid)
        )
    if pid == PRESET_OFF:
        raise ScheduleError("Off is fixed and can't be a preset of its own", "preset_off")
    if pid in seen:
        raise ScheduleError(f"Preset {pid!r} is listed twice", "preset_twice", preset=pid)
    return pid


def slug(name: str, taken: set[str]) -> str:
    """A preset id for a new preset name: lower case letters, digits and _, unique."""
    base = re.sub(r"[^a-z0-9]+", "_", name.casefold()).strip("_")[:28] or "preset"
    candidate, n = base, 2
    while candidate in taken or candidate == PRESET_OFF:
        candidate, n = f"{base}_{n}", n + 1
    return candidate


def preset_ids(data: ScheduleData) -> list[str]:
    return [p["id"] for p in data["presets"]]


# ------------------------------------------------------------- switch points
def parse_time(value: Any) -> int:
    """Minutes after midnight for 'HH:MM' on the 15 minute grid."""
    if not isinstance(value, str) or not (match := _TIME.match(value)):
        raise ScheduleError(f"Time {value!r} must be HH:MM", "time_format", time=str(value))
    minutes = int(match.group(1)) * 60 + int(match.group(2))
    if minutes % RESOLUTION_MIN:
        raise ScheduleError(
            f"Time {value} must be on a {RESOLUTION_MIN} minute step", "time_step", time=value, step=str(RESOLUTION_MIN)
        )
    return minutes


def validate_point(point: Any, presets: list[str]) -> SwitchPoint:
    if not isinstance(point, Mapping):
        raise ScheduleError("A switch point must be an object with a time and a preset", "point_not_object")
    raw_time = point.get("time")
    parse_time(raw_time)
    time = str(raw_time)
    preset = point.get("preset")
    if preset != PRESET_OFF and preset not in presets:
        raise ScheduleError(
            f"Unknown preset {preset!r} at {time}", "point_unknown_preset", preset=str(preset), time=time
        )
    mode = point.get("mode", MODE_AT)
    if mode not in POINT_MODES:
        raise ScheduleError(f"Switch point mode {mode!r} must be at or by", "point_mode", mode=str(mode))
    return {"time": time, "preset": preset, "mode": mode}


def validate_week(week: Any, presets: list[str]) -> Week:
    """Check a week of switch points (Monday first) and return it sorted.

    A day may be empty: the last point before it holds over midnight. The week
    as a whole needs at least one point, or there is nothing to hold.
    """
    if not isinstance(week, list) or len(week) != DAYS:
        raise ScheduleError(f"A week needs {DAYS} days, Monday first", "week_days", days=str(DAYS))
    clean: Week = []
    for day in week:
        if not isinstance(day, list):
            raise ScheduleError("Each day must be a list of switch points", "day_not_list")
        if len(day) > MAX_POINTS_PER_DAY:
            raise ScheduleError(
                f"At most {MAX_POINTS_PER_DAY} switch points per day", "too_many_points", max=str(MAX_POINTS_PER_DAY)
            )
        points = sorted((validate_point(p, presets) for p in day), key=lambda p: parse_time(p["time"]))
        times = [p["time"] for p in points]
        if len(set(times)) != len(times):
            raise ScheduleError("Two switch points on the same day share a time", "points_share_time")
        clean.append(points)
    if not any(clean):
        raise ScheduleError("A schedule needs at least one switch point", "week_empty")
    return clean


def one_block_week(preset: str) -> Week:
    """One preset for the whole day, every day."""
    return [[{"time": "00:00", "preset": preset, "mode": MODE_AT}] for _ in range(DAYS)]


def default_week() -> Week:
    """The easy start: Eco, Warm 07:00 to 22:00, Eco, every day.

    Two switch points, so the card's editor shows handles to drag right away.
    """
    day = [("00:00", "eco"), ("07:00", "warm"), ("22:00", "eco")]
    return [[{"time": t, "preset": p, "mode": MODE_AT} for t, p in day] for _ in range(DAYS)]


def presets_in_week(week: Week) -> set[str]:
    return {p["preset"] for day in week for p in day if p["preset"] != PRESET_OFF}


# ------------------------------------------------------- room temperatures
def preset_temperature(data: ScheduleData, room_id: str, preset: str) -> float | None:
    """The room's temperature for a preset; None means Off (Off itself, or not used here)."""
    if preset == PRESET_OFF:
        return None
    value = data["temperatures"].get(room_id, {}).get(preset)
    return None if value is None else float(value)


# ---------------------------------------------------------------- the data
def empty_data() -> ScheduleData:
    return {
        "presets": builtin_presets(),
        "temperatures": {},
        "rooms": {},
        "overrides": {},
        "suspended": False,
        "unsuspended": [],
        "guest": None,
        "sun": {},
        "manual": {},  # changes by hand on rooms with scheduling off
        "comfort": {},  # early starts that began, by room: the switch point's instant
    }


def validate_data(data: Any) -> ScheduleData:
    """Check stored data as a whole; a ScheduleError means it is left as it is on disk."""
    if not isinstance(data, Mapping):
        raise ScheduleError("Stored schedule data is not an object")
    clean = empty_data()
    clean["presets"] = validate_presets(data.get("presets"))
    ids = preset_ids(clean)
    clean["temperatures"] = _clean_temperatures(data.get("temperatures", {}), ids)
    clean["rooms"] = _clean_rooms(data.get("rooms", {}), ids)
    overrides = data.get("overrides", {})
    if not isinstance(overrides, Mapping):
        raise ScheduleError("Overrides must be an object per room")
    clean["overrides"] = _clean_overrides(overrides)
    clean["suspended"] = bool(data.get("suspended", False))
    unsuspended = data.get("unsuspended", [])
    if not isinstance(unsuspended, list):
        raise ScheduleError("Rooms taken out of the suspend must be a list")
    clean["unsuspended"] = [str(r) for r in unsuspended] if clean["suspended"] else []
    clean["guest"] = _clean_guest(data.get("guest"))
    clean["sun"] = _clean_sun(data.get("sun", {}))
    clean["manual"] = _clean_manual(data.get("manual", {}))
    comfort = data.get("comfort", {})
    clean["comfort"] = (
        {str(r): v for r, v in comfort.items() if isinstance(v, str)} if isinstance(comfort, Mapping) else {}
    )
    return clean


def _clean_temperatures(temps: Any, ids: list[str]) -> dict[str, dict[str, float | None]]:
    if not isinstance(temps, Mapping):
        raise ScheduleError("Preset temperatures must be an object per room")
    clean: dict[str, dict[str, float | None]] = {}
    for room_id, row in temps.items():
        if not isinstance(row, Mapping):
            raise ScheduleError(f"Preset temperatures of room {room_id} must be an object")
        clean[room_id] = {pid: (None if row.get(pid) is None else float(row[pid])) for pid in ids}
    return clean


def _clean_rooms(rooms: Any, ids: list[str]) -> dict[str, RoomSchedule]:
    if not isinstance(rooms, Mapping):
        raise ScheduleError("Room schedules must be an object per room")
    clean: dict[str, RoomSchedule] = {}
    for room_id, room in rooms.items():
        scheduling = room.get("scheduling") if isinstance(room, Mapping) else None
        if scheduling not in (SCHEDULING_ON, SCHEDULING_OFF):
            raise ScheduleError(f"Room {room_id}: scheduling must be on or off")
        week = room.get("week")
        if scheduling == SCHEDULING_OFF and week is None:
            clean[room_id] = {"scheduling": SCHEDULING_OFF, "week": None}
        else:
            clean[room_id] = {"scheduling": scheduling, "week": validate_week(week, ids)}
    return clean


def _clean_guest(guest: Any) -> Guest | None:
    if guest is None:
        return None
    if not isinstance(guest, Mapping) or not (guest.get("until") is None or isinstance(guest["until"], str)):
        raise ScheduleError("Guest mode must be an object with an optional end time")
    until = guest.get("until")
    return {"until": until} if _readable_end(until) else None  # no guessing when it ends: dropped


def _readable_end(until: Any) -> bool:
    """None (no end), or a time with its time zone, as the integration stores it."""
    if until is None:
        return True
    try:
        return datetime.fromisoformat(until).tzinfo is not None
    except TypeError, ValueError:
        return False


def _clean_overrides(overrides: Mapping[str, Any]) -> dict[str, Override]:
    """Overrides: dropped rather than refused when odd."""
    clean: dict[str, Override] = {}
    for rid, rec in overrides.items():
        record = _clean_override(rec)
        if record is not None:
            clean[str(rid)] = record
    return clean


def _clean_override(rec: Any) -> Override | None:
    if not isinstance(rec, Mapping) or not _readable_end(rec.get("until")):
        return None
    try:
        target = float(rec["target"])
    except KeyError, TypeError, ValueError, OverflowError:
        return None
    if not math.isfinite(target):
        return None
    return {
        "target": target,
        "preset": None if rec.get("preset") is None else str(rec["preset"]),
        "until": rec.get("until"),
        "keep_away": bool(rec.get("keep_away")),
    }


def _clean_sun(sun: Any) -> dict[str, SunRecord]:
    """Sun assist decisions: dropped rather than refused when odd."""
    if not isinstance(sun, Mapping):
        return {}
    clean: dict[str, SunRecord] = {}
    for rid, rec in sun.items():
        record = _clean_sun_record(rec)
        if record is not None:
            clean[str(rid)] = record
    return clean


def _clean_sun_record(rec: Any) -> SunRecord | None:
    if not (
        isinstance(rec, Mapping)
        and isinstance(rec.get("point"), str)
        and rec.get("status") in ("pending", "holding", "started")
    ):
        return None
    clean: SunRecord = {"point": rec["point"], "status": rec["status"], "check_at": rec.get("check_at")}
    if "retries" in rec:
        try:
            clean["retries"] = int(rec["retries"])
        except TypeError, ValueError, OverflowError:
            return None
        clean["retry_at"] = rec.get("retry_at")
    return clean


def _clean_manual(manual: Any) -> dict[str, ManualChange]:
    """Changes by hand: dropped rather than refused when odd."""
    if not isinstance(manual, Mapping):
        return {}
    clean: dict[str, ManualChange] = {}
    for rid, rec in manual.items():
        record = _clean_manual_record(rec)
        if record is not None:
            clean[str(rid)] = record
    return clean


def _clean_manual_record(rec: Any) -> ManualChange | None:
    back = rec.get("restore") if isinstance(rec, Mapping) else None
    if not isinstance(back, Mapping) or not _readable_end(rec.get("until")):
        return None
    try:
        return {
            "until": rec.get("until"),
            "restore": {
                "hvac_on": bool(back["hvac_on"]),
                "target": float(back["target"]),
                "preset": None if back.get("preset") is None else str(back["preset"]),
            },
        }
    except KeyError, TypeError, ValueError:
        return None


def sync_rooms(
    data: ScheduleData,
    rooms: Mapping[str, tuple[float | None, float | None]],
    defaults: tuple[float, float] = (15.0, 19.0),
) -> bool:
    """Bring the data in line with the rooms that exist. Returns True when it changed.

    `rooms` maps room id to Eco and Warm values handed over by the room form
    (Add room, Edit room, or a v1 room upgraded to v2), None where the form
    handed nothing over. Handed over values replace the stored ones: the file
    is the only place they are kept. A new room gets a column with its Eco and
    Warm (the defaults when none were handed over) and every added preset not
    used. A removed room loses its temperatures, schedule and override (its
    learning records stay elsewhere).
    """
    before = copy.deepcopy(data)
    ids = preset_ids(data)
    temps = data["temperatures"]
    for room_id, handed in rooms.items():
        new = room_id not in temps
        row = temps.setdefault(room_id, {})
        for pid in ids:
            row.setdefault(pid, None)
        for pid, value, default in zip(("eco", "warm"), handed, defaults, strict=True):
            if value is not None:
                row[pid] = float(value)
            elif new or row[pid] is None:
                row[pid] = float(default)
    tables: tuple[dict[str, Any], ...] = (
        data.setdefault("temperatures", {}),
        data.setdefault("rooms", {}),
        data.setdefault("overrides", {}),
        data.setdefault("sun", {}),
        data.setdefault("manual", {}),
        data.setdefault("comfort", {}),
    )
    for table in tables:
        for room_id in [r for r in table if r not in rooms]:
            del table[room_id]
    data["unsuspended"] = [r for r in data.get("unsuspended", []) if r in rooms]
    return data != before


# ------------------------------------------------------------ evaluation
# Switch points are local wall time. Instants are aware datetimes. Working with
# instants (never wall times) keeps the daylight saving days right: a point in
# the skipped hour fires at the jump, a point in the repeated hour fires once.
def local_instant(day: date, minutes: int, tz: tzinfo) -> datetime:
    """The first instant the wall clock in `tz` reads day + minutes, or the jump past it."""
    wall = datetime.combine(day, dt_time()) + timedelta(minutes=minutes)
    first = wall.replace(tzinfo=tz, fold=0)
    utc = first.astimezone(UTC)
    if utc.astimezone(tz).replace(tzinfo=None) == wall:
        return utc  # exists; fold=0 is the first of a repeated time
    # In the skipped hour: fire at the jump, the first instant that reads later
    low = wall.replace(tzinfo=tz, fold=1).astimezone(UTC)
    high = utc
    while high - low > timedelta(minutes=1):
        mid = low + (high - low) / 2
        if mid.astimezone(tz).replace(tzinfo=None) >= wall:
            high = mid
        else:
            low = mid
    for step in range(61):  # land on the whole minute of the jump
        cand = (low + timedelta(minutes=step)).replace(second=0, microsecond=0)
        if cand.astimezone(tz).replace(tzinfo=None) >= wall:
            return cand
    return high


def occurrences(week: Week, now: datetime, tz: tzinfo) -> list[tuple[datetime, SwitchPoint]]:
    """Every switch point of last week, this week and next week as (instant, point), in order."""
    today = now.astimezone(tz).date()
    monday = today - timedelta(days=today.weekday())
    out: list[tuple[datetime, SwitchPoint]] = []
    for weeks in (-1, 0, 1):
        for index, day in enumerate(week):
            date_ = monday + timedelta(days=7 * weeks + index)
            out.extend((local_instant(date_, parse_time(p["time"]), tz), p) for p in day)
    out.sort(key=lambda item: item[0])
    return out


def current_occurrence(week: Week, now: datetime, tz: tzinfo) -> tuple[datetime, SwitchPoint]:
    """The switch point in force now and the instant it started (also over midnight)."""
    past = [item for item in occurrences(week, now, tz) if item[0] <= now]
    return past[-1]  # a week has at least one point, and last week is in the list


def current_point(week: Week, now: datetime, tz: tzinfo) -> SwitchPoint:
    """The switch point in force now (the last one at or before now, also over midnight)."""
    return current_occurrence(week, now, tz)[1]


def next_change(week: Week, now: datetime, tz: tzinfo) -> tuple[datetime, SwitchPoint] | None:
    """The next switch point to another preset than the one in force now.

    With a single preset all week (one block) there is no change; the next
    switch point is returned instead, so an override until the next change
    still ends (at the next midnight for one block).
    """
    current = current_point(week, now, tz)["preset"]
    upcoming = [(i, p) for i, p in occurrences(week, now, tz) if i > now]
    for instant, point in upcoming:
        if point["preset"] != current:
            return instant, point
    return upcoming[0] if upcoming else None
