"""Flow from the integration: a PID per room (#82, option B).

With **Flow from the integration** on, every room is a controller of its own:
a PID on the room temperature whose output is the flow temperature the room
needs, in °C. The heat source gets the highest request of the rooms that
drive it and heat now; the TRVs of the other rooms throttle the rest, as
passengers do today. A room that heats along only never sets the flow.

Gains are in real units, the same on every heat source: Kp in °C of flow per
°C below target, Ki in °C of flow per °C·s, Kd in °C of flow per °C/s. The
defaults are the `thermostat.yaml` starting values at its 40 °C limit
(1.75 x 40 = 70, 0.0075 x 40 = 0.3). A room can have its own gains.

Heat only: the integral never goes below 0, does not build up while the
output is at the limit (anti-windup) and starts again from 0 when the room
stops heating (off, paused, away, on target with no demand).

The floor (#355): a request below the boiler's water temperature doesn't make
it fire, so the PID would swing between nothing and the limit. A request
below the floor (the return water temperature and/or a minimum flow, at most
the limit) is sent as 0, and while the room is below target the integral is
lifted so the request starts at the floor instead of climbing from 0 (not
within the 0.05 °C that counts as at target).

How the request reaches the boiler (requirement 5 of #82):

- a `number` (ESPHome `thermostat.yaml`, flow setpoint mode, #202): the
  request in °C, 0 for no demand. The firmware drops it to 0 after 5 minutes
  without a new value (fail safe);
- a `climate` (DIYLess stock firmware, its manual mode climate, #203): heat
  with the request as target, off for no demand;
- an OpenTherm Gateway heat source (#204): `opentherm_gw.set_control_setpoint`,
  0 hands control back to the room thermostat.

The request is sent again every minute, also when it didn't change, so a
firmware that times out keeps getting it. Only `thermostat.yaml` has a fail
safe when Home Assistant stops; for the other two that is up to their firmware.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_FLOW_CONTROL,
    CONF_FLOW_FLOOR_RETURN,
    CONF_FLOW_KD,
    CONF_FLOW_KI,
    CONF_FLOW_KP,
    CONF_FLOW_MAX,
    CONF_FLOW_MIN,
    CONF_FLOW_MODE_SWITCH,
    CONF_FLOW_SETPOINT,
    CONF_HEAT_SOURCE_ENTITY,
    CONF_HEAT_SOURCE_TYPE,
    CONF_LEARN_MAX_CH,
    DEFAULT_FLOW_FLOOR_RETURN,
    DEFAULT_FLOW_KD,
    DEFAULT_FLOW_KI,
    DEFAULT_FLOW_KP,
    DEFAULT_FLOW_MAX,
    DEFAULT_FLOW_MIN,
    HEAT_SOURCE_CLIMATE,
    HEAT_SOURCE_OTGW,
)
from .util import within

if TYPE_CHECKING:
    from .control.room import Room
    from .controller import HeatingController
    from .logic import RoomDemand

_LOGGER = logging.getLogger(__name__)

GAIN_KEYS: Final = {"kp": CONF_FLOW_KP, "ki": CONF_FLOW_KI, "kd": CONF_FLOW_KD}
# Steps the automatic advice rounds to (the settings take any value)
GAIN_STEPS: Final = {"kp": 0.5, "ki": 0.001, "kd": 1.0}
RESEND_S: Final = 55.0  # send again after this long, also unchanged
MAX_DT_S: Final = 120.0  # a longer gap (restart) counts as this long
OTGW_DOMAIN: Final = "opentherm_gw"


@dataclass
class PidState:
    """One room's controller: its integral and what it asked for last."""

    integral: float = 0.0
    last_current: float | None = None
    last_t: float | None = None
    p: float = 0.0
    d: float = 0.0
    output: float = 0.0


def step(
    state: PidState,
    gains: tuple[float, float, float],
    target: float,
    current: float,
    limit: float,
    now: float,
    floor: float = 0.0,
) -> float:
    """One PID step; returns the flow request in °C: 0, or `floor` to `limit`."""
    kp, ki, kd = gains
    floor = min(max(floor, 0.0), limit)
    dt = 0.0 if state.last_t is None else min(max(now - state.last_t, 0.0), MAX_DT_S)
    error = target - current
    p = kp * error
    d = 0.0
    if state.last_current is not None and dt > 0:
        d = -kd * (current - state.last_current) / dt
    integral = max(state.integral + ki * error * dt, 0.0)
    if round(error, 1) > 0 and p + integral + d < floor:
        # Below target but under the floor: start from the floor, not from 0 (#355).
        # Rounded like select_winner: within 0.05 °C the room is at its target (#553)
        integral = floor - p - d
    raw = p + integral + d
    # Anti-windup: at the limit the integral may only shrink
    if raw > limit and integral > state.integral:
        integral = state.integral
        raw = p + integral + d
    out = min(max(raw, 0.0), limit)
    if out < floor:
        out = 0.0  # the boiler wouldn't fire on it: off
    state.integral, state.p, state.d, state.output = integral, p, d, out
    state.last_current, state.last_t = current, now
    return out


def reset(state: PidState) -> None:
    """The room stopped heating: start again from nothing next time."""
    state.integral = state.p = state.d = state.output = 0.0
    state.last_current = state.last_t = None


def _num(value: Any, default: float) -> float:
    try:
        return float(value) if value not in (None, "") else default
    except TypeError, ValueError:
        return default


class FlowControl:
    """The PID per room and the flow request to the heat source."""

    def __init__(self, controller: HeatingController) -> None:
        self.ctl = controller
        self.states: dict[str, PidState] = {}
        self.request = 0.0
        self.driver: str | None = None  # the room whose request is sent
        self.last_floor = 0.0  # the floor of the last update (#355)
        self._sent: tuple[float, float] | None = None  # (value, monotonic time)

    # ------------------------------------------------------------ settings
    @property
    def enabled(self) -> bool:
        s = self.ctl.settings
        return bool(s.get(CONF_FLOW_CONTROL)) and s.get(CONF_HEAT_SOURCE_TYPE) in (
            HEAT_SOURCE_CLIMATE,
            HEAT_SOURCE_OTGW,
        )

    def gains(self, room: Room) -> tuple[float, float, float]:
        s = self.ctl.settings
        system = (
            _num(s.get(CONF_FLOW_KP), DEFAULT_FLOW_KP),
            _num(s.get(CONF_FLOW_KI), DEFAULT_FLOW_KI),
            _num(s.get(CONF_FLOW_KD), DEFAULT_FLOW_KD),
        )
        own = (room.config.get(CONF_FLOW_KP), room.config.get(CONF_FLOW_KI), room.config.get(CONF_FLOW_KD))
        return (_num(own[0], system[0]), _num(own[1], system[1]), _num(own[2], system[2]))

    def set_gain(self, room: Room | None, name: str, value: float) -> bool:
        """Write one of the room's gains where it comes from: its own value, else the system's.

        Used by Apply PID advice automatically (#297). The change is saved
        in the room form or the system settings, so they always show what
        runs, without the reload a saved form normally causes.
        """
        key = GAIN_KEYS[name]
        entry = self.ctl.entry
        hass = self.ctl.hass
        if room is not None and room.config.get(key) is not None:
            if _num(room.config.get(key), -1.0) == value:
                return False
            room.config = {**room.config, key: value}
            self.ctl.skip_reloads += 1
            hass.config_entries.async_update_subentry(entry, entry.subentries[room.room_id], data=room.config)
            return True
        if _num(self.ctl.settings.get(key), -1.0) == value:
            return False
        self.ctl.skip_reloads += 1
        hass.config_entries.async_update_entry(entry, options={**entry.options, key: value})
        return True

    def limit(self) -> float:
        """The flow limit: the Boiler maximum flow temperature entity when it has a value, else the setting."""
        s = self.ctl.settings
        fallback = _num(s.get(CONF_FLOW_MAX), DEFAULT_FLOW_MAX)
        entity_id = s.get(CONF_LEARN_MAX_CH)
        state = self.ctl.hass.states.get(entity_id) if entity_id else None
        value = _num(state.state, 0.0) if state is not None else 0.0
        return value if value > 0 else fallback

    def floor(self) -> float:
        """The lowest useful request (#355): the return water temperature and/or the minimum flow, at most the limit."""
        s = self.ctl.settings
        floor = _num(s.get(CONF_FLOW_MIN), DEFAULT_FLOW_MIN)
        if s.get(CONF_FLOW_FLOOR_RETURN, DEFAULT_FLOW_FLOOR_RETURN):
            entity_id = self.ctl.boiler_entities().get("return_temp")
            state = self.ctl.hass.states.get(entity_id) if entity_id else None
            floor = max(floor, _num(state.state, 0.0) if state is not None else 0.0)
        return min(floor, self.limit())

    # ------------------------------------------------------------- control
    def update(self, demands: list[RoomDemand], now: float | None = None) -> float:
        """Step every room that heats and drives the heat source; the highest request wins.

        On a tie (common when requests are capped at the flow limit) the
        current winner keeps it, so the card shows the room that drives (#342).
        """
        now = time.monotonic() if now is None else now
        limit = self.limit()
        self.last_floor = floor = self.floor()
        best, driver = 0.0, None
        winner = self.ctl.winner.room_id
        for d in demands:
            state = self.states.setdefault(d.room_id, PidState())
            room = self.ctl.rooms.get(d.room_id)
            if room is None or not (d.heating and d.drives) or d.target is None or d.current is None:
                reset(state)
                continue
            out = step(state, self.gains(room), d.target, d.current, limit, now, floor)
            if out > best or (out == best and out > 0 and d.room_id == winner):
                best, driver = out, d.room_id
        for room_id in [r for r in self.states if r not in self.ctl.rooms]:
            del self.states[room_id]
        self.request, self.driver = round(best, 1), driver
        return self.request

    def attributes(self, room: Room) -> dict[str, Any] | None:
        if not self.enabled:
            return None
        state = self.states.get(room.room_id, PidState())
        kp, ki, kd = self.gains(room)
        return {
            "request": round(state.output, 1),
            "p": round(state.p, 2),
            "i": round(state.integral, 2),
            "d": round(state.d, 2),
            "kp": kp,
            "ki": ki,
            "kd": kd,
            "sets_the_flow": self.driver == room.room_id and self.request > 0,
            "floor": round(self.last_floor, 1),
        }

    # ------------------------------------------------------------- sending
    def due(self, value: float, now: float | None = None) -> bool:
        """Send when the value changed or the last send is RESEND_S old."""
        now = time.monotonic() if now is None else now
        return self._sent is None or self._sent[0] != value or now - self._sent[1] >= RESEND_S

    async def async_send(self, force: bool = False) -> None:
        value = self.request
        if not force and not self.due(value):
            return
        self._sent = (value, time.monotonic())
        await self._async_write(value)

    async def _async_write(self, value: float) -> None:
        s = self.ctl.settings
        if s.get(CONF_HEAT_SOURCE_TYPE) == HEAT_SOURCE_OTGW:
            gateway = self.otgw_gateway_id()
            if gateway is None:
                _LOGGER.warning(
                    "Flow from the integration: no OpenTherm Gateway id found for %s", s.get(CONF_HEAT_SOURCE_ENTITY)
                )
                return
            await self._service(OTGW_DOMAIN, "set_control_setpoint", {"gateway_id": gateway, "temperature": value})
            return
        entity_id = s.get(CONF_FLOW_SETPOINT)
        if not entity_id:
            return
        state = self.ctl.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        domain = entity_id.split(".", 1)[0]
        if domain in ("number", "input_number"):
            # With a minimum above 0 a number has no "off": its minimum is the least it takes
            value = within(value, state.attributes.get("min"), state.attributes.get("max"))
            await self._service(domain, "set_value", {ATTR_ENTITY_ID: entity_id, "value": value})
        elif domain == "climate":
            low, high = state.attributes.get("min_temp"), state.attributes.get("max_temp")
            # Below the minimum is no heat: raising it to the minimum would heat
            if value <= 0 or value < within(value, low, None):
                await self._service("climate", "set_hvac_mode", {ATTR_ENTITY_ID: entity_id, "hvac_mode": "off"})
            else:
                await self._service(
                    "climate",
                    "set_temperature",
                    {ATTR_ENTITY_ID: entity_id, "temperature": within(value, None, high), "hvac_mode": "heat"},
                )

    async def _service(self, domain: str, service: str, data: dict[str, Any]) -> None:
        if self.ctl.shadow is not None:
            self.ctl.shadow.record(domain, service, data)  # shadow mode (#282): recorded, not sent
            return
        try:
            await self.ctl.hass.services.async_call(domain, service, data, blocking=False)
        except Exception as err:
            _LOGGER.warning("Flow from the integration: %s.%s failed: %s", domain, service, err)

    def otgw_gateway_id(self) -> str | None:
        """The gateway id of the OpenTherm Gateway the heat source climate belongs to."""
        entity_id = self.ctl.settings.get(CONF_HEAT_SOURCE_ENTITY)
        entry = er.async_get(self.ctl.hass).async_get(entity_id) if entity_id else None
        if entry is None or entry.config_entry_id is None:
            return None
        config = self.ctl.hass.config_entries.async_get_entry(entry.config_entry_id)
        gateway = config.data.get("id") if config is not None else None
        return str(gateway) if gateway else None

    async def async_mode(self, on: bool) -> None:
        """Switch the thermostat between its own PID and the flow setpoint (thermostat.yaml)."""
        switch = self.ctl.settings.get(CONF_FLOW_MODE_SWITCH)
        state = self.ctl.hass.states.get(switch) if switch else None
        if switch and state is not None and state.state != STATE_UNAVAILABLE:
            domain = switch.split(".", 1)[0]
            await self._service(domain, "turn_on" if on else "turn_off", {ATTR_ENTITY_ID: switch})

    async def async_release(self) -> None:
        """The system stops: no demand, and the thermostat back to its own control."""
        if not self.enabled:
            return
        self.request = 0.0
        await self._async_write(0.0)
        await self.async_mode(False)
