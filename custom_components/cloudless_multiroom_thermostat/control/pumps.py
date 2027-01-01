"""The room pumps (floor heating, #324)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_ON
from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from ..const import CONF_HYSTERESIS, CONF_PUMP_RETURN, DEFAULT_HYSTERESIS, PUMP_RETURN_MARGIN
from ..logic import RoomDemand, pump_should_run
from ..util import guard, to_celsius, to_float

if TYPE_CHECKING:
    from ..controller import HeatingController
    from .room import Room


class PumpControl:
    """Runs a room's pump while the room asks for heat, and for its overrun after that."""

    def __init__(self, ctl: HeatingController) -> None:
        self.ctl = ctl
        self.hass = ctl.hass
        self._for_heat: set[str] = set()  # rooms whose pump runs for heat (#324)
        self._known: set[str] = set()
        self._until: dict[str, float] = {}  # room -> end of its pump overrun, clock seconds
        self._timer: CALLBACK_TYPE | None = None

    async def sync(self, demands: list[RoomDemand]) -> None:
        """A room's pump runs while the room asks for heat, with the heat source's hysteresis (#324).

        Rooms can share a pump (one floor heating group): it is switched once per recompute,
        on when any of them needs it (#551). Also during the room's weekly exercise, and for the room's pump overrun after it
        stopped asking (floor heating: the warm water spreads through the floor). Off
        otherwise: a room that is off, paused, without a temperature, or held off because
        every valve is closed.
        """
        hysteresis = float(self.ctl.settings.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS))
        now = self.ctl.clock()
        pumps: dict[str, bool] = {}
        for demand in demands:
            room = self.ctl.rooms.get(demand.room_id)
            if room is None or room.pump is None:
                continue
            with guard(f"The pump of {room.name}"):
                needed = self._needed(room, room.pump, demand, hysteresis, now)
                pumps[room.pump] = pumps.get(room.pump, False) or needed
        self._arm_timer(now)
        for pump, on in pumps.items():
            with guard(f"Pump {pump}"):
                await self.ctl.switches.sync(pump, on)

    def _needed(self, room: Room, pump: str, demand: RoomDemand, hysteresis: float, now: float) -> bool:
        """Whether this room needs its pump running now."""
        state = self.hass.states.get(pump)
        is_on = state is not None and state.state == STATE_ON
        # After a start the pump's own state says whether it was running for heat
        was_for_heat = room.room_id in self._for_heat if room.room_id in self._known else is_on
        self._known.add(room.room_id)
        for_heat = pump_should_run(demand, was_for_heat, hysteresis)
        if for_heat:
            self._for_heat.add(room.room_id)
            self._until.pop(room.room_id, None)
            if is_on:
                self.ctl.exercise.seen_running(pump, dt_util.utcnow())
        else:
            self._for_heat.discard(room.room_id)
            if was_for_heat and room.pump_overrun > 0:
                self._until[room.room_id] = now + room.pump_overrun
        overrun = self._until.get(room.room_id)
        if overrun is not None and (now >= overrun or self._return_cooled(room)):
            self._until.pop(room.room_id)
            overrun = None
        return for_heat or overrun is not None or self.ctl.exercise.room_id == room.room_id

    def _return_cooled(self, room: Room) -> bool:
        """The floor loop's return is back near the room temperature: nothing left to spread.

        Without a return sensor, or while it or the room temperature can't be read, False:
        the overrun minutes decide on their own.
        """
        entity_id = room.config.get(CONF_PUMP_RETURN)
        state = self.hass.states.get(entity_id) if entity_id else None
        value = to_celsius(to_float(state.state), state) if state is not None else None
        if value is None or room.current is None:
            return False
        return value - room.current <= PUMP_RETURN_MARGIN

    def _arm_timer(self, now: float) -> None:
        """Wake up when the next pump overrun ends; the later ones are armed after that one."""
        self.stop()
        ends = min((until for until in self._until.values() if until > now), default=None)
        if ends is not None:
            self._timer = async_call_later(self.hass, ends - now + 1, self._due)

    @callback
    def _due(self, _now: Any) -> None:
        self._timer = None
        self.ctl.request_recompute()

    def stop(self) -> None:
        """Cancel the timer."""
        if self._timer is not None:
            self._timer()
            self._timer = None
