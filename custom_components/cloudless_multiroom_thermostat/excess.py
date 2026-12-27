"""Excess heat (#509): where the heat goes that the asking rooms can't take.

The learning runner knows from the boiler's burns which rooms are too small for
its smallest flame (learning/excess_core.py). The user chooses, per room that
has this problem, which rooms may take the rest and how warm each may get: no
warmer than the room with the problem, up to a temperature, or no maximum. The
choice is kept in a small store. Without a choice, or when the chosen rooms
can't take it all, the room gets an alert, which the card shows.
"""

from __future__ import annotations

import logging
import math
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_TRVS, DOMAIN, EXCESS_SAME, EXCESS_UNLIMITED
from .logic import RoomDemand

if TYPE_CHECKING:
    from .controller import HeatingController, Room

_LOGGER = logging.getLogger(__name__)

MARGIN: Final = 0.5  # a room joins only this far below its maximum, so it doesn't open and close all the time
PUMP_ABOVE: Final = 5.0  # degC above its temperature a room without a maximum asks its floor pump for
_STORE_VERSION: Final = 1

Limit = str | float  # EXCESS_SAME, EXCESS_UNLIMITED or degC


def store_key(entry_id: str) -> str:
    return f"{DOMAIN}.{entry_id}.excess_heat"


async def async_remove(hass: HomeAssistant, entry_id: str) -> None:
    """Forget the choices of a removed heating system."""
    await Store[dict[str, Any]](hass, _STORE_VERSION, store_key(entry_id)).async_remove()


class ExcessHeat:
    """The user's choices, and which rooms take excess heat now."""

    def __init__(self, hass: HomeAssistant, ctl: HeatingController) -> None:
        self.ctl = ctl
        self._store: Store[dict[str, Any]] = Store(hass, _STORE_VERSION, store_key(ctl.entry.entry_id))
        # Per room with the problem: rooms (room id -> Limit), warn, since (ISO)
        self.choices: dict[str, dict[str, Any]] = {}
        self.takers: tuple[str, ...] = ()  # the rooms open now for heat the asking rooms can't take
        self.needed = False  # the rooms that ask now are known to be too small together
        self._for: frozenset[str] = frozenset()  # the asking rooms this was decided for
        self.log: dict[str, dict[str, Any]] = {}  # per room: its last time, so the card can say why it is warm

    async def async_load(self) -> None:
        data = await self._store.async_load()
        self.choices = dict((data or {}).get("choices") or {})

    # ---------------------------------------------------------- the choice
    async def async_choose(self, room_id: str, rooms: dict[str, Limit], warn: bool) -> None:
        """Remember who takes the heat this room can't. No rooms and warn on: undecided again."""
        if rooms or not warn:
            since = dt_util.now().isoformat(timespec="seconds")
            self.choices[room_id] = {"rooms": rooms, "warn": warn, "since": since}
        else:
            self.choices.pop(room_id, None)
        await self._store.async_save({"choices": self.choices})
        self.ctl.request_recompute()

    def choice(self, room_id: str) -> dict[str, Any] | None:
        """The choice for a room, without rooms that are gone; None when there is none left."""
        found = self.choices.get(room_id)
        if found is None:
            return None
        rooms = {r: limit for r, limit in found["rooms"].items() if r in self.ctl.rooms}
        return {**found, "rooms": rooms} if rooms or not found["warn"] else None

    def alert(self, room_id: str) -> str | None:
        """What the user should look at: "choose", "not_enough" (the chosen rooms), or None."""
        choice = self.choice(room_id)
        if self.ctl.learning is None or self.ctl.shadow is not None or (choice and not choice["warn"]):
            return None
        found: str | None = self.ctl.learning.excess_alert(room_id, choice["since"] if choice else None)
        return found

    # ------------------------------------------------------- who takes it now
    def asking(self) -> frozenset[str]:
        """The rooms below their target that take heat now."""
        return frozenset(
            room.room_id
            for room in self.ctl.rooms.values()
            if self.ctl.is_heating(room)
            and room.current is not None
            and round(self.ctl.effective_target(room) - room.current, 1) > 0
        )

    def open_rooms(self) -> frozenset[str]:
        """The rooms the boiler heats now: the asking ones and those taking the excess heat."""
        return self.asking() | set(self.takers)

    def _limits(self, asking: frozenset[str]) -> dict[str, float]:
        """How warm each chosen room may get, infinite without a maximum.

        The choices of every asking room count, not only of the one that drives the
        boiler: two rooms that take turns driving would open and close the rest.
        """
        out: dict[str, float] = {}
        for source in asking:
            for room_id, limit in ((self.choice(source) or {}).get("rooms") or {}).items():
                if limit == EXCESS_SAME:
                    degrees = self.ctl.effective_target(self.ctl.rooms[source])
                else:
                    degrees = math.inf if limit == EXCESS_UNLIMITED else float(limit)
                out[room_id] = max(degrees, out.get(room_id, -math.inf))
        return {room_id: limit for room_id, limit in out.items() if room_id not in asking}

    def _can_take(self, room: Room, limit: float, kept: bool) -> bool:
        """Whether a chosen room may warm up now: never while it is off, paused, or on a preset that means Off."""
        if room.bypass or not self.ctl.is_heating(room) or room.current is None:
            return False
        if room.preset is not None and self.ctl.scheduler.preset_is_off(room, room.preset):
            return False  # Off, heating against frost
        if not (room.config.get(CONF_TRVS) or room.pump):
            return False  # always open: nothing to add
        return room.current < limit - (0.0 if kept else MARGIN)

    def _plan(self) -> tuple[bool, tuple[str, ...]]:
        """Whether the asking rooms need help, and the chosen rooms that can give it now."""
        ctl = self.ctl
        if ctl.learning is None or ctl.shadow is not None or ctl.winner.room_id is None or not ctl.present:
            return False, ()
        asking = self.asking()
        same = asking == self._for
        # Once needed it stays so for the same rooms, also when the requested flow rises a little
        if not (same and self.needed) and not ctl.learning.excess_needed(asking):
            return False, ()
        kept = self.takers if same else ()
        limits = self._limits(asking)
        return True, tuple(r for r, x in sorted(limits.items()) if self._can_take(ctl.rooms[r], x, r in kept))

    def update(self) -> None:
        """Decide who takes it, and keep per room when, for whom and up to what."""
        asking = self.asking()
        self.needed, takers = self._plan()
        limits = self._limits(asking)
        rooms = self.ctl.rooms
        now = dt_util.now().isoformat(timespec="seconds")
        names = sorted(rooms[r].name for r in asking)
        for room_id in set(self.takers) - set(takers):
            self.log[room_id]["until"] = now
            _LOGGER.info("%s no longer takes excess heat", rooms[room_id].name)
        for room_id in takers:
            if room_id not in self.takers:
                self.log[room_id] = {"since": now, "until": None}
                _LOGGER.info("%s takes excess heat: too little for the boiler: %s", rooms[room_id].name, names)
            limit = limits[room_id]
            self.log[room_id].update({"for": names, "up_to": None if math.isinf(limit) else limit})
        self.takers, self._for = takers, asking

    @callback
    def check(self) -> None:
        """Every minute: the requested flow changes without the rooms changing."""
        if self._plan() != (self.needed, self.takers):
            self.ctl.request_recompute()

    def limit(self, room_id: str) -> float | None:
        """Up to where this room takes excess heat now, infinite without a maximum; None when it doesn't."""
        if room_id not in self.takers:
            return None
        up_to = self.log[room_id]["up_to"]
        return math.inf if up_to is None else float(up_to)

    def with_excess(self, demand: RoomDemand) -> RoomDemand:
        """A room taking excess heat, as if it asked for the heat up to its maximum: its floor pump runs too."""
        limit = self.limit(demand.room_id)
        if limit is None:
            return demand
        return replace(demand, target=(demand.current or 0.0) + PUMP_ABOVE if math.isinf(limit) else limit)

    def state(self) -> str:
        """What the excess heat sensor says."""
        learning = self.ctl.learning
        if learning is None or learning.excess_missing():
            return "missing_sensors"
        if self.alerts():
            return "action_needed"
        if self.takers:
            return "active"
        return "ready" if learning.excess_attributes()["too_small_alone"] else "learning"

    def alerts(self) -> list[str]:
        """The names of the rooms with an alert."""
        return [room.name for room_id, room in self.ctl.rooms.items() if self.alert(room_id)]
