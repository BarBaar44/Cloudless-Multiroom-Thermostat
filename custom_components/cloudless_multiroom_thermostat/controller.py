"""The heating engine: one controller per config entry (heating system)."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import timedelta
from types import EllipsisType
from typing import TYPE_CHECKING, Any

from homeassistant.components.climate import (
    ATTR_CURRENT_TEMPERATURE,
    ATTR_HVAC_MODE,
    ATTR_HVAC_MODES,
    ATTR_MAX_TEMP,
    ATTR_MIN_TEMP,
    ATTR_TARGET_TEMP_STEP,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_TEMPERATURE,
    HVACMode,
)
from homeassistant.components.climate import (
    DOMAIN as CLIMATE_DOMAIN,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_HOME,
    STATE_NOT_HOME,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .const import (
    AWAY_ECO,
    AWAY_OFF,
    CONF_AWAY_MODE,
    CONF_BUFFER,
    CONF_BYPASS,
    CONF_CH_SWITCH,
    CONF_DRIVES_SOURCE,
    CONF_ECO_TEMP,
    CONF_EMITTER_KW,
    CONF_EXT_SELECT,
    CONF_EXT_TEMP,
    CONF_FLOW_SETPOINT,
    CONF_HEARTBEAT_MIN,
    CONF_HEAT_SOURCE_ENTITY,
    CONF_HEAT_SOURCE_TYPE,
    CONF_HYSTERESIS,
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_DHW,
    CONF_LEARN_FLAME,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_KD,
    CONF_LEARN_KI,
    CONF_LEARN_KP,
    CONF_LEARN_MAX_CH,
    CONF_LEARN_OUTDOOR,
    CONF_LEARN_RETURN,
    CONF_LEARN_WATER,
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_MODE,
    CONF_OFF_TEMP,
    CONF_PRESENCE,
    CONF_PUMP,
    CONF_PUMP_OVERRUN,
    CONF_PUMP_RETURN,
    CONF_PUMP_RUN,
    CONF_ROOM_NAME,
    CONF_SKIP_UNCHANGED,
    CONF_SOURCE_CONTROL,
    CONF_SOURCE_ROOM_TEMP,
    CONF_STEP,
    CONF_TAKES_EXCESS,
    CONF_TEMP_SENSOR,
    CONF_TRV_BY_HAND,
    CONF_TRVS,
    CONF_VALVE_DELAY_MIN,
    CONF_VALVE_EXERCISE,
    CONF_VALVE_GUARD,
    CONF_WARM_TEMP,
    CONF_WINDOW_CLOSE_DELAY,
    CONF_WINDOW_OPEN_DELAY,
    CONF_WINDOWS,
    DEFAULT_AWAY_MODE,
    DEFAULT_BUFFER,
    DEFAULT_DRIVES_SOURCE,
    DEFAULT_ECO_TEMP,
    DEFAULT_HEARTBEAT_MIN,
    DEFAULT_HYSTERESIS,
    DEFAULT_MAX_TEMP,
    DEFAULT_MIN_TEMP,
    DEFAULT_OFF_TEMP,
    DEFAULT_SKIP_UNCHANGED,
    DEFAULT_STEP,
    DEFAULT_TRV_BY_HAND,
    DEFAULT_VALVE_DELAY_MIN,
    DEFAULT_VALVE_GUARD,
    DEFAULT_WARM_TEMP,
    DEFAULT_WINDOW_CLOSE_DELAY,
    DEFAULT_WINDOW_OPEN_DELAY,
    DOMAIN,
    HEAT_SOURCE_CLIMATE,
    HEAT_SOURCE_SWITCH,
    MODE_SHADOW,
    PAUSE_AWAY,
    PAUSE_MANUAL,
    PAUSE_WINDOW,
    PRESET_ECO,
    PRESET_WARM,
    PUMP_RETURN_MARGIN,
    PUMP_RETURN_MAX_MIN,
    RECOMPUTE_COOLDOWN_S,
    REMOTE_TEMP_MIN_INTERVAL_S,
    REMOTE_TEMP_RELEASE,
    SENSOR_LOST_AFTER_S,
    SUBENTRY_ROOM,
    WINNER_OFF,
    WRITE_GRACE_S,
    signal_update,
)
from .exercise import OPEN_FOR, QUIET_BEFORE_CHANGE, ValveExercise, due, quiet_hour
from .external_temp import ExternalTemperatureWriter
from .features import FEATURE_PRESENCE, FEATURE_WINDOWS, feature_on
from .logic import (
    ExcessPlan,
    ExcessRoom,
    RoomDemand,
    Winner,
    clamp,
    excess_plan,
    local_option,
    pump_should_run,
    remote_option,
    round_to_step,
    select_winner,
    switch_should_run,
    trv_target,
)
from .missing import CHECK_EVERY, update_repairs
from .trv_check import CLAMPED, PERSON, TrvChecks
from .util import UnavailableLog, within
from .valves import POSITION_ATTRS, ValveGuard, trv_closed

if TYPE_CHECKING:
    from .schedule_store import ScheduleStore

_LOGGER = logging.getLogger(__name__)

EXCESS_MAX_WAIT_MIN = 30  # a small room waits at most this long for opted-in rooms (#344)
EXCESS_MAX_DELTA = 1.0  # and not once it is this many degrees below its target

# Switches a stopped system may have left on, per config entry (#552)
LEFT_SWITCHES: HassKey[dict[str, set[str]]] = HassKey(f"{DOMAIN}_left_switches")

_BAD_STATES = (None, STATE_UNAVAILABLE, STATE_UNKNOWN, "")


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except TypeError, ValueError:
        return None


def _number_value(state: Any, value: float) -> float:
    """A value rounded to a number entity's step and kept within its limits."""
    attrs = state.attributes
    return clamp(round_to_step(value, _float(attrs.get("step"))), _float(attrs.get("min")), _float(attrs.get("max")))


def _clock() -> float:
    """Monotonic seconds for the write limits."""
    return time.monotonic()


def remote_issue_id(entry_id: str) -> str:
    """Repairs issue: the thermostat is not on the remote room temperature."""
    return f"remote_control_off_{entry_id}"


async def async_switch_off(hass: HomeAssistant, entity_ids: set[str]) -> None:
    """Turn these switches off; one that fails is logged and doesn't keep the others on."""
    for entity_id in sorted(entity_ids):
        try:
            await hass.services.async_call("homeassistant", SERVICE_TURN_OFF, {ATTR_ENTITY_ID: entity_id})
        except Exception as err:
            _LOGGER.warning("Turning off %s failed: %s", entity_id, str(err) or type(err).__name__)


async def async_release_left_switches(hass: HomeAssistant, entry_id: str, keep: set[str] | None = None) -> None:
    """Turn off the switches the last run of this system left on, except the ones in keep."""
    left = hass.data.get(LEFT_SWITCHES, {}).pop(entry_id, set())
    await async_switch_off(hass, left - (keep or set()))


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
        return self.config[CONF_ROOM_NAME]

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
        return _float(self.config.get(CONF_EMITTER_KW))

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


def _below_target(demands: list[RoomDemand]) -> bool:
    """A room that drives the heat source is still below its target, however little."""
    return any(
        d.heating and d.drives and d.target is not None and d.current is not None and d.current < d.target
        for d in demands
    )


class HeatingController:
    """Owns rooms, listens to sensors and drives TRVs and the heat source."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.rooms: dict[str, Room] = {}
        self.winner = Winner(None, WINNER_OFF, self.off_temp, None, 0.0)
        self.excess = ExcessPlan()  # opted-in rooms taking excess heat, or the small winner waiting (#344)
        self.excess_waiting_room: str | None = None  # the room held back by it
        self._excess_wait_since: float | None = None
        self.presence_home = True  # what the presence entity says
        self._was_home = True  # effective, guest mode included: away starts when it turns False
        self.learning: Any = None  # LearningRunner when enabled in options
        # Saves that must not reload the system (gains written by the PID advice, #297)
        self.skip_reloads = 0
        self.diyless: Any = None  # DiylessTelemetry when its learning option is on
        self.schedules: ScheduleStore | None = None  # loaded in async_setup_entry
        from .scheduler import Scheduler

        self.scheduler = Scheduler(hass, self)
        from .flow import FlowControl

        self.flow = FlowControl(self)
        from .shadow import Shadow

        # Shadow mode (#282): the full logic runs, every write is recorded instead of sent
        self.shadow: Shadow | None = Shadow(self) if self.settings.get(CONF_MODE) == MODE_SHADOW else None
        self._demands: list[RoomDemand] = []
        self.system_device_id: str | None = None  # set in async_setup_entry
        self._unsubs: list[CALLBACK_TYPE] = []
        self._sent: dict[str, tuple[Any, float]] = {}
        self._external = ExternalTemperatureWriter(self, self._external_value, lambda: _clock())
        self._started = False
        self._stopping = False  # no recompute scheduled after the debouncer is cancelled
        self._warned_selects: set[str] = set()
        self._unavailable = UnavailableLog(_LOGGER)
        self._inputs: dict[str, str] = {}  # entity -> what it is, for the unavailable log
        self._remote_sent_at = float("-inf")
        self._remote_timer: CALLBACK_TYPE | None = None
        self._remote_last: float | None = None
        self._remote_repeat = False  # send the next value even if it looks unchanged (#555)
        self.trv_checks = TrvChecks()
        self.valve_guard = ValveGuard()
        self._valve_timer: CALLBACK_TYPE | None = None
        self._excess_timer: CALLBACK_TYPE | None = None
        self.exercise = ValveExercise(hass, entry.entry_id)
        self._exercise_timer: CALLBACK_TYPE | None = None
        self._pump_for_heat: set[str] = set()  # rooms whose pump runs for heat (#324)
        self._pump_known: set[str] = set()
        self._pump_until: dict[str, float] = {}  # room -> end of its pump overrun, clock seconds
        self._pump_timer: CALLBACK_TYPE | None = None
        self._debouncer = Debouncer(
            hass,
            _LOGGER,
            cooldown=RECOMPUTE_COOLDOWN_S,
            immediate=False,
            function=self._async_apply,
        )
        for sub_id, sub in entry.subentries.items():
            if sub.subentry_type == SUBENTRY_ROOM:
                self.rooms[sub_id] = Room(sub_id, dict(sub.data))

    # ---------------------------------------------------------------- config
    @property
    def settings(self) -> dict[str, Any]:
        return {**self.entry.data, **self.entry.options}

    def feature(self, key: str) -> bool:
        """Whether a feature on the Features page is on."""
        return feature_on(self.settings, (room.config for room in self.rooms.values()), key)

    @property
    def present(self) -> bool:
        """Somebody is home: the presence entity, or guest mode."""
        if not self.feature(FEATURE_PRESENCE):
            return True
        return self.presence_home or self.scheduler.guest_active()

    @callback
    def check_home(self) -> None:
        """Away starts when nobody is home any more, guest mode included: overrides go then."""
        home = self.present
        if home != self._was_home:
            self._was_home = home
            if not home:
                self.scheduler.drop_overrides_for_away()

    @property
    def off_temp(self) -> float:
        return float(self.settings.get(CONF_OFF_TEMP, DEFAULT_OFF_TEMP))

    @property
    def away_mode(self) -> str:
        return self.settings.get(CONF_AWAY_MODE, DEFAULT_AWAY_MODE)

    # ---------------------------------------------------------- room effect
    def pause_reason(self, room: Room) -> str | None:
        """Why a room that the user set to heat is held off, if it is."""
        if not room.hvac_on:
            return None
        if room.window_open:
            return PAUSE_WINDOW
        if room.manual_pause:
            return PAUSE_MANUAL
        if not self.present and self.away_mode == AWAY_OFF and not self.scheduler.keeps_when_away(room):
            return PAUSE_AWAY
        return None

    def preset_off(self, room: Room) -> bool:
        """The room is on heat, but its preset means Off: it holds the off temperature and asks for no heat.

        A switch point to Off, Off chosen by hand, or a preset this room marks not used. Like a room
        switched off, so the CH switch can go off and a night can start. Below the off temperature
        it heats again, to the off temperature: frost protection.
        """
        if room.survival:
            return False  # the schedule is not followed without the room sensor (#529)
        if room.preset is None or not self.scheduler.preset_is_off(room, room.preset):
            return False
        # Rounded like select_winner, so a room 0.01 below doesn't call for heat nobody gives
        return room.current is None or round(self.off_temp - room.current, 1) <= 0

    def is_heating(self, room: Room) -> bool:
        return room.hvac_on and not room.dead and self.pause_reason(room) is None and not self.preset_off(room)

    def effective_target(self, room: Room) -> float:
        if not self.is_heating(room):
            return self.off_temp
        if room.survival:
            return room.eco_temp
        if not self.present and self.away_mode == AWAY_ECO and not self.scheduler.keeps_when_away(room):
            return min(room.target, room.eco_temp)
        return room.target

    def area_label(self, room: Room) -> str:
        """Area the user put the room's device in, else the room name (legacy sensor, card)."""
        device = dr.async_get(self.hass).async_get_device_by_identifier((DOMAIN, room.room_id), self.entry.entry_id)
        if device is not None and device.area_id:
            area = ar.async_get(self.hass).async_get_area(device.area_id)
            if area:
                return area.name
        return room.name

    def source_running(self) -> bool:
        """Whether the heat source runs for a room, at target too while its flow PID asks (#544)."""
        if self.settings.get(CONF_HEAT_SOURCE_TYPE) == HEAT_SOURCE_SWITCH:
            state = self.hass.states.get(self.settings.get(CONF_HEAT_SOURCE_ENTITY, ""))
            return state is not None and state.state == STATE_ON
        return self.driving_room_id is not None

    def holds_buffer(self, room_id: str) -> bool:
        """The room's TRVs hold the target plus the overshoot buffer: they stay open for the heat.

        The winner, and the room that sets the flow: at target there is no winner, but its
        flow PID keeps asking, so its valves must not close (#544).
        """
        return room_id in (self.winner.room_id, self.driving_room_id)

    @property
    def driving_room_id(self) -> str | None:
        """The room whose request the heat source follows: with Flow from the integration
        the room that sets the flow, else the winner (#342)."""
        if self.flow.enabled and self.flow.driver is not None and self.flow.request > 0:
            return self.flow.driver
        return self.winner.room_id

    def boiler_entities(self) -> dict[str, str]:
        """The boiler entities the integration knows, for the card's Boiler view (#343) and the overview card (#411).

        From the learning page (an empty field falls back to the DIYLess telemetry)
        and the flow setpoint of Flow from the integration. A climate flow setpoint
        (DIYLess manual) has no number to draw: the requested flow sensor stands in.
        """

        def learned(key: str) -> str | None:
            if self.learning is not None:
                return self.learning._entity(key)
            return self.settings.get(key) or None

        setpoint = self.settings.get(CONF_FLOW_SETPOINT) or None
        if setpoint is not None and setpoint.split(".")[0] not in ("number", "sensor", "input_number"):
            setpoint = None
        found = {
            "flow_temp": learned(CONF_LEARN_WATER),
            "return_temp": learned(CONF_LEARN_RETURN),
            "flow_setpoint": setpoint or learned(CONF_LEARN_FLOW_REQUEST),
            # The overview card (#411) also runs without a card configuration
            "boiler": learned(CONF_LEARN_CH_ACTIVE),
            "hot_water": learned(CONF_LEARN_DHW),
            "flame": learned(CONF_LEARN_FLAME),
            "flow_limit": learned(CONF_LEARN_MAX_CH),
            "outdoor": learned(CONF_LEARN_OUTDOOR),
            # The boiler thermostat's PID, for the settings behind Boiler PID on that card
            "kp": learned(CONF_LEARN_KP),
            "ki": learned(CONF_LEARN_KI),
            "kd": learned(CONF_LEARN_KD),
        }
        return {key: str(entity_id) for key, entity_id in found.items() if entity_id}

    def heat_source(self) -> dict[str, str | None]:
        """The heat source's type and entity, for the overview card (#411)."""
        return {
            "type": self.settings.get(CONF_HEAT_SOURCE_TYPE),
            "entity": self.settings.get(CONF_HEAT_SOURCE_ENTITY),
        }

    def role(self, room: Room) -> str:
        """Role in the two-tier model, for the card and hvac_action."""
        if not room.hvac_on or room.dead or self.preset_off(room):
            return "off"
        if self.pause_reason(room):
            return "paused"
        if self.driving_room_id == room.room_id:
            return "winner"
        target = self.effective_target(room)
        # Rounded like select_winner, so a room 0.01 below target doesn't call for heat nobody gives
        if room.current is not None and round(target - room.current, 1) > 0:
            if self.source_running():
                return "passenger"
            return "calls_for_heat" if room.drives else "waiting"
        return "reached"

    def legacy_json(self) -> str:
        area = WINNER_OFF
        if self.winner.room_id and self.winner.room_id in self.rooms:
            area = self.area_label(self.rooms[self.winner.room_id])
        return json.dumps(
            {
                "area": area,
                "target": self.winner.target,
                "curr": self.winner.current,
                "delta": self.winner.delta,
            }
        )

    # ------------------------------------------------------- room mutators
    @callback
    def set_room_state(
        self,
        room_id: str,
        *,
        hvac_on: bool | None = None,
        target: float | None = None,
        preset: str | EllipsisType | None = ...,
        manual_pause: bool | None = None,
    ) -> None:
        room = self.rooms[room_id]
        if hvac_on is not None:
            room.hvac_on = hvac_on
        if target is not None:
            room.target = target
        if preset is not ...:
            room.preset = preset
        if manual_pause is not None:
            room.manual_pause = manual_pause
        self.request_recompute()

    @callback
    def request_recompute(self) -> None:
        if self._started and not self._stopping:
            self._debouncer.async_schedule_call()
        self._notify()

    @callback
    def _notify(self) -> None:
        async_dispatcher_send(self.hass, signal_update(self.entry.entry_id))

    # -------------------------------------------------------------- startup
    async def async_start(self) -> None:
        watched: dict[str, Callable[[Event[EventStateChangedData]], None]] = {}
        for room in self.rooms.values():
            cfg = room.config
            sensor = cfg[CONF_TEMP_SENSOR]
            self._inputs[sensor] = f"{room.name} temperature sensor"
            self._read_temperature(room)
            self._unsubs.append(
                async_track_state_change_event(self.hass, [sensor], self._make_temp_listener(room.room_id))
            )
            windows = (cfg.get(CONF_WINDOWS) or []) if self.feature(FEATURE_WINDOWS) else []
            if windows:
                room.window_open = self._windows_open(room)
                self._unsubs.append(
                    async_track_state_change_event(self.hass, windows, self._make_window_listener(room.room_id))
                )
            for trv in cfg.get(CONF_TRVS) or []:
                self._inputs[trv] = f"{room.name} TRV"
                watched[trv] = self._make_trv_listener(room.room_id)
            self._watch_pump(room, watched)
            for number in cfg.get(CONF_EXT_TEMP) or []:
                watched[number] = self._make_ext_listener(room.room_id)
            for select in cfg.get(CONF_EXT_SELECT) or []:
                watched[select] = self._make_select_listener(room.room_id)

        presence = self.settings.get(CONF_PRESENCE) if self.feature(FEATURE_PRESENCE) else None
        if presence:
            self.presence_home = self._read_presence()
            self._was_home = self.present
            watched[presence] = self._on_presence_change
        self._watch_heat_source(watched)

        for entity_id, listener in watched.items():
            self._unsubs.append(async_track_state_change_event(self.hass, [entity_id], listener))

        minutes = int(self.settings.get(CONF_HEARTBEAT_MIN, DEFAULT_HEARTBEAT_MIN))
        self._unsubs.append(
            async_track_time_interval(self.hass, self._async_heartbeat, timedelta(minutes=max(minutes, 5)))
        )
        if self.shadow is not None:
            await self.shadow.async_start()
        self._unsubs.append(async_at_started(self.hass, self._async_on_started))
        self._unsubs.append(async_track_time_interval(self.hass, self._check_missing, CHECK_EVERY))
        if self.flow.enabled:
            # The PID per room steps every minute and the request is sent again (fail safes)
            self._unsubs.append(async_track_time_interval(self.hass, self._async_flow_tick, timedelta(minutes=1)))
        self.scheduler.async_start()

    def _watch_pump(self, room: Room, watched: dict[str, Callable[[Event[EventStateChangedData]], None]]) -> None:
        """A room's pump switch and its return temperature (#324)."""
        if not room.pump:
            return
        self._inputs[room.pump] = f"{room.name} pump"
        watched[room.pump] = self._on_device_change
        if ret := room.config.get(CONF_PUMP_RETURN):
            self._inputs[ret] = f"{room.name} pump return temperature"
            watched[ret] = self._on_device_change

    def _watch_heat_source(self, watched: dict[str, Callable[[Event[EventStateChangedData]], None]]) -> None:
        for key, what in ((CONF_HEAT_SOURCE_ENTITY, "Heat source"), (CONF_CH_SWITCH, "Central heating switch")):
            if self.settings.get(key):
                self._inputs.setdefault(self.settings[key], what)
                watched.setdefault(self.settings[key], self._on_device_change)
        control = self.remote_control_entity
        if control:
            watched[control] = self._on_remote_control_change
        # Not in shadow mode: the input never follows what is only logged
        if (temp := self.remote_temp_entity) and self.shadow is None:
            watched[temp] = self._on_remote_temp_change

    async def _async_on_started(self, _hass: HomeAssistant) -> None:
        self._started = True
        for entity_id, what in self._inputs.items():
            self._unavailable.check(what, entity_id, self.hass.states.get(entity_id))
        if self.flow.enabled:
            await self.flow.async_mode(True)
        self._update_remote_repair()
        self._check_missing()
        # Left on by the run before a reload, and no longer this system's: a pump taken out of
        # a room, another relay, or everything when it went to shadow mode (#552)
        await async_release_left_switches(self.hass, self.entry.entry_id, keep=self.held_switches())
        for room in self.rooms.values():
            self._push_external(room, force=True)
            self._enforce_external_sensor(room)
        await self._async_apply()

    def held_switches(self) -> set[str]:
        """The switches this system turns on and off: CH switch, relay and room pumps. None in shadow mode."""
        if self.shadow is not None:
            return set()
        held = {room.pump for room in self.rooms.values() if room.pump}
        if ch_switch := self.settings.get(CONF_CH_SWITCH):
            held.add(ch_switch)
        relay = self.settings.get(CONF_HEAT_SOURCE_TYPE) == HEAT_SOURCE_SWITCH
        if relay and (source := self.settings.get(CONF_HEAT_SOURCE_ENTITY)):
            held.add(source)
        return held

    async def _release_switches(self) -> None:
        """Turn the switches off when the system stops for good (#552).

        A reload (a settings change) or a removal can't be told apart here, and a reload must
        not stop the boiler: the switches are noted for async_release_left_switches, which
        the next start or the removal calls.
        """
        if self.entry.disabled_by is not None:
            await async_switch_off(self.hass, self.held_switches())
        else:
            left = self.hass.data.setdefault(LEFT_SWITCHES, {})
            left.setdefault(self.entry.entry_id, set()).update(self.held_switches())

    async def async_stop(self) -> None:
        self._stopping = True
        self.scheduler.async_stop()
        self._external.stop()
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for room in self.rooms.values():
            if room._window_timer:
                room._window_timer()
                room._window_timer = None
            self._cancel_lost_timer(room)
        self._debouncer.async_cancel()
        self._arm_valve_timer(None)
        self._arm_excess_timer(None)
        if self._exercise_timer is not None:
            self._exercise_timer()
            self._exercise_timer = None
        if self._pump_timer is not None:
            self._pump_timer()
            self._pump_timer = None
        await self.exercise.async_flush()
        if self._remote_timer:
            self._remote_timer()
            self._remote_timer = None
        await self._release_remote_temperature()
        await self.flow.async_release()
        await self._release_switches()
        if self.shadow is not None:
            await self.shadow.async_stop()

    # ------------------------------------------------------------ listeners
    def _make_temp_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(event: Event[EventStateChangedData]) -> None:
            self._check_input(event)
            room = self.rooms[room_id]
            self._read_temperature(room)
            if self._started:
                self._push_external(room, force=False)
                self._enforce_external_sensor(room)
            self.request_recompute()

        return _listener

    def _make_trv_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(event: Event[EventStateChangedData]) -> None:
            self._check_input(event)
            new = event.data["new_state"]
            if new is not None and new.state not in _BAD_STATES:
                self._trv_report(self.rooms[room_id], new.entity_id, new.attributes)
            self._read_temperature(self.rooms[room_id])  # survival mode runs on the TRVs' temperature
            self.request_recompute()

        return _listener

    def _trv_report(self, room: Room, entity_id: str, attrs: Any) -> None:
        """Sort what a TRV reports: an answer to a send, a clamp, or a person's change."""
        for key in POSITION_ATTRS:
            if key in attrs:
                self.exercise.seen_open(entity_id, attrs.get(key), dt_util.utcnow())
                break
        if self.shadow is not None:
            return  # the current heating sets the TRVs: no checks, no changes by hand
        value = _float(attrs.get(ATTR_TEMPERATURE))
        found = self.trv_checks.report(entity_id, value, _float(attrs.get(ATTR_TARGET_TEMP_STEP)), _clock())
        if found == CLAMPED:
            _LOGGER.warning(
                "%s: %s holds %s instead of what was sent; its own limit, not resent", room.name, entity_id, value
            )
        elif (
            not room.bypass
            and not room.lost
            and found == PERSON
            and value is not None
            and self._started
            and room.config.get(CONF_TRV_BY_HAND, DEFAULT_TRV_BY_HAND)
        ):
            self.hass.async_create_task(self._async_trv_by_hand(room, entity_id, value))

    async def _async_trv_by_hand(self, room: Room, entity_id: str, value: float) -> None:
        """A target set on the TRV itself is a change by hand on its room, like one from the card."""
        if self.holds_buffer(room.room_id):
            value -= room.buffer  # these TRVs hold the target plus the buffer
        step = float(room.config.get(CONF_STEP, DEFAULT_STEP)) or DEFAULT_STEP
        low = float(room.config.get(CONF_MIN_TEMP, DEFAULT_MIN_TEMP))
        high = float(room.config.get(CONF_MAX_TEMP, DEFAULT_MAX_TEMP))
        target = clamp(round_to_step(value, step), low, high)
        _LOGGER.info("%s: %s set to %s on the TRV, a change by hand to %s", room.name, entity_id, value, target)
        try:
            await self.scheduler.async_request_target(room, target)
        except ServiceValidationError as err:
            _LOGGER.info(
                "%s: the change on %s can't be taken over (%s); the TRV gets the room's target back",
                room.name,
                entity_id,
                err,
            )
            self.request_recompute()

    def _make_ext_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(event: Event[EventStateChangedData]) -> None:
            old = event.data["old_state"]
            # Only re-push when an input comes back, never fight normal updates
            if self._started and (old is None or old.state in _BAD_STATES):
                self._push_external(self.rooms[room_id], force=False)

        return _listener

    def _make_select_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(_event: Event[EventStateChangedData]) -> None:
            # A button press, re-pair or factory reset can put the TRV back on its own sensor
            if self._started:
                self._enforce_external_sensor(self.rooms[room_id])
            self._notify()

        return _listener

    def _make_window_listener(self, room_id: str) -> Callable[[Event[EventStateChangedData]], None]:
        @callback
        def _listener(_event: Event[EventStateChangedData]) -> None:
            room = self.rooms[room_id]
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
                self.request_recompute()

            room._window_timer = async_call_later(self.hass, float(delay), _commit)

        return _listener

    @callback
    def _on_presence_change(self, _event: Event[EventStateChangedData]) -> None:
        present = self._read_presence()
        if present != self.presence_home:
            self.presence_home = present
            _LOGGER.debug("Presence: %s", "home" if present else "away")
            self.check_home()
            self.request_recompute()

    @callback
    def _on_device_change(self, event: Event[EventStateChangedData]) -> None:
        self._check_input(event)
        self.request_recompute()

    def _check_input(self, event: Event[EventStateChangedData]) -> None:
        """Log an input that goes unavailable or comes back (quality scale: log-when-unavailable).

        Before Home Assistant has started, entities still come up one by one;
        _async_on_started checks them all once it has.
        """
        entity_id = event.data["entity_id"]
        if self._started and entity_id in self._inputs:
            self._unavailable.check(self._inputs[entity_id], entity_id, event.data["new_state"])

    @callback
    def _on_remote_control_change(self, _event: Event[EventStateChangedData]) -> None:
        self._update_remote_repair()
        self._notify()

    @callback
    def _on_remote_temp_change(self, event: Event[EventStateChangedData]) -> None:
        """The input lost what was sent, for example after EMS-ESP restarted: send it again."""
        old, new = event.data["old_state"], event.data["new_state"]
        if new is None or (old is not None and old.state == new.state):
            return
        if _float(new.state) != self._remote_last:
            self._remote_repeat = True
            self.request_recompute()

    @callback
    def _check_missing(self, _now: Any = None) -> None:
        """What's missing (#311): repairs for missing learning inputs and quiet sensors and TRVs."""
        update_repairs(self, dt_util.utcnow())

    async def _async_heartbeat(self, _now: Any) -> None:
        for room in self.rooms.values():
            self._push_external(room, force=True)
            self._enforce_external_sensor(room)
        self.trv_checks.retry_failed()
        self._remote_repeat = True
        force = not self.settings.get(CONF_SKIP_UNCHANGED, DEFAULT_SKIP_UNCHANGED)
        await self._async_apply(force=force)

    # -------------------------------------------------------------- readers
    def _read_temperature(self, room: Room) -> None:
        state = self.hass.states.get(room.config[CONF_TEMP_SENSOR])
        room.measured = _float(state.state) if state else None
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
            value = _float(state.attributes.get(ATTR_CURRENT_TEMPERATURE))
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
            self._enforce_external_sensor(room)
            self._read_temperature(room)
            _LOGGER.warning(
                "%s: no room sensor reading, %s",
                room.name,
                "holding Eco on the TRV temperature" if room.current is not None else "and no TRV temperature",
            )
            self.request_recompute()

        room._lost_timer = async_call_later(self.hass, SENSOR_LOST_AFTER_S, _due)

    def _windows_open(self, room: Room) -> bool:
        for entity_id in room.config.get(CONF_WINDOWS) or []:
            state = self.hass.states.get(entity_id)
            if state is not None and state.state == STATE_ON:
                return True
        return False

    def _read_presence(self) -> bool:
        entity_id = self.settings.get(CONF_PRESENCE)
        if not entity_id:
            return True
        state = self.hass.states.get(entity_id)
        if state is None or state.state in _BAD_STATES:
            return True  # unknown presence keeps the house warm
        if state.state in (STATE_ON, STATE_HOME):
            return True
        if state.state in (STATE_OFF, STATE_NOT_HOME):
            return False
        if entity_id.startswith("zone."):
            return (_float(state.state) or 0) > 0
        # person/device_tracker in another zone counts as away
        return False

    # -------------------------------------------------------------- writers
    def _in_flight(self, entity_id: str, value: Any) -> bool:
        sent = self._sent.get(entity_id)
        return sent is not None and sent[0] == value and time.monotonic() - sent[1] < WRITE_GRACE_S

    async def _call(self, domain: str, service: str, data: dict[str, Any], key: str | None = None) -> None:
        """Issue a write; key tracks it in flight apart from other writes to the entity.

        In shadow mode nothing is sent: the write is recorded for the shadow report.
        """
        if self.shadow is not None:
            self.shadow.record(domain, service, data, key)
            return
        entity_id = data[ATTR_ENTITY_ID]
        value = data.get(ATTR_TEMPERATURE, data.get("value", data.get("option", service)))
        self._sent[key or entity_id] = (value, time.monotonic())
        # External temperature inputs are waited for: the next write depends on it, and a
        # failure is logged here instead of as an error by Home Assistant. The time limit
        # keeps a call that never returns from blocking the input for good.
        try:
            async with asyncio.timeout(WRITE_GRACE_S):
                await self.hass.services.async_call(domain, service, data, blocking=self._external.owns(entity_id))
        except Exception as err:
            _LOGGER.warning("Writing %s to %s failed: %s", value, entity_id, str(err) or type(err).__name__)

    def _push_external(self, room: Room, *, force: bool) -> None:
        """Send the room temperature to every TRV external temperature input."""
        for entity_id in room.config.get(CONF_EXT_TEMP) or []:
            self._external.push(room, entity_id, force=force)

    def _external_value(self, room: Room, entity_id: str) -> tuple[float, bool] | None:
        """What an input should get, and whether it holds that already."""
        state = self.hass.states.get(entity_id)
        # "unknown" is a fresh input without a value yet: it needs its first write
        if room.measured is None or state is None or state.state == STATE_UNAVAILABLE:
            return None
        value = _number_value(state, room.measured)
        return value, _float(state.state) == value

    def external_sensor_ignored(self, room: Room) -> list[tuple[str, str]]:
        """TRV sensor selects not on the option they should be on.

        The remote option while the room sensor works, the TRV's own sensor once it failed.

        Returns (select, remote option) pairs. A select that is unavailable, or
        whose options don't show which one is remote, is never reported.
        """
        if room.measured is None and not room.lost:
            return []
        pick = local_option if room.lost else remote_option
        ignored: list[tuple[str, str]] = []
        for entity_id in room.config.get(CONF_EXT_SELECT) or []:
            state = self.hass.states.get(entity_id)
            if state is None or state.state == STATE_UNAVAILABLE:
                continue
            remote = pick(state.attributes.get("options"))
            if remote is None:
                if entity_id not in self._warned_selects:
                    self._warned_selects.add(entity_id)
                    _LOGGER.warning(
                        "%s: none of its options %s is clearly the %s sensor; left alone",
                        entity_id,
                        state.attributes.get("options"),
                        "own" if room.lost else "external",
                    )
                continue
            if state.state != remote:
                ignored.append((entity_id, remote))
        return ignored

    def _enforce_external_sensor(self, room: Room) -> None:
        """Put each configured TRV sensor select on its remote option.

        Once the room sensor failed, on its own sensor instead: survival mode reads that.
        """
        for entity_id, remote in self.external_sensor_ignored(room):
            key = f"{entity_id}#select"
            if self._in_flight(key, remote):
                continue
            state = self.hass.states.get(entity_id)
            _LOGGER.info(
                "%s: %s is on %s, selecting %s",
                room.name,
                entity_id,
                state.state if state else None,
                remote,
            )
            self.hass.async_create_task(
                self._call(
                    "select",
                    "select_option",
                    {ATTR_ENTITY_ID: entity_id, "option": remote},
                    key=key,
                )
            )

    async def _async_apply(self, force: bool = False) -> None:
        """Recompute the winner and bring TRVs and the heat source in line."""
        demands = [
            RoomDemand(
                room.room_id,
                room.name,
                self.is_heating(room),
                self.effective_target(room),
                room.current,
                room.drives,
            )
            for room in self.rooms.values()
        ]
        self.winner = select_winner(demands, self.off_temp, self.winner.current)
        self.excess = self._excess_plan()
        self.excess_waiting_room = self.winner.room_id if self.excess.waiting else None
        if self.excess.waiting:
            # A small room alone would make the boiler fire below its minimum: it waits (#344)
            demands = [replace(d, heating=False) if d.room_id == self.winner.room_id else d for d in demands]
            self.winner = select_winner(demands, self.off_temp, self.winner.current)
        if self._valves_closed(demands):
            # Every valve closed for too long: no heat request into a closed circuit (#186)
            demands = [replace(d, heating=False) for d in demands]
            self.winner = Winner(None, WINNER_OFF, self.off_temp, self.winner.current, 0.0)
        source_demands, cut = self._source_demands(demands)
        self._exercise_step()
        _LOGGER.debug("Recompute: winner %s target %s", self.winner.name, self.winner.target)

        for room in self.rooms.values():
            target = self.effective_target(room)
            if room.room_id in self.excess.takers:
                target = max(target, room.warm_temp)  # the valves open for the boiler's excess heat
            buffered = self.holds_buffer(room.room_id)
            for trv in room.config.get(CONF_TRVS) or []:
                if room.bypass:
                    await self._sync_bypass(trv, force)
                elif self.exercise.room_id == room.room_id:
                    await self._sync_open(trv, force)
                elif room.dead:
                    await self._sync_shut(trv, force)
                else:
                    await self._sync_trv(trv, target, buffered, room.buffer, force)

        await self._sync_pumps(demands)
        await self._sync_heat_source(source_demands, force, cut)
        if self.flow.enabled:
            await self.flow.async_send(force)
        self._update_trv_repair()
        self._sync_remote_temperature(force)
        self._notify()

    def _source_demands(self, demands: list[RoomDemand]) -> tuple[list[RoomDemand], float]:
        """What the heat source is asked for, and by how much it was lowered; steps the flow PIDs on it.

        A top-up stopped early by its predicted coast gives the heat source a lower target,
        the TRVs keep the room's own (#164). The flow is worked out before the TRVs, so the
        room that sets it keeps its valves open (#544).
        """
        cut = self.early_stop(self.winner.room_id)
        if cut:
            demands = [
                replace(d, target=d.target - cut) if d.room_id == self.winner.room_id and d.target is not None else d
                for d in demands
            ]
        if self.flow.enabled:
            self._demands = demands
            self.flow.update(demands)
        return demands, cut

    # --------------------------------------------- excess heat (#344)
    def boiler_min_power(self) -> float | None:
        """The boiler's minimum output in kW as learned or set on the learning page; None while unknown."""
        if self.learning is None:
            return None
        return _float(self.learning.values.get("boiler_min_power", (None, {}))[0])

    def _excess_plan(self) -> ExcessPlan:
        """Which opted-in rooms take the excess heat, or that the small winner waits; empty when nothing applies."""
        if not any(room.takes_excess for room in self.rooms.values()) or self.winner.room_id is None:
            self._excess_wait_since = None
            self._arm_excess_timer(None)
            return ExcessPlan()
        rooms = [
            ExcessRoom(
                room.room_id,
                self.is_heating(room),
                room.drives,
                self.effective_target(room),
                room.warm_temp,
                room.current,
                room.emitter_kw,
                room.takes_excess and not room.lost,
            )
            for room in self.rooms.values()
        ]
        plan = excess_plan(self.winner.room_id, rooms, self.boiler_min_power())
        if not plan.waiting:
            self._excess_wait_since = None
            self._arm_excess_timer(None)
            return plan
        now = _clock()
        if self._excess_wait_since is None:
            self._excess_wait_since = now
            self._arm_excess_timer(60.0 * EXCESS_MAX_WAIT_MIN)  # the wait ends by itself, whatever the sensors do
        if now - self._excess_wait_since >= 60.0 * EXCESS_MAX_WAIT_MIN or self.winner.delta >= EXCESS_MAX_DELTA:
            return ExcessPlan()  # waited long enough, or too cold: the room gets its heat
        return plan

    def _arm_excess_timer(self, seconds: float | None) -> None:
        if self._excess_timer is not None:
            self._excess_timer()
            self._excess_timer = None
        if seconds is not None:
            self._excess_timer = async_call_later(self.hass, seconds + 1, self._excess_due)

    @callback
    def _excess_due(self, _now: Any) -> None:
        self._excess_timer = None
        self.request_recompute()

    async def _async_flow_tick(self, _now: Any = None) -> None:
        """Every minute: step the PID per room on the last demands and send the request again."""
        if not self._started:
            return
        driving = self.driving_room_id
        self.flow.update(self._demands)
        await self.flow.async_send()
        if self.driving_room_id != driving:
            self.request_recompute()  # the TRVs and the closed-valve guard follow (#544)
        self._notify()

    # --------------------------------------------- closed valves (#186)
    def _valves_closed(self, demands: list[RoomDemand]) -> bool:
        """Update the guard: True while the heat request must stop because every valve is closed."""
        guard = self.valve_guard
        # In shadow mode there is no heat request to stop; the report counts closed valves instead
        on = bool(self.settings.get(CONF_VALVE_GUARD, DEFAULT_VALVE_GUARD)) and self.shadow is None
        delay = 60.0 * float(self.settings.get(CONF_VALVE_DELAY_MIN, DEFAULT_VALVE_DELAY_MIN))
        open_path, closed = self._valve_paths()
        now = _clock()
        was = guard.stopped
        # A flow request at target counts too: there is no winner then (#544). The stop takes that
        # request away itself, so while stopped the rooms still below target hold it (#553)
        asked = self.driving_room_id is not None or (was and self.flow.enabled and _below_target(demands))
        stop = guard.update(on and asked, open_path, closed, now, delay)
        if stop and not was:
            _LOGGER.warning("Every valve closed, heat request stopped: %s", closed)
        elif was and not stop:
            _LOGGER.info("A valve is open again, or no heat is asked: heat request back")
        self._update_valve_repair()
        self._arm_valve_timer(guard.due_in(now, delay))
        return stop

    def _valve_paths(self) -> tuple[bool, list[str]]:
        """Whether water has a way through, and the TRVs that say they are closed."""
        closed: list[str] = []
        for room in self.rooms.values():
            trvs = room.config.get(CONF_TRVS) or []
            if not trvs or room.bypass:
                return True, []  # a radiator without a TRV, or a bypass room, is always open
            for trv in trvs:
                state = self.hass.states.get(trv)
                if state is None or state.state in _BAD_STATES or not trv_closed(dict(state.attributes)):
                    return True, []  # open, or it can't say: never stop on an unknown
                closed.append(trv)
        return False, closed

    def _arm_valve_timer(self, due: float | None) -> None:
        if self._valve_timer is not None:
            self._valve_timer()
            self._valve_timer = None
        if due is not None:
            self._valve_timer = async_call_later(self.hass, due + 1, self._valve_due)

    @callback
    def _valve_due(self, _now: Any) -> None:
        self._valve_timer = None
        self.request_recompute()

    def _update_valve_repair(self) -> None:
        issue_id = f"valves_closed_{self.entry.entry_id}"
        if not self.valve_guard.stopped:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="valves_closed",
            translation_placeholders={"system": self.entry.title, "trvs": ", ".join(self.valve_guard.closed_trvs)},
        )

    async def _sync_trv(self, entity_id: str, target: float, is_winner: bool, buffer: float, force: bool) -> None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        attrs = state.attributes
        if self.shadow is not None:
            await self._shadow_trv(entity_id, attrs, target, is_winner, buffer)
            return
        # The integration holds a room off with the off temperature, never with
        # hvac mode off: a TRV that is off (on the device, by another automation)
        # would ignore every setpoint, so it is put back to heat.
        if state.state == HVACMode.OFF and HVACMode.HEAT in (attrs.get(ATTR_HVAC_MODES) or []):
            mode_key = f"{entity_id}#hvac_mode"
            if force or not self._in_flight(mode_key, SERVICE_SET_HVAC_MODE):
                _LOGGER.info("%s is off, setting it back to heat", entity_id)
                await self._call(
                    CLIMATE_DOMAIN,
                    SERVICE_SET_HVAC_MODE,
                    {ATTR_ENTITY_ID: entity_id, ATTR_HVAC_MODE: HVACMode.HEAT},
                    key=mode_key,
                )
        desired = trv_target(
            target,
            is_winner,
            buffer,
            _float(attrs.get(ATTR_TARGET_TEMP_STEP)),
            _float(attrs.get(ATTR_MIN_TEMP)),
            _float(attrs.get(ATTR_MAX_TEMP)),
        )
        reported = _float(attrs.get(ATTR_TEMPERATURE))
        now = _clock()
        action = self.trv_checks.want(entity_id, desired, reported, _float(attrs.get(ATTR_TARGET_TEMP_STEP)), now)
        if action == "failed":
            _LOGGER.warning("%s did not confirm %s, also not after sending it again", entity_id, desired)
        if action in (None, "failed") and not force:
            return
        # Recorded before the write: a TRV may answer before the call returns
        self.trv_checks.sent(entity_id, desired, reported, now, resend=action == "resend")
        await self._call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: desired},
        )

    async def _shadow_trv(self, entity_id: str, attrs: Any, target: float, is_winner: bool, buffer: float) -> None:
        """What the TRV would get, for the shadow report; the current heating keeps setting it."""
        assert self.shadow is not None
        desired = trv_target(
            target,
            is_winner,
            buffer,
            _float(attrs.get(ATTR_TARGET_TEMP_STEP)),
            _float(attrs.get(ATTR_MIN_TEMP)),
            _float(attrs.get(ATTR_MAX_TEMP)),
        )
        self.shadow.trv_wanted[entity_id] = desired
        await self._call(
            CLIMATE_DOMAIN, SERVICE_SET_TEMPERATURE, {ATTR_ENTITY_ID: entity_id, ATTR_TEMPERATURE: desired}
        )

    async def _sync_shut(self, entity_id: str, force: bool) -> None:
        """A room with no temperature at all: its TRV off, so it cannot reopen by itself (#529).

        The one exception to holding a room off with the off temperature, which is
        still what a TRV without an off mode gets.
        """
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        if HVACMode.OFF not in (state.attributes.get(ATTR_HVAC_MODES) or []):
            await self._sync_trv(entity_id, self.off_temp, False, 0.0, force)
            return
        self.trv_checks.forget(entity_id)  # nothing to confirm while it is off
        key = f"{entity_id}#off"
        if state.state == HVACMode.OFF or (not force and self._in_flight(key, SERVICE_SET_HVAC_MODE)):
            return
        _LOGGER.info("%s: no temperature at all, switched off", entity_id)
        await self._call(
            CLIMATE_DOMAIN,
            SERVICE_SET_HVAC_MODE,
            {ATTR_ENTITY_ID: entity_id, ATTR_HVAC_MODE: HVACMode.OFF},
            key=key,
        )

    # --------------------------------------------- valve exercise (#217)
    def _exercise_step(self) -> None:
        """Start, keep or end a valve exercise. Any heat demand ends it at once. Never in shadow mode."""
        ex = self.exercise
        if self.shadow is not None:
            ex.stop()
            return
        now = dt_util.utcnow()
        if ex.room_id is not None:
            room = self.rooms.get(ex.room_id)
            if room is None or self.driving_room_id is not None or not room.exercised(self.exercise_on()):
                _LOGGER.info("Valve exercise stopped: heat is asked, or it was switched off")
                ex.stop()
            elif ex.until is not None and now >= ex.until:
                _LOGGER.info("%s: valves exercised", room.name)
                ex.finish(room.exercised(self.exercise_on()), now)
            return
        room = self._exercise_candidate(now)
        if room is not None:
            _LOGGER.info(
                "%s: exercising its valves and pump (open or running for a few minutes, the boiler stays off)",
                room.name,
            )
            ex.start(room.room_id, now)
            if self._exercise_timer is not None:
                self._exercise_timer()
            self._exercise_timer = async_call_later(self.hass, OPEN_FOR.total_seconds() + 5, self._exercise_due)

    @callback
    def _exercise_due(self, _now: Any) -> None:
        self._exercise_timer = None
        self.request_recompute()

    def exercise_on(self) -> bool:
        return bool(self.settings.get(CONF_VALVE_EXERCISE, False))

    def _exercise_candidate(self, now: Any) -> Room | None:
        """The room whose valves are due, at a quiet moment: daytime, no heat asked, no schedule change soon."""
        valves = self.exercise_on()
        if not self._started or self.driving_room_id is not None:
            return None
        if not valves and not any(room.pump_run for room in self.rooms.values()):
            return None
        if not quiet_hour(dt_util.as_local(now)):
            return None
        for room in self.rooms.values():
            change = self.scheduler.next_change(room, now)
            if change is not None and change[0] - now < QUIET_BEFORE_CHANGE:
                return None
        candidates = [
            room
            for room in self.rooms.values()
            if room.exercised(valves) and due(room.exercised(valves), self.exercise.last, now)
        ]
        # The room that waited longest first
        return min(
            candidates, key=lambda r: min(self.exercise.last.get(t, "") for t in r.exercised(valves)), default=None
        )

    # ------------------------------------------------- bypass room (#188)
    async def _sync_open(self, entity_id: str, force: bool) -> None:
        """The TRV's highest target: fully open (a bypass room, or a valve exercise)."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        high = _float(state.attributes.get(ATTR_MAX_TEMP))
        if high is not None:  # without the TRV's maximum there is nothing safe to send
            await self._sync_trv(entity_id, high, False, 0.0, force)

    async def _sync_bypass(self, entity_id: str, force: bool) -> None:
        """Hold a bypass room's TRV fully open: its highest target, and on a TRVZB the fixed position 100/0."""
        await self._sync_open(entity_id, force)
        for number, value in self._fixed_position(entity_id, (100.0, 0.0)):
            await self._sync_number(number, value)

    def _fixed_position(self, trv: str, values: tuple[float, float]) -> list[tuple[str, float]]:
        """The TRV's valve opening and closing degree numbers (Sonoff TRVZB), with the value each gets."""
        registry = er.async_get(self.hass)
        entry = registry.async_get(trv)
        if entry is None or entry.device_id is None:
            return []
        out = []
        for ent in er.async_entries_for_device(registry, entry.device_id):
            if ent.domain != "number":
                continue
            if ent.entity_id.endswith("valve_opening_degree"):
                out.append((ent.entity_id, values[0]))
            elif ent.entity_id.endswith("valve_closing_degree"):
                out.append((ent.entity_id, values[1]))
        return out

    async def _sync_number(self, entity_id: str, value: float) -> None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state in _BAD_STATES or _float(state.state) == value:
            return
        if self._in_flight(entity_id, value):
            return
        _LOGGER.info("%s set to %s: bypass room, valve held open", entity_id, value)
        await self._call("number", "set_value", {ATTR_ENTITY_ID: entity_id, "value": value})

    def _update_trv_repair(self) -> None:
        """A repair while a TRV doesn't confirm what it was sent, gone once it does."""
        trvs = [trv for room in self.rooms.values() for trv in room.config.get(CONF_TRVS) or []]
        failing = self.trv_checks.failing(trvs) if self.shadow is None else []
        issue_id = f"trv_not_confirming_{self.entry.entry_id}"
        if not failing:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="trv_not_confirming",
            translation_placeholders={"system": self.entry.title, "trvs": ", ".join(sorted(failing))},
        )

    async def _sync_switch(self, entity_id: str, on: bool) -> None:
        state = self.hass.states.get(entity_id)
        if state is None or state.state in _BAD_STATES:
            return
        if (state.state == STATE_ON) == on or (on and self._stopping):
            return
        service = SERVICE_TURN_ON if on else SERVICE_TURN_OFF
        if self._in_flight(entity_id, service):
            return
        await self._call("homeassistant", service, {ATTR_ENTITY_ID: entity_id})

    async def _sync_pumps(self, demands: list[RoomDemand]) -> None:
        """A room's pump runs while the room asks for heat, with the heat source's hysteresis (#324).

        Rooms can share a pump (one floor heating group): it is switched once per recompute,
        on when any of them needs it (#551). Also during the room's weekly exercise, and for the room's pump overrun after it
        stopped asking (floor heating: the warm water spreads through the floor). Off
        otherwise: a room that is off, paused, without a temperature, or held off because
        every valve is closed.
        """
        hysteresis = float(self.settings.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS))
        now = _clock()
        pumps: dict[str, bool] = {}
        for demand in demands:
            room = self.rooms.get(demand.room_id)
            if room is None or room.pump is None:
                continue
            state = self.hass.states.get(room.pump)
            is_on = state is not None and state.state == STATE_ON
            # After a start the pump's own state says whether it was running for heat
            was_for_heat = room.room_id in self._pump_for_heat if room.room_id in self._pump_known else is_on
            self._pump_known.add(room.room_id)
            for_heat = pump_should_run(demand, was_for_heat, hysteresis)
            if for_heat:
                self._pump_for_heat.add(room.room_id)
                self._pump_until.pop(room.room_id, None)
                if is_on:
                    self.exercise.seen_running(room.pump, dt_util.utcnow())
            else:
                self._pump_for_heat.discard(room.room_id)
                if was_for_heat and room.pump_overrun > 0:
                    self._pump_until[room.room_id] = now + room.pump_overrun
                    self._arm_pump_timer(room.pump_overrun)
            overrun = self._pump_until.get(room.room_id)
            if overrun is not None and (now >= overrun or self._return_cooled(room)):
                self._pump_until.pop(room.room_id)
                overrun = None
            needed = for_heat or overrun is not None or self.exercise.room_id == room.room_id
            pumps[room.pump] = pumps.get(room.pump, False) or needed
        for pump, on in pumps.items():
            await self._sync_switch(pump, on)

    def _return_cooled(self, room: Room) -> bool:
        """The floor loop's return is back near the room temperature: nothing left to spread.

        Without a return sensor, or while it or the room temperature can't be read, False:
        the overrun minutes decide on their own.
        """
        entity_id = room.config.get(CONF_PUMP_RETURN)
        state = self.hass.states.get(entity_id) if entity_id else None
        value = _float(state.state) if state is not None else None
        if value is None or room.current is None:
            return False
        return value - room.current <= PUMP_RETURN_MARGIN

    def _arm_pump_timer(self, seconds: float) -> None:
        if self._pump_timer is not None:
            self._pump_timer()
        self._pump_timer = async_call_later(self.hass, seconds + 1, self._pump_due)

    @callback
    def _pump_due(self, _now: Any) -> None:
        self._pump_timer = None
        self.request_recompute()

    def early_stop(self, room_id: str | None) -> float:
        """Degrees the heat source's target is lowered for this room now: a top-up stopped by its coast (#164)."""
        if room_id is None or self.learning is None or self.rooms[room_id].lost:
            return 0.0
        return float(self.learning.early_stop(room_id))

    async def _sync_heat_source(self, demands: list[RoomDemand], force: bool, cut: float = 0.0) -> None:
        settings = self.settings
        source = settings.get(CONF_HEAT_SOURCE_ENTITY)
        any_heating = any(d.heating and d.drives for d in demands)

        if settings.get(CONF_CH_SWITCH):
            await self._sync_switch(settings[CONF_CH_SWITCH], any_heating)

        if not source:
            return
        if settings.get(CONF_HEAT_SOURCE_TYPE) == HEAT_SOURCE_SWITCH:
            state = self.hass.states.get(source)
            is_on = state is not None and state.state == STATE_ON
            hysteresis = float(settings.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS))
            await self._sync_switch(source, switch_should_run(demands, is_on, hysteresis))
            return

        # climate (ESPHome / DIYLess / generic) and OTGW: send the winner target
        state = self.hass.states.get(source)
        if state is None or state.state in _BAD_STATES:
            return
        # An off temperature below the source's minimum would be refused and it would heat on (#550)
        low, high = state.attributes.get(ATTR_MIN_TEMP), state.attributes.get(ATTR_MAX_TEMP)
        desired = round(within(self.winner.target - cut, low, high), 1)
        current = _float(state.attributes.get(ATTR_TEMPERATURE))
        if not force and current is not None and round(current, 1) == desired:
            return
        if not force and self._in_flight(source, desired):
            return
        await self._call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: source, ATTR_TEMPERATURE: desired},
        )

    # ------------------------------------------- remote room temperature (beta)
    @property
    def remote_temp_entity(self) -> str | None:
        """Number on a climate heat source that takes the Winning room temperature."""
        if self.settings.get(CONF_HEAT_SOURCE_TYPE) != HEAT_SOURCE_CLIMATE:
            return None
        return self.settings.get(CONF_SOURCE_ROOM_TEMP) or None

    @property
    def remote_control_entity(self) -> str | None:
        """Select that puts the thermostat on the remote room temperature."""
        if self.remote_temp_entity is None:
            return None
        return self.settings.get(CONF_SOURCE_CONTROL) or None

    def remote_control_off(self) -> bool:
        """The thermostat regulates on its own sensor: what is sent is ignored."""
        entity_id = self.remote_control_entity
        state = self.hass.states.get(entity_id) if entity_id else None
        return state is not None and state.state.lower() == STATE_OFF

    @callback
    def _update_remote_repair(self) -> None:
        issue_id = remote_issue_id(self.entry.entry_id)
        if self.shadow is not None or not self.remote_control_off():
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="remote_control_off",
            translation_placeholders={"system": self.entry.title, "entity": str(self.remote_control_entity)},
        )

    def _sync_remote_temperature(self, force: bool) -> None:
        """Send the Winning room temperature to the thermostat, at most once a minute.

        With no winner it is the temperature of the room closest to its target,
        so the thermostat sees no demand against the off temperature it gets.
        """
        entity_id = self.remote_temp_entity
        current = self.winner.current
        if entity_id is None or current is None:
            return
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return
        value = _number_value(state, current)
        if not (force or self._remote_repeat) and value in (_float(state.state), self._remote_last):
            return
        wait = REMOTE_TEMP_MIN_INTERVAL_S - (_clock() - self._remote_sent_at)
        if wait > 0:
            if self._remote_timer is None:
                self._remote_timer = async_call_later(self.hass, wait, self._remote_due)
            return
        self._remote_sent_at = _clock()
        self._remote_last = value
        self._remote_repeat = False
        self.hass.async_create_task(self._call("number", "set_value", {ATTR_ENTITY_ID: entity_id, "value": value}))

    @callback
    def _remote_due(self, _now: Any) -> None:
        self._remote_timer = None
        self._sync_remote_temperature(force=False)

    async def _release_remote_temperature(self) -> None:
        """Hand the thermostat back to its own sensor when the system stops."""
        entity_id = self.remote_temp_entity
        state = self.hass.states.get(entity_id) if entity_id else None
        if entity_id is None or state is None or state.state == STATE_UNAVAILABLE:
            return
        await self._call("number", "set_value", {ATTR_ENTITY_ID: entity_id, "value": REMOTE_TEMP_RELEASE})
