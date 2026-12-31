"""The heating engine: one controller per config entry (heating system)."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import replace
from datetime import timedelta
from types import EllipsisType
from typing import TYPE_CHECKING, Any

from homeassistant.components.climate.const import (
    ATTR_MAX_TEMP,
    ATTR_MIN_TEMP,
    ATTR_TARGET_TEMP_STEP,
    SERVICE_SET_TEMPERATURE,
)
from homeassistant.components.climate.const import DOMAIN as CLIMATE_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE, STATE_ON
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .const import (
    AWAY_ECO,
    AWAY_OFF,
    CONF_AWAY_MODE,
    CONF_CH_SWITCH,
    CONF_HEARTBEAT_MIN,
    CONF_HEAT_SOURCE_ENTITY,
    CONF_HEAT_SOURCE_TYPE,
    CONF_HYSTERESIS,
    CONF_MODE,
    CONF_OFF_TEMP,
    CONF_SKIP_UNCHANGED,
    DEFAULT_AWAY_MODE,
    DEFAULT_HEARTBEAT_MIN,
    DEFAULT_HYSTERESIS,
    DEFAULT_OFF_TEMP,
    DEFAULT_SKIP_UNCHANGED,
    DOMAIN,
    HEAT_SOURCE_SWITCH,
    MODE_SHADOW,
    PAUSE_AWAY,
    PAUSE_MANUAL,
    PAUSE_WINDOW,
    RECOMPUTE_COOLDOWN_S,
    SUBENTRY_ROOM,
    WINNER_OFF,
    WRITE_GRACE_S,
    signal_update,
)
from .control.boiler import boiler_entities
from .control.excess import ExcessHeat
from .control.external import ExternalSensors
from .control.inputs import Inputs
from .control.pumps import PumpControl
from .control.remote_temp import RemoteTemperature
from .control.room import Room
from .control.source import HeatSource
from .control.switches import Switches, async_release_left_switches
from .control.trvs import TrvControl
from .control.valves import ValveControl
from .exercise import ValveExercise
from .features import FEATURE_PRESENCE, feature_on
from .logic import ExcessPlan, RoomDemand, Winner, round_to_step, select_winner, switch_should_run
from .missing import CHECK_EVERY, update_repairs
from .room_store import RoomStore
from .util import BAD_STATES, guard, to_float, within
from .valves import ValveGuard

if TYPE_CHECKING:
    from . import CMTConfigEntry
    from .learning.runner import LearningRunner
    from .schedule_store import ScheduleStore

_LOGGER = logging.getLogger(__name__)


def _clock() -> float:
    """Monotonic seconds for the write limits."""
    return time.monotonic()


class HeatingController:
    """Owns rooms, listens to sensors and drives TRVs and the heat source."""

    def __init__(self, hass: HomeAssistant, entry: CMTConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.rooms: dict[str, Room] = {}
        self.winner = Winner(None, WINNER_OFF, self.off_temp, None, 0.0)
        self.excess = ExcessPlan()  # opted-in rooms taking excess heat, or the small winner waiting (#344)
        self.excess_waiting_room: str | None = None  # the room held back by it
        self.presence_home = True  # what the presence entity says
        self._was_home = True  # effective, guest mode included: away starts when it turns False
        self.learning: LearningRunner | None = None  # set when enabled in options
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
        self._started = False
        self._stopping = False  # no recompute scheduled after the debouncer is cancelled
        self.valve_guard = ValveGuard()
        self.exercise = ValveExercise(hass, entry.entry_id)
        self.room_states = RoomStore(hass, entry.entry_id)  # loaded in async_setup_entry
        # The parts that read and drive the devices; each keeps its own timers
        self.inputs = Inputs(self)
        self.external = ExternalSensors(self)
        self.trvs = TrvControl(self)
        self.valves = ValveControl(self)
        self.pumps = PumpControl(self)
        self.switches = Switches(self)
        self.excess_heat = ExcessHeat(self)
        self.remote = RemoteTemperature(self)
        self.source = HeatSource(self)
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
        return str(self.settings.get(CONF_AWAY_MODE, DEFAULT_AWAY_MODE))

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
        """The boiler entities the integration knows, for the card."""
        return boiler_entities(self)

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
        self.inputs.start()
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

    async def _async_on_started(self, _hass: HomeAssistant) -> None:
        self._started = True
        self.inputs.check_all()
        if self.flow.enabled:
            with guard("Switching on the flow"):
                await self.source.async_flow_mode_on()
        with guard("The remote temperature repair"):
            self.remote.update_repair()
        self._check_missing()
        # Left on by the run before a reload, and no longer this system's: a pump taken out of
        # a room, another relay, or everything when it went to shadow mode (#552)
        with guard("Releasing switches left on"):
            await async_release_left_switches(self.hass, self.entry.entry_id, keep=self.switches.held())
        self._push_external()
        await self._async_apply()

    async def async_stop(self) -> None:
        """Stop everything. Each step on its own: one that fails must not leave the others running."""
        self._stopping = True
        for what, stop in (
            ("Stopping the schedules", self.scheduler.async_stop),
            ("Stopping the external sensor writes", self.external.writer.stop),
            ("Stopping the sensor listeners", self.inputs.stop),
            *(("Stopping a listener", unsub) for unsub in self._unsubs),
            ("Stopping the recompute", self._debouncer.async_cancel),
            ("Stopping the valve timers", self.valves.stop),
            ("Stopping the excess heat timer", self.excess_heat.stop),
            ("Stopping the pump timer", self.pumps.stop),
            ("Stopping the remote temperature", self.remote.stop),
        ):
            with guard(what):
                stop()
        self._unsubs.clear()
        with guard("Saving the valve exercise"):
            await self.exercise.async_flush()
        with guard("Saving the room states"):
            await self.room_states.async_flush()
        with guard("Releasing the remote temperature"):
            await self.remote.release()
        with guard("Releasing the flow"):
            await self.flow.async_release()
        with guard("Releasing the switches"):
            await self.switches.release()
        if self.shadow is not None:
            with guard("Stopping shadow mode"):
                await self.shadow.async_stop()

    # ------------------------------------------------------------- periodic
    @callback
    def _check_missing(self, _now: Any = None) -> None:
        """What's missing (#311): repairs for missing learning inputs and quiet sensors and TRVs."""
        with guard("Checking what is missing"):
            update_repairs(self, dt_util.utcnow())

    def _push_external(self) -> None:
        for room in self.rooms.values():
            with guard(f"External temperature of {room.name}"):
                self.external.push(room, force=True)
                self.external.enforce(room)

    async def _async_heartbeat(self, _now: Any) -> None:
        self._push_external()
        self.trvs.checks.retry_failed()
        self.remote.repeat = True
        force = not self.settings.get(CONF_SKIP_UNCHANGED, DEFAULT_SKIP_UNCHANGED)
        await self._async_apply(force=force)

    # -------------------------------------------------------------- writers
    def clock(self) -> float:
        """Monotonic seconds for the write limits, the same for every part."""
        return _clock()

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
                await self.hass.services.async_call(
                    domain, service, data, blocking=self.external.writer.owns(entity_id)
                )
        except Exception as err:
            _LOGGER.warning("Writing %s to %s failed: %s", value, entity_id, str(err) or type(err).__name__)

    async def _async_apply(self, force: bool = False) -> None:
        """Recompute the winner and bring TRVs and the heat source in line.

        A room or an optional part that gives an error is left out: the others and the
        heat source are still written (design rule 1).
        """
        demands = self._room_demands()
        previous = self.winner.room_id
        self.winner = select_winner(demands, self.off_temp, self.winner.current, previous)
        demands = self._apply_excess(demands, previous)
        closed = False
        with guard("The closed valve check"):
            closed = self.valves.all_closed(demands)
        if closed:
            # Every valve closed for too long: no heat request into a closed circuit (#186)
            demands = [replace(d, heating=False) for d in demands]
            self.winner = Winner(None, WINNER_OFF, self.off_temp, self.winner.current, 0.0)
        source_demands, cut = self._source_demands(demands)
        with guard("The valve exercise") as exercise:
            self.valves.exercise_step()
        if exercise.failed:
            self.exercise.stop()
        _LOGGER.debug("Recompute: winner %s target %s", self.winner.name, self.winner.target)

        await self.trvs.sync_rooms(force)
        with guard("The room pumps"):
            await self.pumps.sync(demands)
        await self._sync_heat_source(source_demands, force, cut)
        if self.flow.enabled:
            with guard("Sending the flow"):
                await self.flow.async_send(force)
        with guard("The TRV repair"):
            self.trvs.update_repair()
        with guard("The thermostat repairs"):
            self.source.update_repairs()
        with guard("The remote temperature"):
            self.remote.sync(force)
        self._notify()

    def _room_demands(self) -> list[RoomDemand]:
        demands = []
        for room in self.rooms.values():
            with guard(f"Room {room.name}"):
                demands.append(
                    RoomDemand(
                        room.room_id,
                        room.name,
                        self.is_heating(room),
                        self.effective_target(room),
                        room.current,
                        room.drives,
                    )
                )
        return demands

    def _apply_excess(self, demands: list[RoomDemand], previous: str | None) -> list[RoomDemand]:
        """Excess heat (#344): who takes it, or the small winner that waits."""
        excess = ExcessPlan()
        with guard("Excess heat"):
            excess = self.excess_heat.plan()
        self.excess = excess
        self.excess_waiting_room = self.winner.room_id if excess.waiting else None
        if excess.waiting:
            # A small room alone would make the boiler fire below its minimum: it waits (#344)
            demands = [replace(d, heating=False) if d.room_id == self.winner.room_id else d for d in demands]
            self.winner = select_winner(demands, self.off_temp, self.winner.current, previous)
        return demands

    def _source_demands(self, demands: list[RoomDemand]) -> tuple[list[RoomDemand], float]:
        """What the heat source is asked for, and by how much it was lowered; steps the flow PIDs on it.

        A top-up stopped early by its predicted coast gives the heat source a lower target,
        the TRVs keep the room's own (#164). The flow is worked out before the TRVs, so the
        room that sets it keeps its valves open (#544).
        """
        cut = 0.0
        with guard("Early stop"):
            cut = self.early_stop(self.winner.room_id)
        if cut:
            demands = [
                replace(d, target=d.target - cut) if d.room_id == self.winner.room_id and d.target is not None else d
                for d in demands
            ]
        if self.flow.enabled:
            self._demands = demands
            with guard("The flow calculation"):
                self.flow.update(demands)
        return demands, cut

    # --------------------------------------------- excess heat (#344)
    async def _async_flow_tick(self, _now: Any = None) -> None:
        """Every minute: step the PID per room on the last demands and send the request again."""
        if not self._started:
            return
        driving = self.driving_room_id
        with guard("The flow calculation"):
            self.flow.update(self._demands)
        with guard("Sending the flow"):
            await self.flow.async_send()
        with guard("The thermostat repairs"):
            self.source.update_repairs()
        if self.driving_room_id != driving:
            self.request_recompute()  # the TRVs and the closed-valve guard follow (#544)
        self._notify()

    # --------------------------------------------- closed valves (#186)
    # --------------------------------------------- valve exercise (#217)
    # ------------------------------------------------- bypass room (#188)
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
            with guard("The CH switch"):
                await self.switches.sync(settings[CONF_CH_SWITCH], any_heating)

        if not source:
            return
        if settings.get(CONF_HEAT_SOURCE_TYPE) == HEAT_SOURCE_SWITCH:
            state = self.hass.states.get(source)
            is_on = state is not None and state.state == STATE_ON
            hysteresis = float(settings.get(CONF_HYSTERESIS, DEFAULT_HYSTERESIS))
            await self.switches.sync(source, switch_should_run(demands, is_on, hysteresis))
            return

        # climate (ESPHome / DIYLess / generic) and OTGW: send the winner target
        state = self.hass.states.get(source)
        if state is None or state.state in BAD_STATES:
            return
        # An off temperature below the source's minimum would be refused and it would heat on (#550)
        low, high = state.attributes.get(ATTR_MIN_TEMP), state.attributes.get(ATTR_MAX_TEMP)
        # On the source's own step, else a target it rounds never matches and is sent again and again
        target = self.winner.target - cut
        step = to_float(state.attributes.get(ATTR_TARGET_TEMP_STEP))
        if step:
            target = round_to_step(target, step)
        desired = round(within(target, low, high), 1)
        current = to_float(state.attributes.get(ATTR_TEMPERATURE))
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
