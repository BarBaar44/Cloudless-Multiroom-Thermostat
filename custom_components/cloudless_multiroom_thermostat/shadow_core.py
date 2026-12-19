"""Shadow report (#282): what the current heating did, next to what the integration would have done.

Pure: one sample a minute goes in, per day counts come out. Two levels, kept apart:

- measured facts about the current heating: comfort misses, overshoot, heat
  while every valve was closed, heat with nobody home, heat into a room that
  is off, burner starts;
- decisions compared: minutes and first start / last stop of the actual heat
  against the integration's heat request, and TRV targets that differ from
  what it would have set.

"Actual heating" comes from whatever sensor there is (flame, CH active, the
thermostat's hvac_action); with none, the counts that need it stay at 0 and
``known`` says how many minutes it was known.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Final

KEEP_DAYS: Final = 35
FLAG_MIN: Final = 5  # minutes before a situation becomes a flag
MAX_FLAGS: Final = 50
OVERSHOOT_ABOVE: Final = 0.5  # degrees over target that count as overshoot
TRV_DIFF: Final = 0.5  # degrees a TRV target may differ from what would have been sent

SLOT_MIN: Final = 15  # the day strip: one slot per quarter of an hour
SLOTS: Final = 24 * 60 // SLOT_MIN
HOUSE: Final = "_house"

KIND_CLOSED_VALVES: Final = "closed_valves"
KIND_NOBODY_HOME: Final = "nobody_home"


@dataclass
class RoomSample:
    room_id: str
    name: str
    on: bool  # the room asks for heat at all (not off, not paused)
    current: float | None
    target: float
    trv_open: bool | None = None  # any TRV lets water through; None: no TRVs or can't say
    trv_differs: bool = False  # a TRV target differs from what would have been sent


@dataclass
class Sample:
    at: datetime  # local time
    actual: bool | None  # the current heating is on; None: no sensor says
    shadow: bool  # the integration would ask for heat
    present: bool | None = None  # None: no presence feature
    valves_closed: bool = False  # every valve says it is closed
    rooms: list[RoomSample] = field(default_factory=list)
    gas: float | None = None  # the gas meter (m³), for the estimate
    hot_water: bool = False  # the boiler heats tap water: its gas is not heating


def new_state(today: date) -> dict[str, Any]:
    return {"started": today.isoformat(), "days": {}, "flags": [], "open": {}, "prev": {}}


def _new_day(day: str) -> dict[str, Any]:
    return {
        "date": day,
        "minutes": 0,
        "known": 0,
        "actual_min": 0,
        "shadow_min": 0,
        "starts": 0,
        "shadow_starts": 0,
        "actual_first": None,
        "actual_last": None,
        "shadow_first": None,
        "shadow_last": None,
        "closed_valves_min": 0,
        "nobody_home_min": 0,
        "gas_heat": 0.0,  # m³ used in the minutes the heating was on (no hot water)
        "gas_min": 0,  # those minutes
        "rooms": {},
    }


def _new_room(name: str) -> dict[str, Any]:
    return {"name": name, "miss_min": 0, "over_min": 0, "over_max": 0.0, "off_heat_min": 0, "trv_diff_min": 0}


def add_sample(state: dict[str, Any], sample: Sample, hysteresis: float) -> None:
    """Count one minute."""
    key = sample.at.date().isoformat()
    day = state["days"].setdefault(key, _new_day(key))
    hhmm = sample.at.strftime("%H:%M")
    prev = state["prev"]
    day["minutes"] += 1
    if sample.shadow:
        day["shadow_min"] += 1
        day["shadow_first"] = day["shadow_first"] or hhmm
        day["shadow_last"] = hhmm
        if prev.get("shadow") is False:
            day["shadow_starts"] += 1
    actual = sample.actual
    if actual is not None:
        day["known"] += 1
    if actual:
        day["actual_min"] += 1
        day["actual_first"] = day["actual_first"] or hhmm
        day["actual_last"] = hhmm
        if prev.get("actual") is False:
            day["starts"] += 1
    prev["actual"], prev["shadow"] = actual, sample.shadow
    _add_gas(day, prev, sample)

    closed = bool(actual) and sample.valves_closed
    nobody = bool(actual) and sample.present is False
    day["closed_valves_min"] += closed
    day["nobody_home_min"] += nobody
    _flag(state, KIND_CLOSED_VALVES, closed, sample.at)
    _flag(state, KIND_NOBODY_HOME, nobody, sample.at)

    slot = (sample.at.hour * 60 + sample.at.minute) // SLOT_MIN
    strip = day.setdefault("strip", {})
    _add_slot(strip, HOUSE, slot, sample.shadow, bool(actual))
    for room in sample.rooms:
        _add_room(day["rooms"].setdefault(room.room_id, _new_room(room.name)), room, bool(actual), hysteresis)
        would = room.on and room.current is not None and room.current < room.target
        heated = bool(actual) and room.trv_open is not False
        _add_slot(strip, room.room_id, slot, would, heated)


def _add_slot(strip: dict[str, list[list[int]]], key: str, slot: int, would: bool, did: bool) -> None:
    """Minutes per quarter of an hour: [it would heat, your heating heated]."""
    slots = strip.setdefault(key, [[0, 0] for _ in range(SLOTS)])
    slots[slot][0] += would
    slots[slot][1] += did


def _add_gas(day: dict[str, Any], prev: dict[str, Any], sample: Sample) -> None:
    """Gas of the minutes the heating was on, for m³ per hour of heating."""
    last, prev["gas"] = prev.get("gas"), sample.gas
    if last is None or sample.gas is None or not sample.actual or sample.hot_water:
        return
    used = sample.gas - last
    if 0 <= used < 1:  # a meter reset or a jump is no heating minute
        day["gas_heat"] = round(day.get("gas_heat", 0.0) + used, 4)
        day["gas_min"] = day.get("gas_min", 0) + 1


def _add_room(counts: dict[str, Any], room: RoomSample, actual: bool, hysteresis: float) -> None:
    counts["name"] = room.name
    counts["trv_diff_min"] += room.trv_differs
    if not room.on:
        counts["off_heat_min"] += actual and room.trv_open is True
        return
    if room.current is None:
        return
    if room.current < room.target - hysteresis:
        counts["miss_min"] += 1
    over = room.current - room.target
    if over > OVERSHOOT_ABOVE:
        counts["over_min"] += 1
        counts["over_max"] = round(max(counts["over_max"], over), 1)


def _flag(state: dict[str, Any], kind: str, now_on: bool, at: datetime) -> None:
    """Open, extend or close a flag; one that lasted FLAG_MIN minutes or more is kept."""
    opened = state["open"].get(kind)
    if now_on:
        if opened is None:
            state["open"][kind] = {"start": at.isoformat(timespec="minutes"), "minutes": 1}
        else:
            opened["minutes"] += 1
        return
    if opened is None:
        return
    del state["open"][kind]
    if opened["minutes"] >= FLAG_MIN:
        state["flags"].append({"kind": kind, "start": opened["start"], "end": at.isoformat(timespec="minutes")})
        del state["flags"][:-MAX_FLAGS]


def prune(state: dict[str, Any], today: date) -> None:
    """Keep KEEP_DAYS days and the flags of those days."""
    first = (today - timedelta(days=KEEP_DAYS - 1)).isoformat()
    state["days"] = {k: v for k, v in state["days"].items() if k >= first}
    for key, day in state["days"].items():
        if key < today.isoformat():
            day.pop("strip", None)  # only today's strip is drawn
    state["flags"] = [f for f in state["flags"] if f["start"][:10] >= first]


def trial_day(state: dict[str, Any], today: date) -> int:
    return (today - date.fromisoformat(state["started"])).days + 1


def _minutes(hhmm: str | None) -> int | None:
    if hhmm is None:
        return None
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def compared(day: dict[str, Any]) -> dict[str, Any]:
    """Start and stop of the day, actual against what would have been asked; minutes, + is later."""
    out: dict[str, Any] = {}
    for edge in ("first", "last"):
        actual = _minutes(day.get(f"actual_{edge}"))
        shadow = _minutes(day.get(f"shadow_{edge}"))
        out[edge] = None if actual is None or shadow is None else shadow - actual
    return out


def summary(state: dict[str, Any], today: date, days: int = 7) -> dict[str, Any]:
    """The last ``days`` days summed: one house row and one row per room."""
    first = (today - timedelta(days=days - 1)).isoformat()
    picked = [d for k, d in sorted(state["days"].items()) if k >= first]
    house: dict[str, Any] = {"days": len(picked)}
    for key in ("minutes", "known", "actual_min", "shadow_min", "starts", "closed_valves_min", "nobody_home_min"):
        house[key] = sum(d[key] for d in picked)
    burn_hours = house["actual_min"] / 60
    house["starts_per_hour"] = round(house["starts"] / burn_hours, 1) if burn_hours >= 1 else None
    starts = [c["first"] for d in picked if (c := compared(d))["first"] is not None]
    stops = [c["last"] for d in picked if (c := compared(d))["last"] is not None]
    house["start_diff_min"] = round(sum(starts) / len(starts)) if starts else None
    house["stop_diff_min"] = round(sum(stops) / len(stops)) if stops else None
    house["estimate"] = estimate(picked)
    rooms: dict[str, dict[str, Any]] = {}
    for d in picked:
        for room_id, counts in d["rooms"].items():
            row = rooms.setdefault(room_id, _new_room(counts["name"]))
            row["name"] = counts["name"]
            for key in ("miss_min", "over_min", "off_heat_min", "trv_diff_min"):
                row[key] += counts[key]
            row["over_max"] = max(row["over_max"], counts["over_max"])
    return {"house": house, "rooms": rooms}


def estimate(days: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Gas the integration's heat request would have used against your heating's, from your m³ per hour of heating.

    Rough on purpose: the minutes it would ask for heat are not the minutes a burner burns. None
    until there is an hour of heating with gas.
    """
    gas = sum(d.get("gas_heat", 0.0) for d in days)
    minutes = sum(d.get("gas_min", 0) for d in days)
    if minutes < 60 or gas <= 0:
        return None
    per_hour = gas / (minutes / 60)
    actual = sum(d["actual_min"] for d in days)
    shadow = sum(d["shadow_min"] for d in days)
    return {"m3_per_hour": round(per_hour, 3), "difference_m3": round(per_hour * (shadow - actual) / 60, 1)}
