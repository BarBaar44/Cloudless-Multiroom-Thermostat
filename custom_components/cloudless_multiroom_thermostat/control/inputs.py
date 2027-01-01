"""What the controller listens to: room sensors, windows, TRVs, presence and devices."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from homeassistant.components.climate.const import ATTR_CURRENT_TEMPERATURE
from homeassistant.const import STATE_HOME, STATE_NOT_HOME, STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, callback
from homeassistant.helpers.event import async_call_later, async_track_state_change_event

from ..const import (
    CONF_CH_SWITCH,
    CONF_EXT_SELECT,
    CONF_EXT_TEMP,
    CONF_HEAT_SOURCE_ENTITY,
    CONF_PRESENCE,
    CONF_PUMP_RETURN,
    CONF_TEMP_SENSOR,
    CONF_TRVS,
    CONF_WINDOW_CLOSE_DELAY,
    CONF_WINDOW_OPEN_DELAY,
    CONF_WINDOWS,
    DEFAULT_WINDOW_CLOSE_DELAY,
    DEFAULT_WINDOW_OPEN_DELAY,
    SENSOR_LOST_AFTER_S,
)
from ..features import FEATURE_PRESENCE, FEATURE_WINDOWS
from ..util import BAD_STATES, UnavailableLog, to_celsius, to_float

if TYPE_CHECKING:
    from ..controller import HeatingController
    from .room import Room

_LOGGER = logging.getLogger(__name__)


class Inputs:
    """Subscribes to the inputs and keeps what they say on the rooms."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass
        self.names: dict[str, str] = {}  # entity -> what it is, for the unavailable log
        self._unavailable = UnavailableLog(_LOGGER)
        self._unsubs: list[CALLBACK_TYPE] = []

    def start(self) -> None:
        """Read every input once and listen to it from now on."""
        watched: dict[str, Callable[[Event[EventStateChangedData]], None]] = {}
        for room in self.ctl.rooms.values():
            cfg = room.config
            sensor = cfg[CONF_TEMP_SENSOR]
            self.names[sensor] = f"{room.name} temperature sensor"
            self.read_temperature(room)
            self._unsubs.append(
                async_track_state_change_event(self.hass, [sensor], self._make_temp_listener(room.room_id))
            )
            windows = (cfg.get(CONF_WINDOWS) or []) if self.ctl.feature(FEATURE_WINDOWS) else []
            if windows:
                room.window_open = self._windows_open(room)
                self._unsubs.append(
                    async_track_state_change_event(self.hass, windows, self._make_window_listener(room.room_id))
                )
            for trv in cfg.get(CONF_TRVS) or []:
                self.names[trv] = f"{room.name} TRV"
                watched[trv] = self._make_trv_listener(room.room_id)
            self._watch_pump(room, watched)
            for number in cfg.get(CONF_EXT_TEMP) or []:
                watched[number] = self._make_ext_listener(room.room_id)
            for select in cfg.get(CONF_EXT_SELECT) or []:
                watched[select] = self._make_select_listener(room.room_id)

        presence = self.ctl.settings.get(CONF_PRESENCE) if self.ctl.feature(FEATURE_PRESENCE) else None
        if presence:
            self.ctl.presence_home = self.read_presence()
            self.ctl._was_home = self.ctl.present
            watched[presence] = self._on_presence_change
        self._watch_heat_source(watched)

        for entity_id, listener in watched.items():
            self._unsubs.append(async_track_state_change_event(self.hass, [entity_id], listener))

    def check_all(self) -> None:
        """Log the inputs that are unavailable, once Home Assistant has started."""
        for entity_id, what in self.names.items():
            self._unavailable.check(what, entity_id, self.hass.states.get(entity_id))

    def stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for room in self.ctl.rooms.values():
            if room._window_timer:
                room._window_timer()
                room._window_timer = None
            self._cancel_lost_timer(room)

    def _watch_pump(self, room: Room, watched: dict[str, Callable[[Event[EventStateChangedData]], None]]) -> None:
        """A room's pump switch and its return temperature (#324)."""
        if not room.pump:
            return
        self.names[room.pump] = f"{room.name} pump"
        watched[room.pump] = self._on_device_change
        if ret := room.config.get(CONF_PUMP_RETURN):
            self.names[ret] = f"{room.name} pump return temperature"
            watched[ret] = self._on_device_change

    def _watch_heat_source(self, watched: dict[str, Callable[[Event[EventStateChangedData]], None]]) -> None:
        for key, what in ((CONF_HEAT_SOURCE_ENTITY, "Heat source"), (CONF_CH_SWITCH, "Central heating switch")):
            if self.ctl.settings.get(key):
                self.names.setdefault(self.ctl.settings[key], what)
                watched.setdefault(self.ctl.settings[key], self._on_device_change)
        if mode := self.ctl.source.mode_switch:
            watched[mode] = self.ctl.source.on_mode_change
        control = self.ctl.remote.control_entity
        if control:
            watched[control] = self.ctl.remote.on_control_change
        # Not in shadow mode: the input never follows what is only logged
        if (temp := self.ctl.remote.temp_entity) and self.ctl.shadow is None:
            watched[temp] = self.ctl.remote.on_temp_change

    def _make_temp_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(event: Event[EventStateChangedData]) -> None:
            self._check_input(event)
            room = self.ctl.rooms[room_id]
            self.read_temperature(room)
            if self.ctl._started:
                self.ctl.external.push(room, force=False)
                self.ctl.external.enforce(room)
            self.ctl.request_recompute()

        return _listener

    def _make_trv_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(event: Event[EventStateChangedData]) -> None:
            self._check_input(event)
            new = event.data["new_state"]
            if new is not None and new.state not in BAD_STATES:
                self.ctl.trvs.report(self.ctl.rooms[room_id], new.entity_id, new.attributes)
            self.read_temperature(self.ctl.rooms[room_id])  # survival mode runs on the TRVs' temperature
            self.ctl.request_recompute()

        return _listener

    def _make_ext_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(event: Event[EventStateChangedData]) -> None:
            old = event.data["old_state"]
            # Only re-push when an input comes back, never fight normal updates
            if self.ctl._started and (old is None or old.state in BAD_STATES):
                self.ctl.external.push(self.ctl.rooms[room_id], force=False)

        return _listener

    def _make_select_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(_event: Event[EventStateChangedData]) -> None:
            # A button press, re-pair or factory reset can put the TRV back on its own sensor
            if self.ctl._started:
                self.ctl.external.enforce(self.ctl.rooms[room_id])
            self.ctl._notify()

        return _listener

    def _make_window_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(_event: Event[EventStateChangedData]) -> None:
            room = self.ctl.rooms[room_id]
            raw_open = self._windows_open(room)
            if room._window_timer:
                room._window_timer()
                room._window_timer = None
            if raw_open == room.window_open:
                return
            cfg = room.config
            delay = (
                cfg.get(CONF_WINDOW_OPEN_DELAY, DEFAULT_WINDOW_OPEN_DELAY)
                if raw_open
                else cfg.get(CONF_WINDOW_CLOSE_DELAY, DEFAULT_WINDOW_CLOSE_DELAY)
            )

            @callback
            def _commit(_now: Any) -> None:
                room._window_timer = None
                room.window_open = raw_open
                _LOGGER.debug("%s: window %s", room.name, "open" if raw_open else "closed")
                self.ctl.request_recompute()

            room._window_timer = async_call_later(self.hass, float(delay), _commit)

        return _listener

    @callback
    def _on_presence_change(self, _event: Event[EventStateChangedData]) -> None:
        present = self.read_presence()
        if present != self.ctl.presence_home:
            self.ctl.presence_home = present
            _LOGGER.debug("Presence: %s", "home" if present else "away")
            self.ctl.check_home()
            self.ctl.request_recompute()

    @callback
    def _on_device_change(self, event: Event[EventStateChangedData]) -> None:
        self._check_input(event)
        self.ctl.request_recompute()

    def _check_input(self, event: Event[EventStateChangedData]) -> None:
        """Log an input that goes unavailable or comes back (quality scale: log-when-unavailable).

        Before Home Assistant has started, entities still come up one by one;
        _async_on_started checks them all once it has.
        """
        entity_id = event.data["entity_id"]
        if self.ctl._started and entity_id in self.names:
            self._unavailable.check(self.names[entity_id], entity_id, event.data["new_state"])

    def read_temperature(self, room: Room) -> None:
        state = self.hass.states.get(room.config[CONF_TEMP_SENSOR])
        room.measured = to_celsius(to_float(state.state), state) if state else None
        if room.measured is not None:
            if room.lost:
                _LOGGER.info("%s: the room sensor reads again", room.name)
            room.lost = False
            self._cancel_lost_timer(room)
        elif not room.lost and room._lost_timer is None:
            self._arm_lost_timer(room)
        room.current = self._trv_temperature(room) if room.lost else room.measured

    def _trv_temperature(self, room: Room) -> float | None:
        """The lowest temperature the room's TRVs measure (when in doubt, stay warm); None without any."""
        found: list[float] = []
        for entity_id in room.config.get(CONF_TRVS) or []:
            state = self.hass.states.get(entity_id)
            if state is None or state.state == STATE_UNAVAILABLE:
                continue
            value = to_float(state.attributes.get(ATTR_CURRENT_TEMPERATURE))
            if value is not None:
                found.append(value)
        return min(found, default=None)

    def _cancel_lost_timer(self, room: Room) -> None:
        if room._lost_timer is not None:
            room._lost_timer()
            room._lost_timer = None

    def _arm_lost_timer(self, room: Room) -> None:
        """A restart or a short drop is not a failed sensor: wait before acting on it (#529)."""

        @callback
        def _due(_now: Any) -> None:
            room._lost_timer = None
            room.lost = True
            # A TRV that is fed the room temperature goes back to its own sensor first
            self.ctl.external.enforce(room)
            self.read_temperature(room)
            _LOGGER.warning(
                "%s: no room sensor reading, %s",
                room.name,
                "holding Eco on the TRV temperature" if room.current is not None else "and no TRV temperature",
            )
            self.ctl.request_recompute()

        room._lost_timer = async_call_later(self.hass, SENSOR_LOST_AFTER_S, _due)

    def _windows_open(self, room: Room) -> bool:
        for entity_id in room.config.get(CONF_WINDOWS) or []:
            state = self.hass.states.get(entity_id)
            if state is not None and state.state == STATE_ON:
                return True
        return False

    def read_presence(self) -> bool:
        entity_id = self.ctl.settings.get(CONF_PRESENCE)
        if not entity_id:
            return True
        state = self.hass.states.get(entity_id)
        if state is None or state.state in BAD_STATES:
            return True  # unknown presence keeps the house warm
        if state.state in (STATE_ON, STATE_HOME):
            return True
        if state.state in (STATE_OFF, STATE_NOT_HOME):
            return False
        if entity_id.startswith("zone."):
            return (to_float(state.state) or 0) > 0
        # person/device_tracker in another zone counts as away
        return False
