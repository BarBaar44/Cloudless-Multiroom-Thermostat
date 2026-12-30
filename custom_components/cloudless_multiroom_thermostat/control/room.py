"""One room: its settings and what is known about it now."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import CALLBACK_TYPE

from ..const import (
    CONF_BUFFER,
    CONF_BYPASS,
    CONF_DRIVES_SOURCE,
    CONF_ECO_TEMP,
    CONF_EMITTER_KW,
    CONF_PUMP,
    CONF_PUMP_OVERRUN,
    CONF_PUMP_RETURN,
    CONF_PUMP_RUN,
    CONF_ROOM_NAME,
    CONF_TAKES_EXCESS,
    CONF_TEMP_SENSOR,
    CONF_TRVS,
    CONF_WARM_TEMP,
    CONF_WINDOWS,
    DEFAULT_BUFFER,
    DEFAULT_DRIVES_SOURCE,
    DEFAULT_ECO_TEMP,
    DEFAULT_WARM_TEMP,
    PRESET_ECO,
    PRESET_WARM,
    PUMP_RETURN_MAX_MIN,
)
from ..util import to_float


@dataclass
class Room:
    """Runtime state of one room. The climate entity restores and owns the base state."""

    room_id: str
    config: dict[str, Any]
    hvac_on: bool = False
    target: float = DEFAULT_WARM_TEMP
    preset: str | None = None
    manual_pause: bool = False
    window_open: bool = False
    current: float | None = None  # what the room is controlled on: the room sensor, or in survival mode the TRVs
    measured: float | None = None  # the room sensor alone; learning and the TRVs' external inputs use this
    lost: bool = False  # the room sensor has had no reading for SENSOR_LOST_AFTER_S (#529)
    _lost_timer: CALLBACK_TYPE | None = field(default=None, repr=False)
    # Preset temperatures from the schedule file, the only place they are
    # kept. None while that file can't be used: then a value the room form
    # handed over and that couldn't be moved yet, else the default.
    preset_temps: dict[str, float | None] | None = None
    _window_timer: CALLBACK_TYPE | None = field(default=None, repr=False)

    @property
    def dead(self) -> bool:
        """No temperature at all: nothing is known about the room, so it is shut down (#529)."""
        return self.lost and self.current is None and not self.bypass

    @property
    def survival(self) -> bool:
        """The room sensor failed: the room holds Eco on its TRVs' temperature (#529)."""
        return self.lost and self.current is not None and not self.bypass

    @property
    def sensor_lost(self) -> str | None:
        """What a failed room sensor means now, for the card: trv, off, open (bypass room) or None."""
        if not self.lost:
            return None
        if self.bypass:
            return "open"
        return "trv" if self.current is not None else "off"

    @property
    def name(self) -> str:
        name: str = self.config[CONF_ROOM_NAME]
        return name

    def _preset_temp(self, preset: str, key: str, default: float) -> float:
        value = None if self.preset_temps is None else self.preset_temps.get(preset)
        if value is not None:
            return float(value)
        return float(self.config.get(key, default))

    @property
    def eco_temp(self) -> float:
        return self._preset_temp(PRESET_ECO, CONF_ECO_TEMP, DEFAULT_ECO_TEMP)

    @property
    def warm_temp(self) -> float:
        return self._preset_temp(PRESET_WARM, CONF_WARM_TEMP, DEFAULT_WARM_TEMP)

    @property
    def buffer(self) -> float:
        return float(self.config.get(CONF_BUFFER, DEFAULT_BUFFER))

    @property
    def drives(self) -> bool:
        """False for a room that heats along but must never run the heat source (a bypass room never does)."""
        return not self.bypass and bool(self.config.get(CONF_DRIVES_SOURCE, DEFAULT_DRIVES_SOURCE))

    @property
    def takes_excess(self) -> bool:
        """Opted in: opens along when a small room alone can't take the boiler's minimum output (#344)."""
        return not self.bypass and bool(self.config.get(CONF_TAKES_EXCESS, False))

    @property
    def emitter_kw(self) -> float | None:
        """What the room's radiators give, in kW; None when not set."""
        return to_float(self.config.get(CONF_EMITTER_KW))

    @property
    def pump(self) -> str | None:
        """The room's pump switch (floor heating, #324), if it has one."""
        return self.config.get(CONF_PUMP) or None

    def devices(self, windows: bool) -> dict[str, Any]:
        """The room's devices for the card (#410, #443): TRVs, temperature sensor, window sensors, floor pump.

        Window sensors only count while the window feature is on. Nothing set: an empty list or None.
        """
        return {
            "trvs": list(self.config.get(CONF_TRVS) or []),
            "sensor": self.config.get(CONF_TEMP_SENSOR) or None,
            "windows": list(self.config.get(CONF_WINDOWS) or []) if windows else [],
            "pump": self.pump,
        }

    @property
    def pump_run(self) -> bool:
        """The pump also runs a few minutes once a week, in the valve exercise slot (#324)."""
        return self.pump is not None and bool(self.config.get(CONF_PUMP_RUN, False))

    @property
    def pump_overrun(self) -> float:
        """Seconds the pump may keep running after the room stopped asking for heat (#324).

        Either the overrun minutes, or with a return temperature sensor (the form takes one
        of the two) until the return has cooled, at most a built-in hour so a sensor stuck
        warm can't run the pump forever.
        """
        if not self.pump:
            return 0.0
        if self.config.get(CONF_PUMP_RETURN):
            return 60.0 * PUMP_RETURN_MAX_MIN
        return 60.0 * float(self.config.get(CONF_PUMP_OVERRUN) or 0)

    def exercised(self, valves: bool) -> list[str]:
        """What a weekly exercise of this room moves: its TRVs (valve exercise on) and its pump (weekly run on)."""
        out = list(self.config.get(CONF_TRVS) or []) if valves and not self.bypass else []
        if self.pump_run:
            out.append(self.pump)
        return out

    @property
    def bypass(self) -> bool:
        """Always open: the TRVs are held fully open whatever the room's state (#188)."""
        return bool(self.config.get(CONF_BYPASS, False))
