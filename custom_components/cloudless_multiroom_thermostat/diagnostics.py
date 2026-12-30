"""Download diagnostics: the settings and live state of one heating system in one file.

Nothing in it is secret (entity ids, room names and temperatures), so nothing
is redacted; the learning files themselves stay out, only their size is given.
"""

from __future__ import annotations

import os
from typing import Any

from homeassistant.core import HomeAssistant

from . import CMTConfigEntry
from .control.room import Room
from .controller import HeatingController
from .schedule import SCHEMA_VERSION


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: CMTConfigEntry) -> dict[str, Any]:
    """Settings, rooms, winner, schedules and learning status of a heating system."""
    controller = entry.runtime_data
    return {
        "entry": {
            "title": entry.title,
            "version": f"{entry.version}.{entry.minor_version}",
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "system": {
            "present": controller.present,
            "presence_home": controller.presence_home,
            "off_temp": controller.off_temp,
            "away_mode": controller.away_mode,
            "source_running": controller.source_running(),
            "winner": {
                "room_id": controller.winner.room_id,
                "name": controller.winner.name,
                "target": controller.winner.target,
                "current": controller.winner.current,
                "delta": controller.winner.delta,
            },
        },
        "valve_exercise": {"room_id": controller.exercise.room_id, "last": controller.exercise.last},
        "rooms": {room_id: _room(controller, room) for room_id, room in controller.rooms.items()},
        "schedules": _schedules(controller),
        "learning": await _learning(hass, controller),
    }


def _room(controller: HeatingController, room: Room) -> dict[str, Any]:
    scheduler = controller.scheduler
    return {
        "name": room.name,
        "config": dict(room.config),
        "hvac_on": room.hvac_on,
        "target": room.target,
        "effective_target": controller.effective_target(room),
        "preset": room.preset,
        "current": room.current,
        "role": controller.role(room),
        "pause_reason": controller.pause_reason(room),
        "window_open": room.window_open,
        "manual_pause": room.manual_pause,
        "preset_temps": room.preset_temps,
        "schedule_state": scheduler.state(room),
        "override": scheduler.override(room),
        "manual": scheduler.manual(room),
        "external_sensor_ignored": controller.external.ignored(room),
    }


def _schedules(controller: HeatingController) -> dict[str, Any]:
    store = controller.scheduler.store
    return {
        "schema": SCHEMA_VERSION,
        "blocked": None if store is None else store.blocked,
        "guest": controller.scheduler.guest(),
        "data": controller.scheduler.data,
    }


async def _learning(hass: HomeAssistant, controller: HeatingController) -> dict[str, Any]:
    runner = controller.learning
    if runner is None:
        return {"enabled": False}
    followed = runner.room
    return {
        "enabled": True,
        "followed_room_id": followed.room_id if followed else None,
        "files": await hass.async_add_executor_job(_file_sizes, runner.dir),
    }


def _file_sizes(directory: str) -> dict[str, int]:
    """Bytes per learning file; the records themselves stay out of the download."""
    if not os.path.isdir(directory):
        return {}
    return {
        name: os.path.getsize(os.path.join(directory, name))
        for name in sorted(os.listdir(directory))
        if os.path.isfile(os.path.join(directory, name))
    }
