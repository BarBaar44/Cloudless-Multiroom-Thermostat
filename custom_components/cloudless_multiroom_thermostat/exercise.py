"""Exercise the TRV valves (#217) and room pumps (#324) about once a week, without firing the boiler.

A valve that doesn't move for a long time can stick with limescale. With the
system option on, the integration picks a quiet moment itself: daytime, no room
asking for heat and no schedule change coming up. Then it opens the TRVs of one
room at a time to their highest target for a few minutes and puts the normal
target back. The room's own target doesn't change, so the boiler never fires
for it. As soon as any room asks for heat, the exercise stops.

Skipped: bypass rooms (open anyway), rooms without TRVs, and TRVs that were
seen fully open in the last week (where the TRV reports its valve opening).
A room's pump switch (floor heating) with its weekly run on runs along with
the room's exercise, in the same slot; a pump that ran for heat that week is
skipped. The last exercise per TRV and pump is kept in a small store, so it
survives a restart.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN

EVERY: Final = timedelta(days=7)
OPEN_FOR: Final = timedelta(minutes=3)
QUIET_BEFORE_CHANGE: Final = timedelta(hours=1)  # no schedule change this soon
DAY_FROM: Final = 10  # local hours: the motors don't wake anyone
DAY_UNTIL: Final = 17
SEEN_OPEN_AT: Final = 90.0  # % : a reported valve opening this high counts as exercised
SEEN_RUNNING_EVERY: Final = timedelta(hours=1)
_STORE_VERSION: Final = 1


def store_key(entry_id: str) -> str:
    return f"{DOMAIN}.{entry_id}.valve_exercise"


def due(trvs: Iterable[str], last: dict[str, str], now: datetime) -> bool:
    """A TRV of the room wasn't fully open in the last week."""
    return any(trv not in last or now - datetime.fromisoformat(last[trv]) >= EVERY for trv in trvs)


def quiet_hour(local_now: datetime) -> bool:
    return DAY_FROM <= local_now.hour < DAY_UNTIL


class ValveExercise:
    """Which room's valves are open for an exercise, and when each TRV last was."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, _STORE_VERSION, store_key(entry_id))
        self.last: dict[str, str] = {}  # TRV entity id -> ISO time it was last fully open
        self.room_id: str | None = None  # the room being exercised
        self.until: datetime | None = None
        self._dirty = False

    async def async_load(self) -> None:
        data = await self._store.async_load()
        self.last = dict((data or {}).get("last") or {})

    def _save(self) -> None:
        self._dirty = True
        self._store.async_delay_save(self._data, 5)

    def _data(self) -> dict[str, Any]:
        self._dirty = False
        return {"last": self.last}

    async def async_flush(self) -> None:
        """Write what is still waiting, before an unload or reload."""
        if self._dirty:
            await self._store.async_save(self._data())

    async def async_remove(self) -> None:
        await self._store.async_remove()

    def start(self, room_id: str, now: datetime) -> None:
        self.room_id, self.until = room_id, now + OPEN_FOR

    def finish(self, trvs: Iterable[str], now: datetime) -> None:
        """The room's valves were open long enough: remember it."""
        for trv in trvs:
            self.last[trv] = now.isoformat()
        self.stop()
        self._save()

    def stop(self) -> None:
        self.room_id, self.until = None, None

    def seen_running(self, pump: str, now: datetime) -> None:
        """A pump that ran for heat needs no run this week (saved at most once an hour)."""
        last = self.last.get(pump)
        if last is None or now - datetime.fromisoformat(last) >= SEEN_RUNNING_EVERY:
            self.last[pump] = now.isoformat()
            self._save()

    def seen_open(self, trv: str, opening: Any, now: datetime) -> None:
        """A TRV that reports its valve fully open needs no exercise this week."""
        if isinstance(opening, int | float) and opening >= SEEN_OPEN_AT:
            self.last[trv] = now.isoformat()
            self._save()
