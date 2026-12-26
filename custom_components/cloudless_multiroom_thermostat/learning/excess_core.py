"""
excess_core - which rooms are too small for the boiler's minimum power, learned from its burns
-----------------------------------------------------------------------------------------------
Plain Python, no Home Assistant (#509). When the rooms that take heat can't
absorb the boiler's smallest flame, the water runs past the requested
temperature and the boiler stops itself within minutes, while heat is still
asked for. Every burn is therefore a measurement of the rooms that were open:

* a short burn that the boiler ended itself: too little for this water temperature;
* a long burn: enough.

Warmer water gives more heat and more rooms take more heat, so a short burn
also counts for colder water and for fewer rooms, a long burn for warmer
water and for more rooms. No radiator sizes are needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

SHORT_BURN_MIN = 10.0  # shorter counts as short cycling, as in the card's Boiler view
OVER_REQUEST = 2.0  # degC the water passed the request by when the boiler stopped itself
SHORT_NEEDED = 3  # short burns before a combination of rooms counts as too small
RECENT = 12  # the latest burns that say something about a combination
STUCK_HOURS = 24  # short burns no other room could prevent, this recent, are reported
KEEP_DAYS = 30  # older burns are forgotten, so a changed house is learned again
SAME_FLOW = 2.5  # degC of requested flow that counts as the same

Burn = dict[str, Any]  # t (ISO), rooms (sorted ids), request (degC, None for on/off), minutes, short


@dataclass(frozen=True)
class Reading:
    """The boiler and the rooms at one moment."""

    now: datetime
    flame: bool | None  # None: the sensor has no value
    dhw: bool
    water: float | None
    request: float | None  # requested flow temperature; None: not asked, or an on/off source
    rooms: frozenset[str]  # the rooms that take heat now
    asked: bool  # the heat source is asked for heat
    on_off: bool  # an on/off source: there is no requested temperature


class BurnWatch:
    """Follows the flame and turns each burn that says something into a record."""

    def __init__(self) -> None:
        self._flame: bool | None = None
        self._start: datetime | None = None
        self._rooms: frozenset[str] = frozenset()
        self._spoiled = False  # hot water, or other rooms halfway: says nothing about these rooms
        self._water: float | None = None
        self._request: float | None = None

    def update(self, r: Reading) -> Burn | None:
        """Take a reading; the record of the burn that just ended, or None."""
        before, self._flame = self._flame, r.flame
        if r.flame is None:
            self._start = None
            return None
        if r.flame and before is False:
            self._start, self._rooms, self._spoiled = r.now, r.rooms, False
            self._water = self._request = None
        if self._start is None:
            return None  # not burning, or the start was missed
        self._water = _highest(self._water, r.water)
        if r.request is not None:
            self._request = _highest(self._request, r.request)
        if r.flame:
            self._spoiled = self._spoiled or r.dhw or r.rooms != self._rooms
            return None
        minutes = (r.now - self._start).total_seconds() / 60
        self._start = None
        return self._record(r, minutes)

    def _record(self, r: Reading, minutes: float) -> Burn | None:
        if self._spoiled or r.dhw or not self._rooms or (self._request is None and not r.on_off):
            return None
        short = minutes < SHORT_BURN_MIN
        if short and not self._stopped_itself(r):
            return None  # the heat request ended: that is no short cycling
        return {
            "t": r.now.isoformat(timespec="seconds"),
            "rooms": sorted(self._rooms),
            "request": None if r.on_off else self._request,
            "minutes": round(minutes, 1),
            "short": short,
        }

    def _stopped_itself(self, r: Reading) -> bool:
        if not r.asked or r.rooms != self._rooms:
            return False
        if r.on_off:
            return True
        return self._water is not None and self._request is not None and self._water >= self._request + OVER_REQUEST


def _highest(a: float | None, b: float | None) -> float | None:
    return b if a is None else a if b is None else max(a, b)


def recent(burns: list[Burn], now: datetime) -> list[Burn]:
    """The burns that still count."""
    since = now - timedelta(days=KEEP_DAYS)
    return [b for b in burns if datetime.fromisoformat(b["t"]) >= since]


def _says(burn: Burn, rooms: frozenset[str], request: float | None) -> bool:
    """Whether a burn says something about these rooms at this requested flow."""
    if (burn["request"] is None) != (request is None):
        return False  # the heat source was changed between on/off and flow temperature
    burned = set(burn["rooms"])
    if burn["short"]:
        return rooms <= burned and (request is None or burn["request"] >= request - SAME_FLOW)
    return rooms >= burned and (request is None or burn["request"] <= request + SAME_FLOW)


def too_small(burns: list[Burn], rooms: frozenset[str], request: float | None) -> bool:
    """These rooms together are known to short cycle the boiler at this requested flow."""
    said = [b["short"] for b in burns if _says(b, rooms, request)][-RECENT:]
    short = sum(said)
    return short >= SHORT_NEEDED and short >= 2 * (len(said) - short)


def takers(
    burns: list[Burn], asking: frozenset[str], candidates: list[str], kept: tuple[str, ...], request: float | None
) -> tuple[str, ...] | None:
    """The rooms to open besides the asking ones, so the boiler can keep burning; None when no room can help.

    kept are the rooms already open for these same asking rooms: they stay, also
    when the request changes a little. The next candidates join while the
    combination is known to be too small. When even all of them are too few,
    none opens: they would warm up for nothing.
    """
    chosen = list(kept)
    waiting = [c for c in candidates if c not in kept]
    while too_small(burns, asking | set(chosen), request):
        if not waiting:
            return None
        chosen.append(waiting.pop(0))
    return tuple(chosen)


def stuck(burns: list[Burn], now: datetime) -> list[str]:
    """The asking rooms of the last short burn no other room could prevent; empty while those are rare."""
    since = now - timedelta(hours=STUCK_HOURS)
    found = [b for b in burns if b.get("stuck") and datetime.fromisoformat(b["t"]) >= since]
    return list(found[-1]["rooms"]) if len(found) >= SHORT_NEEDED else []


def learned(burns: list[Burn]) -> list[list[str]]:
    """The combinations known to be too small, fewest rooms first."""
    lowest: dict[frozenset[str], float | None] = {}
    for b in burns:
        if b["short"]:
            key = frozenset(b["rooms"])
            old = lowest.get(key)
            lowest[key] = b["request"] if old is None or b["request"] is None else min(old, b["request"])
    found = [rooms for rooms, request in lowest.items() if too_small(burns, rooms, request)]
    return sorted((sorted(rooms) for rooms in found), key=lambda rooms: (len(rooms), rooms))
