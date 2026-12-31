"""What each room was set to, kept by room id (#557), and what to put back on a bypass TRV (#562).

Home Assistant's restore data goes by entity id and is dropped after 7 days,
so after a rename or a long time disabled it has nothing for the room. This
file is read then. A file that can't be read is left as it is.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import Any, Final, TypedDict

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

_STORE_VERSION: Final = 1


class RoomState(TypedDict):
    """What the user or the schedule set a room to."""

    on: bool
    target: float
    preset: str | None
    paused: bool


def store_key(entry_id: str) -> str:
    return f"{DOMAIN}.{entry_id}.rooms"


class RoomStore:
    """The last state of every room of one heating system."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, _STORE_VERSION, store_key(entry_id))
        self._rooms: dict[str, RoomState] = {}
        self.held: dict[str, float] = {}  # valve position number held for a bypass room -> value before
        self._blocked = False
        self._dirty = False

    async def async_load(self, room_ids: Iterable[str]) -> None:
        """Load the rooms that still exist. Never raises: this must not stop the heating."""
        try:
            data = await self._store.async_load()
        except HomeAssistantError as err:  # written by a newer version
            self._blocked = True
            _LOGGER.error("The saved room states can't be read and are left as they are: %s", err)
            return
        saved = (data or {}).get("rooms") or {}
        self.held = dict((data or {}).get("held") or {})
        self._rooms = {room_id: saved[room_id] for room_id in room_ids if room_id in saved}

    def get(self, room_id: str) -> RoomState | None:
        return self._rooms.get(room_id)

    @callback
    def set(self, room_id: str, state: RoomState) -> None:
        """Remember a room's state; written soon, only when it changed."""
        if self._blocked or self._rooms.get(room_id) == state:
            return
        self._rooms[room_id] = state
        self._save_soon()

    @callback
    def hold(self, number: str, before: float) -> None:
        """Remember a valve position number's value from before it was held."""
        if not self._blocked:
            self.held[number] = before
            self._save_soon()

    @callback
    def release(self, number: str) -> None:
        """The number no longer needs putting back."""
        if self.held.pop(number, None) is not None and not self._blocked:
            self._save_soon()

    def _save_soon(self) -> None:
        self._dirty = True
        self._store.async_delay_save(self._data, 5)

    def _data(self) -> dict[str, Any]:
        self._dirty = False
        return {"rooms": self._rooms, "held": self.held}

    async def async_flush(self) -> None:
        """Write what is still waiting, before an unload or reload."""
        if self._dirty:
            await self._store.async_save(self._data())

    async def async_remove(self) -> None:
        await self._store.async_remove()
