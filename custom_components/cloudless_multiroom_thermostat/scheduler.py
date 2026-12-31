"""The heating scheduler: runs the room schedules in the integration.

Each room is in one of five schedule states:

- active: the room follows its week schedule; a target or preset set by hand
  (service call, card, HA's own thermostat card) is an override: until the
  next schedule change unless `set_override` says otherwise (a duration, or
  until Back to schedule). Overrides are dropped when everyone leaves, except
  those with keep when away, which rank above away for their room;
- none: the room has no schedule and holds the Temperature without schedule
  (15 °C by default); target and preset calls are refused;
- off: scheduling off, the room is the user's (presets and targets work as without schedules);
  a change by hand there ends after the room's Change by hand lasts (3 hours
  by default) and the room goes back to how it was, off included;
- suspended: schedules are suspended for the whole system; rooms with a
  schedule hold the Temperature without schedule. A change by hand takes that
  one room out of the suspend: it follows its schedule again, with the change
  on top, until schedules are resumed (or suspended again);
- blocked: the schedule file can't be used (newer version, broken); which
  rooms had scheduling off can't be known, so every room holds the
  Temperature without schedule.

Off is off, whatever the schedule says, and turning heat back on picks up
what the schedule says now. A target set by hand above the room temperature
turns an off room on. The scheduler only sets the room's target and preset;
away, windows and pauses still work on top.
"""

from __future__ import annotations

import copy
import logging
import math
from datetime import datetime, timedelta, tzinfo
from types import EllipsisType
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

from .const import (
    CONF_MANUAL_HOURS,
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_NO_SCHEDULE_TEMP,
    CONF_STEP,
    DEFAULT_MANUAL_HOURS,
    DEFAULT_MAX_TEMP,
    DEFAULT_MIN_TEMP,
    DEFAULT_NO_SCHEDULE_TEMP,
    DEFAULT_STEP,
    DOMAIN,
    SCHEDULE_ACTIVE,
    SCHEDULE_BLOCKED,
    SCHEDULE_NONE,
    SCHEDULE_OFF,
    SCHEDULE_SUSPENDED,
    UNTIL_NEXT_CHANGE,
    UNTIL_PERMANENT,
)
from .features import FEATURE_GUEST
from .schedule import (
    MODE_AT,
    PRESET_OFF,
    SCHEDULING_OFF,
    SCHEDULING_ON,
    Guest,
    ManualChange,
    Override,
    Restore,
    ScheduleData,
    ScheduleError,
    Week,
    current_occurrence,
    next_change,
    preset_ids,
    preset_temperature,
    presets_in_week,
    slug,
    validate_presets,
    validate_week,
)
from .util import guard, parse_dt

if TYPE_CHECKING:
    from .control.room import Room
    from .controller import HeatingController
    from .schedule_store import ScheduleStore

_LOGGER = logging.getLogger(__name__)

RETRY_AFTER_ERROR = timedelta(minutes=15)


def issue_ids(entry_id: str) -> tuple[str, str]:
    """Repairs issues of one heating system: rooms without schedule, file blocked."""
    return f"no_schedule_{entry_id}", f"schedules_blocked_{entry_id}"


def _refuse(key: str, **placeholders: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders or None
    )


class Scheduler:
    """Applies schedules and overrides to the rooms of one heating system."""

    def __init__(self, hass: HomeAssistant, controller: HeatingController) -> None:
        self.hass = hass
        self.controller = controller
        self._timer: CALLBACK_TYPE | None = None
        self._stopped = False  # after async_stop nothing arms a timer or applies again (#461)
        from .comfort import ComfortTimes
        from .sun import SunAssist

        self.sun = SunAssist(hass, self)
        self.comfort = ComfortTimes(self)

    # ------------------------------------------------------------- reading
    @property
    def store(self) -> ScheduleStore | None:
        return self.controller.schedules

    @property
    def loaded_store(self) -> ScheduleStore:
        """The schedule store, for code that only runs once it is set up."""
        store = self.store
        if store is None:
            raise RuntimeError("Schedule store is not set up")
        return store

    @property
    def data(self) -> ScheduleData | None:
        store = self.store
        return None if store is None else store.data

    @property
    def loaded(self) -> ScheduleData:
        """The schedule data, for code that only runs once it is loaded."""
        data = self.data
        if data is None:
            raise RuntimeError("Schedule data is not loaded")
        return data

    @property
    def no_schedule_temp(self) -> float:
        return float(self.controller.settings.get(CONF_NO_SCHEDULE_TEMP, DEFAULT_NO_SCHEDULE_TEMP))

    @property
    def tz(self) -> tzinfo:
        return dt_util.get_time_zone(self.hass.config.time_zone) or dt_util.get_default_time_zone()

    def state(self, room: Room) -> str:
        data = self.data
        if data is None:
            return SCHEDULE_BLOCKED
        entry = data["rooms"].get(room.room_id)
        if entry is None:
            return SCHEDULE_NONE
        if entry["scheduling"] == SCHEDULING_OFF:
            return SCHEDULE_OFF
        if data["suspended"] and room.room_id not in data["unsuspended"]:
            return SCHEDULE_SUSPENDED
        return SCHEDULE_ACTIVE

    def preset_ids(self) -> list[str]:
        data = self.data
        return preset_ids(data) if data is not None else ["eco", "warm"]

    def preset_temp(self, room: Room, preset: str) -> float:
        """The room's temperature for a preset; Off and not used give the off temperature."""
        data = self.data
        if data is None:
            temp = {"eco": room.eco_temp, "warm": room.warm_temp}.get(preset)
        else:
            temp = preset_temperature(data, room.room_id, preset)
        return self.controller.off_temp if temp is None else temp

    def preset_is_off(self, room: Room, preset: str) -> bool:
        """Off itself, or a preset of the list that this room marks not used (it means Off there)."""
        if preset == PRESET_OFF:
            return True
        data = self.data
        if data is None or preset not in self.preset_ids():
            return False
        return preset_temperature(data, room.room_id, preset) is None

    def override(self, room: Room, now: datetime | None = None) -> Override | None:
        data = self.data
        if data is None or self.state(room) != SCHEDULE_ACTIVE:
            return None
        found = data["overrides"].get(room.room_id)
        if not found:
            return None
        until = found.get("until")
        if until is not None and parse_dt(until) <= (now or dt_util.utcnow()):
            return None
        return found

    def guest(self, now: datetime | None = None) -> Guest | None:
        data = self.data
        guest = None if data is None else data.get("guest")
        if guest is None:
            return None
        until = guest.get("until")
        if until is not None and parse_dt(until) <= (now or dt_util.utcnow()):
            return None
        return guest

    def guest_active(self) -> bool:
        """Someone is home: the whole house runs its schedules, whatever presence says."""
        return self.controller.feature(FEATURE_GUEST) and self.guest() is not None

    async def async_set_guest(self, on: bool, until: datetime | None = None) -> None:
        data = self.data
        if data is None:
            raise _refuse("schedules_blocked", room=self.controller.entry.title)
        if not self.controller.feature(FEATURE_GUEST):
            raise _refuse("feature_off", feature="Guest mode", system=self.controller.entry.title)
        if on and until is not None and until <= dt_util.utcnow():
            raise _refuse("guest_end_in_past")
        data["guest"] = {"until": None if until is None else dt_util.as_utc(until).isoformat()} if on else None
        await self.loaded_store.async_save()
        self.controller.check_home()
        self.apply()

    def keeps_when_away(self, room: Room) -> bool:
        """An override with keep when away ranks above away for its room."""
        override = self.override(room)
        return bool(override and override.get("keep_away"))

    def _week(self, room: Room) -> Week:
        """The week of a room with an active schedule (scheduling on always has one)."""
        week = self.loaded["rooms"][room.room_id]["week"]
        if week is None:
            raise RuntimeError(f"{room.name} has scheduling on without a week")
        return week

    def next_change(self, room: Room, now: datetime | None = None) -> tuple[datetime, str, str] | None:
        """(instant, preset, mode) of the room's next schedule change."""
        if self.state(room) != SCHEDULE_ACTIVE:
            return None
        found = next_change(self._week(room), now or dt_util.utcnow(), self.tz)
        return None if found is None else (found[0], found[1]["preset"], found[1].get("mode", MODE_AT))

    def attributes(self, room: Room) -> dict[str, Any]:
        """For the card: schedule state, next change and override."""
        change = self.next_change(room)
        override = self.override(room)
        data = self.data
        entry = None if data is None else data["rooms"].get(room.room_id)
        active = self.state(room) == SCHEDULE_ACTIVE and override is None
        sun_assist = comfort = None
        if active:
            with guard(f"Sun assist for {room.name}"):
                sun_assist = self.sun.attributes(room)
            with guard(f"Comfort times for {room.name}"):
                comfort = self.comfort.attributes(room)
        return {
            "schedule_state": self.state(room),
            # The week for the card's today strip and editor (switch points, local time, Monday first)
            "schedule": None if entry is None else entry.get("week"),
            "schedules_suspended": bool(data and data["suspended"]),
            # The presets dialog and every schedule colour come from here
            "presets": None
            if data is None
            else [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "color": p.get("color"),
                    "temperature": preset_temperature(data, room.room_id, p["id"]),
                }
                for p in data["presets"]
            ],
            "override": None
            if override is None
            else {
                "target": override["target"],
                "preset": override.get("preset"),
                "until": _local_iso(override["until"]),
                "keep_when_away": bool(override.get("keep_away")),
            },
            "sun_assist": sun_assist,
            "next_change": None
            if change is None
            else {"at": dt_util.as_local(change[0]).isoformat(), "preset": change[1], "mode": change[2]},
            # A "warm by" switch point next: when the room starts, and whether it learned that
            "comfort": comfort,
            "manual": self._manual_attributes(room),
            "manual_change_hours": self.manual_hours(room),
            "override_until": None if override is None else _local_iso(override["until"]),
        }

    def manual(self, room: Room, now: datetime | None = None) -> ManualChange | None:
        """The running change by hand on a room with scheduling off, if any."""
        data = self.data
        if data is None or self.state(room) != SCHEDULE_OFF:
            return None
        found = data["manual"].get(room.room_id)
        if not found:
            return None
        until = found.get("until")
        if until is not None and parse_dt(until) <= (now or dt_util.utcnow()):
            return None
        return found

    def _manual_attributes(self, room: Room) -> dict[str, Any] | None:
        found = self.manual(room)
        if found is None:
            return None
        back = found["restore"]
        return {
            "until": _local_iso(found["until"]),
            "restore": {"on": back["hvac_on"], "target": back["target"], "preset": back["preset"]},
        }

    def manual_hours(self, room: Room) -> float:
        return float(room.config.get(CONF_MANUAL_HOURS, DEFAULT_MANUAL_HOURS))

    def room_now_target(self, room: Room) -> float | None:
        """One step above the room temperature, within min and max: the target a room turned on starts at.

        The first step on the room's step grid above the room temperature, so
        switching on always asks for a little heat.
        """
        if room.current is None:
            return None
        step = float(room.config.get(CONF_STEP, DEFAULT_STEP)) or DEFAULT_STEP
        low = float(room.config.get(CONF_MIN_TEMP, DEFAULT_MIN_TEMP))
        high = float(room.config.get(CONF_MAX_TEMP, DEFAULT_MAX_TEMP))
        above = (math.floor(round(room.current / step, 6)) + 1) * step
        return round(min(max(above, low), high), 2)

    # ------------------------------------------------------------ applying
    @callback
    def async_start(self) -> None:
        self._stopped = False
        self.apply()

    @callback
    def async_stop(self) -> None:
        self._stopped = True
        if self._timer is not None:
            self._timer()
            self._timer = None

    @callback
    def apply(self) -> None:
        """Set every scheduled room's target and preset for now, then wait for the next change.

        An error in one room, or in comfort times or sun assist, never stops the others or
        the timer (design rule 1); then it is tried again after RETRY_AFTER_ERROR.
        """
        if self._stopped:  # a background task of the learning runner can get here after unload
            return
        now = dt_util.utcnow()
        with guard("Ending expired changes") as expired:
            self._drop_expired(now)
        failed = expired.failed
        for room in self.controller.rooms.values():
            with guard(f"The schedule of {room.name}") as applied:
                failed |= self._apply_room(room, now)
            failed |= applied.failed
        with guard("The schedule repairs"):
            self._update_repairs()
        self._arm(now, retry=failed)
        self.controller.request_recompute()

    def _apply_room(self, room: Room, now: datetime) -> bool:
        """Set one room's target and preset; True when an optional part failed."""
        state = self.state(room)
        if state == SCHEDULE_OFF:
            return False
        if state != SCHEDULE_ACTIVE:
            room.target, room.preset = self.no_schedule_temp, None
            self.comfort.forget(room)
            return False
        override = self.override(room, now)
        if override is not None:
            room.target, room.preset = float(override["target"]), override.get("preset")
            self.comfort.forget(room)
            return False
        instant, point = current_occurrence(self._week(room), now, self.tz)
        room.preset = point["preset"]
        room.target = self.preset_temp(room, point["preset"])
        with guard(f"Sun assist for {room.name}") as sun:
            hold = self.sun.hold_for(room, instant, room.target, now)
            if hold is not None:
                room.target = hold  # the preset waits for the sun
        with guard(f"Comfort times for {room.name}") as comfort:
            early = self.comfort.early(room, now, room.target)
            if early is not None:
                room.preset, room.target = early["preset"], early["target"]  # warm by: started early
        return sun.failed or comfort.failed

    def _drop_expired(self, now: datetime) -> None:
        data = self.data
        if data is None:
            return
        guest = data.get("guest")
        if guest is not None and _ended(guest["until"], now):
            data["guest"] = None
            self.loaded_store.async_delay_save()
            self.controller.check_home()
        expired = [rid for rid, o in data["overrides"].items() if _ended(o["until"], now)]
        for rid in expired:
            del data["overrides"][rid]
        ended = [rid for rid, m in data["manual"].items() if _ended(m["until"], now)]
        for rid in ended:
            back = data["manual"].pop(rid)["restore"]
            room = self.controller.rooms.get(rid)
            if room is None or self.state(room) != SCHEDULE_OFF:
                continue
            room.hvac_on = bool(back["hvac_on"])
            room.preset = back["preset"] if back["preset"] in self.preset_ids() else None
            room.target = self.preset_temp(room, room.preset) if room.preset else float(back["target"])
            _LOGGER.debug("%s: change by hand ended, back to %s", room.name, back)
        if expired or ended:
            self.loaded_store.async_delay_save()

    def _arm(self, now: datetime, retry: bool = False) -> None:
        if self._stopped:
            return
        if self._timer is not None:
            self._timer()
            self._timer = None
        moments: list[datetime] = []
        for room in self.controller.rooms.values():
            with guard(f"The next change of {room.name}") as found:
                moments.extend(self._room_moments(room, now))
            retry |= found.failed
        with guard("The sun assist times") as sun:
            moments.extend(m for m in self.sun.moments() if m > now)
        with guard("The comfort times") as comfort:
            moments.extend(self.comfort.moments(now))
        with guard("The guest mode end") as guests:
            guest = self.guest(now)
            if guest is not None and guest["until"] is not None:
                moments.append(parse_dt(guest["until"]))
        if retry or sun.failed or comfort.failed or guests.failed:
            moments.append(now + RETRY_AFTER_ERROR)
        if moments:
            self._timer = async_track_point_in_utc_time(self.hass, self._on_timer, min(moments))

    def _room_moments(self, room: Room, now: datetime) -> list[datetime]:
        """The room's next schedule change, and when its override or change by hand ends."""
        change = self.next_change(room, now)
        moments = [] if change is None else [change[0]]
        for timed in (self.override(room, now), self.manual(room, now)):
            if timed is not None and timed["until"] is not None:
                moments.append(parse_dt(timed["until"]))
        return moments

    @callback
    def _on_timer(self, _now: datetime) -> None:
        self._timer = None
        self.apply()

    def _update_repairs(self) -> None:
        entry = self.controller.entry
        no_schedule, blocked = issue_ids(entry.entry_id)
        if self.store is not None and self.store.blocked is not None:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                blocked,
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key="schedules_blocked",
                translation_placeholders={"system": entry.title, "reason": self.store.blocked},
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, blocked)
        missing = sorted(r.name for r in self.controller.rooms.values() if self.state(r) == SCHEDULE_NONE)
        if missing:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                no_schedule,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="rooms_without_schedule",
                translation_placeholders={
                    "system": entry.title,
                    "rooms": ", ".join(missing),
                    "temperature": f"{self.no_schedule_temp:g}",
                },
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, no_schedule)

    # ------------------------------------------------------- user requests
    def _check_can_change(self, room: Room) -> str:
        state = self.state(room)
        if state == SCHEDULE_NONE:
            raise _refuse("no_schedule", room=room.name)
        if state == SCHEDULE_BLOCKED:
            raise _refuse("schedules_blocked", room=room.name)
        return SCHEDULE_ACTIVE if state == SCHEDULE_SUSPENDED else state

    def _unsuspend(self, room: Room) -> None:
        """A change by hand starts this room's schedule again; only once nothing can refuse it."""
        if self.state(room) == SCHEDULE_SUSPENDED:
            self.loaded["unsuspended"].append(room.room_id)

    def _warms(self, room: Room, target: float) -> bool:
        """A target above the room temperature turns an off room on."""
        return not room.hvac_on and room.current is not None and target > room.current

    async def async_request_target(self, room: Room, target: float, turn_on: bool = True) -> None:
        """A target set by hand: a timed change with scheduling off, else an override until the next change."""
        state = self._check_can_change(room)
        warms = turn_on and self._warms(room, target)
        if state == SCHEDULE_OFF:
            await self.async_manual_change(room, target=target, preset=None, hvac_on=True if warms else None)
            return
        self._unsuspend(room)
        if warms:
            room.hvac_on = True
        await self._async_set_override(room, target, None)

    async def async_request_hvac(self, room: Room, on: bool) -> None:
        """Heat or off by hand. Scheduling off: a room turned on starts at its room temperature."""
        if self.state(room) != SCHEDULE_OFF:
            self.controller.set_room_state(room.room_id, hvac_on=on)
            return
        if on == room.hvac_on:
            return
        start = self.room_now_target(room) if on else None
        await self.async_manual_change(room, hvac_on=on, target=start, preset=None if start is not None else ...)

    async def async_manual_change(
        self,
        room: Room,
        *,
        hvac_on: bool | None = None,
        target: float | None = None,
        preset: str | EllipsisType | None = ...,
        until: str | timedelta | None = None,
    ) -> None:
        """A change by hand on a room with scheduling off.

        The room's state from before the first change of a run is kept; the
        run ends after the room's Change by hand lasts (or `until`: a duration,
        or UNTIL_PERMANENT), and the room goes back to that state. A change
        that brings the room back to it ends the run. A later change without
        `until` starts the room's time again, except in a run without end.
        """
        data = self.data
        if data is not None:
            self._drop_expired(dt_util.utcnow())  # a run that just ended goes back first
        before: Restore = {"hvac_on": room.hvac_on, "target": room.target, "preset": room.preset}
        self.controller.set_room_state(room.room_id, hvac_on=hvac_on, target=target, preset=preset)
        if data is None:
            return
        running = self.manual(room)
        restore = running["restore"] if running is not None else before
        after = {"hvac_on": room.hvac_on, "target": room.target, "preset": room.preset}
        same = restore["hvac_on"] == after["hvac_on"] and (
            not after["hvac_on"] or (restore["target"] == after["target"] and restore["preset"] == after["preset"])
        )
        ends: datetime | None
        if isinstance(until, timedelta):
            ends = dt_util.utcnow() + until
        elif until == UNTIL_PERMANENT or (until is None and running is not None and running.get("until") is None):
            ends = None
        else:
            hours = self.manual_hours(room)
            if hours <= 0:
                same = True  # lasts until changed again: nothing to go back to
                ends = None
            else:
                ends = dt_util.utcnow() + timedelta(hours=hours)
        if same:
            if data["manual"].pop(room.room_id, None) is not None:
                await self.loaded_store.async_save()
        else:
            data["manual"][room.room_id] = {
                "until": None if ends is None else ends.isoformat(),
                "restore": restore,
            }
            await self.loaded_store.async_save()
        self._arm(dt_util.utcnow())
        self.controller.request_recompute()  # the card shows the end time

    async def async_clear_manual(self) -> None:
        """Forget every change by hand without going back (all off)."""
        data = self.data
        if data is not None and data["manual"]:
            data["manual"].clear()
            await self.loaded_store.async_save()
            self._arm(dt_util.utcnow())

    async def async_end_manual(self, room: Room) -> None:
        """Back to how it was: end the room's change by hand now."""
        found = self.manual(room)
        if found is None:
            return
        found["until"] = dt_util.utcnow().isoformat()
        self.apply()

    async def async_request_preset(self, room: Room, preset: str | None) -> None:
        """A preset chosen by hand; none on a scheduled room goes back to the schedule."""
        state = self._check_can_change(room)
        if preset is not None and preset != PRESET_OFF and preset not in self.preset_ids():
            raise _refuse("unknown_preset", preset=preset)
        self._unsuspend(room)
        if state == SCHEDULE_OFF:
            if preset is None:
                self.controller.set_room_state(room.room_id, preset=None)
            else:
                await self.async_manual_change(room, target=self.preset_temp(room, preset), preset=preset)
            return
        if preset is None:
            await self.async_resume(room)
            return
        await self._async_set_override(room, self.preset_temp(room, preset), preset)

    async def _async_set_override(
        self,
        room: Room,
        target: float,
        preset: str | None,
        until: str | timedelta = UNTIL_NEXT_CHANGE,
        keep_away: bool = False,
    ) -> None:
        if isinstance(until, timedelta):
            ends: datetime | None = dt_util.utcnow() + until
        elif until == UNTIL_PERMANENT:
            ends = None
        else:
            change = self.next_change(room)
            ends = None if change is None else change[0]
        self.loaded["overrides"][room.room_id] = {
            "target": target,
            "preset": preset,
            "until": None if ends is None else ends.isoformat(),
            "keep_away": keep_away,
        }
        await self.loaded_store.async_save()
        self.apply()

    async def async_set_override(
        self,
        room: Room,
        *,
        target: float | None = None,
        preset: str | None = None,
        until: str | timedelta = UNTIL_NEXT_CHANGE,
        keep_away: bool = False,
    ) -> None:
        """The override dialog: a target or preset, how long, and whether it stays when away."""
        if (target is None) == (preset is None):
            raise _refuse("override_target_or_preset")
        state = self._check_can_change(room)
        if preset is not None:
            if preset != PRESET_OFF and preset not in self.preset_ids():
                raise _refuse("unknown_preset", preset=preset)
            if state == SCHEDULE_OFF and preset == PRESET_OFF:
                raise _refuse("unknown_preset", preset=preset)
            target = self.preset_temp(room, preset)
        assert target is not None  # one of target and preset is set (checked above)
        self._unsuspend(room)
        target = float(target)
        warms = self._warms(room, target)
        if state == SCHEDULE_OFF:
            # Scheduling off: next change means the room's own time; keep when away doesn't apply
            if until == UNTIL_NEXT_CHANGE:  # the room's own time, chosen explicitly
                hours = self.manual_hours(room)
                until = timedelta(hours=hours) if hours > 0 else UNTIL_PERMANENT
            await self.async_manual_change(
                room, target=target, preset=preset, hvac_on=True if warms else None, until=until
            )
            return
        if warms:
            room.hvac_on = True
        await self._async_set_override(room, target, preset, until, keep_away)

    @callback
    def drop_overrides_for_away(self) -> None:
        """Everyone left: overrides go, except those kept when away. No grace time."""
        data = self.data
        if data is None:
            return
        dropped = [rid for rid, o in data["overrides"].items() if not o.get("keep_away")]
        for rid in dropped:
            del data["overrides"][rid]
        if dropped:
            self.loaded_store.async_delay_save()
            self.apply()

    async def async_resume(self, room: Room) -> None:
        """Back to schedule: drop the room's override. Scheduling off: end the change by hand now."""
        if self.manual(room) is not None:
            await self.async_end_manual(room)
            return
        if self.data is not None and self.data["overrides"].pop(room.room_id, None) is not None:
            await self.loaded_store.async_save()
        self.apply()

    async def async_set_presets(
        self,
        presets: list[dict[str, Any]] | None,
        temperatures: dict[str, dict[str, float | None]] | None,
    ) -> None:
        """The presets dialog: the preset list and each room's temperature per preset.

        `presets` is the whole list in order; a preset without an id is new and
        gets one from its name. `temperatures` maps room id to {preset: value or
        None (not used)}; presets left out keep their value. A preset still used
        in a schedule can't be removed. Eco and Warm always need a temperature.
        """
        data = self.data
        if data is None:
            raise _refuse("schedules_blocked", room=self.controller.entry.title)
        new = copy.deepcopy(data)
        if presets is not None:
            self._set_preset_list(data, new, presets)
        for room_id, values in (temperatures or {}).items():
            room = self.controller.rooms.get(room_id)
            if room is not None:
                _set_room_temperatures(new, room, values)
        data.update(new)  # every key is replaced
        for room_id, room in self.controller.rooms.items():
            room.preset_temps = self.loaded_store.temperatures(room_id)  # the rows were replaced
        await self.loaded_store.async_save()
        self.apply()

    def _set_preset_list(self, data: ScheduleData, new: ScheduleData, presets: list[dict[str, Any]]) -> None:
        """Put the new preset list in `new`; refuse if a preset still used in a schedule goes."""
        try:
            new["presets"] = validate_presets(_with_ids(presets))
        except ScheduleError as err:
            raise _refuse(err.key, **err.placeholders) from err
        ids = set(preset_ids(new))
        removed = set(preset_ids(data)) - ids
        in_use = sorted(
            {
                self.controller.rooms[rid].name
                for rid, room in data["rooms"].items()
                if rid in self.controller.rooms and (week := room["week"]) and presets_in_week(week) & removed
            }
        )
        if in_use:
            raise _refuse("preset_in_use", rooms=", ".join(in_use))
        for row in new["temperatures"].values():
            _fit_row(row, ids)
        for rid in [r for r, o in new["overrides"].items() if o.get("preset") in removed]:
            del new["overrides"][rid]

    async def async_set_schedule(self, room: Room, week: list[Any] | None, scheduling: str = SCHEDULING_ON) -> None:
        data = self.data
        if data is None:
            raise _refuse("schedules_blocked", room=room.name)
        current = data["rooms"].get(room.room_id)
        if week is not None:
            try:
                week = validate_week(week, preset_ids(data))
            except ScheduleError as err:
                raise _refuse(err.key, **err.placeholders) from err
        else:
            week = current["week"] if current else None
        if scheduling == SCHEDULING_ON and week is None:
            raise _refuse("no_week", room=room.name)
        data["rooms"][room.room_id] = {"scheduling": scheduling, "week": week}
        data["overrides"].pop(room.room_id, None)
        data["manual"].pop(room.room_id, None)
        await self.loaded_store.async_save()
        self.apply()

    async def async_suspend(self, suspended: bool) -> None:
        data = self.data
        if data is None:
            raise _refuse("schedules_blocked", room=self.controller.entry.title)
        if data["suspended"] != suspended or data["unsuspended"]:
            data["suspended"] = suspended
            data["unsuspended"] = []
            await self.loaded_store.async_save()
        self.apply()


def _with_ids(presets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The presets in order; a preset without an id gets one from its name."""
    taken = {p["id"] for p in presets if p.get("id")}
    given = []
    for preset in presets:
        preset = dict(preset)
        if not preset.get("id"):
            preset["id"] = slug(str(preset.get("name", "")), taken)
            taken.add(preset["id"])
        given.append(preset)
    return given


def _fit_row(row: dict[str, float | None], ids: set[str]) -> None:
    """A room's temperature row with exactly these presets; a new one starts unused."""
    for pid in list(row):
        if pid not in ids:
            del row[pid]
    for pid in ids:
        row.setdefault(pid, None)


def _set_room_temperatures(new: ScheduleData, room: Room, values: dict[str, float | None]) -> None:
    """Set a room's temperature per preset; presets left out keep their value."""
    row = new["temperatures"].setdefault(room.room_id, {})
    known = preset_ids(new)
    for pid, value in values.items():
        if pid not in known:
            raise _refuse("unknown_preset", preset=pid)
        row[pid] = _preset_temperature(room, pid, value)


def _preset_temperature(room: Room, pid: str, value: float | None) -> float | None:
    """A checked temperature: in the room's range, and Eco and Warm always need one."""
    if value is None:
        if pid in ("eco", "warm"):
            raise _refuse("builtin_needs_temperature", room=room.name, preset=pid)
        return None
    value = float(value)
    low = float(room.config.get(CONF_MIN_TEMP, DEFAULT_MIN_TEMP))
    high = float(room.config.get(CONF_MAX_TEMP, DEFAULT_MAX_TEMP))
    if not low <= value <= high:
        raise _refuse(
            "temperature_out_of_range",
            room=room.name,
            temperature=f"{value:g}",
            low=f"{low:g}",
            high=f"{high:g}",
        )
    return value


def _ended(until: str | None, now: datetime) -> bool:
    """A stored end time that has passed; None never ends."""
    if not until:
        return False
    return parse_dt(until) <= now


def _local_iso(until: str | None) -> str | None:
    """A stored end time in local time for the card, or None."""
    return None if until is None else dt_util.as_local(parse_dt(until)).isoformat()
