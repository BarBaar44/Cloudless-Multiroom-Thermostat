"""Learning features: the HA glue around the analysis modules.

Observe only, with one exception: with "Apply PID advice automatically" on,
the PID advice is written to the Kp/Ki numbers (autotune). It

* samples the heat source once a minute and cuts warm-up episodes, judged
  by tuner_core, with Kp/Ki/Kd advice when PID numbers are configured;
* records each night's cooldown of one room and predicts the next morning
  from the hourly forecast (night_core);
* splits each day's gas into hot water and heating and reports heating gas
  per degree-day (gas_core);
* keeps live sensors (models, learning progress, minimum power) up to date
  and fires learning events for an automation to notify from (#119).

All files live in <config>/cloudless_multiroom_thermostat/<entry_id>/.
See docs/learning.md for what each part does and how mature it is.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import EVENT_HOMEASSISTANT_STOP, STATE_ON
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import (
    async_dispatcher_connect,
    async_dispatcher_send,
)
from homeassistant.helpers.event import (
    EventStateChangedData,
    async_track_state_change_event,
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from ..const import (
    CONF_HEAT_SOURCE_TYPE,
    CONF_LEARN_AUTO_APPLY,
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_DHW,
    CONF_LEARN_DHW_SETPOINT,
    CONF_LEARN_EARLY_STOP,
    CONF_LEARN_FLAME,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_GAS,
    CONF_LEARN_INTEGRAL,
    CONF_LEARN_KD,
    CONF_LEARN_KI,
    CONF_LEARN_KP,
    CONF_LEARN_MAX_CH,
    CONF_LEARN_OUTDOOR,
    CONF_LEARN_PEOPLE,
    CONF_LEARN_RETURN,
    CONF_LEARN_ROOM,
    CONF_LEARN_WATER,
    CONF_LEARN_WEATHER,
    DOMAIN,
    EXP_SUMMARY_HOUR,
    HEAT_SOURCE_CLIMATE,
    PAUSE_WINDOW,
    WINNER_OFF,
    signal_update,
)
from ..decision import SCHEDULE, room_decision
from ..flow import GAIN_STEPS
from ..util import parse_dt
from . import autotune, curve_core, gas_core, heatup_core, hold_core, night_core, store, tuner_core
from .records import Episode
from .runner_common import _LOGGER, EPISODE_MAX_GAP_MIN, EPISODE_SAVE_MIN, _num, check_progress, signal_learning
from .runner_curve import CurveMixin

if TYPE_CHECKING:
    from ..control.room import Room
    from ..controller import HeatingController


from .runner_gas import GasMixin
from .runner_live import LiveMixin
from .runner_night import NightMixin


def _latest_by_start(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One record per start (the last one written), oldest first: a record measured again replaces the old one."""
    return sorted({r["start"]: r for r in records}.values(), key=lambda r: str(r["start"]))


def _fitted_starts(records: list[dict[str, Any]], episodes: list[Episode]) -> set[str]:
    """
    Starts that need no (new) record. Not those fitted before the #353 fix with a
    request that was not the one sent: they are fitted again without it.
    """
    stale = {
        ep["start"]
        for ep in episodes
        if not tuner_core.flow_req_trusted(ep)
        and any(r["start"] == ep["start"] and not r.get("req_dropped") for r in records)
    }
    return {r["start"] for r in records} - stale


class LearningRunner(NightMixin, GasMixin, LiveMixin, CurveMixin):
    """Observe-only diagnostics for one heating system."""

    # Declared here, so the mixins that set them don't each infer a narrower type
    _curve_last_change: dict[str, Any] | None
    _curve_state: dict[str, Any]
    _night: dict[str, Any] | None

    def __init__(self, hass: HomeAssistant, controller: HeatingController) -> None:
        self.hass = hass
        self.ctl = controller
        entry_id = controller.entry.entry_id
        self.dir = hass.config.path(DOMAIN, entry_id)
        self.f_episodes = f"{self.dir}/episodes.jsonl"
        self.f_state = f"{self.dir}/state.json"
        self.f_nights = f"{self.dir}/nights.jsonl"
        self.f_heatup = f"{self.dir}/heatup.jsonl"
        self.f_hold = f"{self.dir}/hold.jsonl"
        self.f_early_stop = f"{self.dir}/early_stop.json"  # the early stop factor per room (#164)
        self.f_curve = f"{self.dir}/curve.jsonl"
        self.f_curve_state = f"{self.dir}/curve_state.json"  # what the curve changed, to go back (#563)
        self.f_night_state = f"{self.dir}/night_state.json"
        self.f_gas_days = f"{self.dir}/gas_days.jsonl"
        self.f_episode_state = f"{self.dir}/episode_state.json"
        self.f_live = f"{self.dir}/live.json"
        # Replaced by live.json in v2.2.0; removed at start
        self.f_report = f"{self.dir}/report.json"
        self.signal = signal_learning(entry_id)
        # Values for the learning sensors: key -> (state, attributes)
        self.values: dict[str, tuple[Any, dict[str, Any]]] = {}
        self._unsubs: list[CALLBACK_TYPE] = []
        self._stop_unsub: CALLBACK_TYPE | None = None
        self._forecast_retry_unsub: CALLBACK_TYPE | None = None
        self._forecast_missing = False
        # The last gas summary (read from statistics at the start and at 21:00)
        self._gas: dict[str, Any] | None = None
        # The automatic PID check in progress, shown with the advice
        self._auto_status: str | None = None
        self._night_error: dict[str, Any] = {}
        # The episode in progress is saved every few samples and on stop, so a
        # restart (an update) doesn't lose a warm-up; a long gap drops it.
        self._episode: dict[str, Any] | None = None
        self._per_room: list[dict[str, Any]] = []
        # Heating curve applied (#75): outdoor samples for the mean, learned limits, last change
        self._curve_samples: list[tuple[float, float]] = []
        self.curve_learned: dict[str, float | None] = {}
        self._curve_last_change = None
        self._curve_state: dict[str, Any] = {}
        # Heat-up records as last read, for comfort times (empty until read once)
        self.heatup_records: list[dict[str, Any]] = []
        self.hold_records: list[dict[str, Any]] = []  # early stop reads the coast model from here
        self.early_stop_factors: dict[str, Any] = {}  # per room: factor and streak (#164)
        self.early_stop_now: dict[str, Any] | None = None  # the early stop on the running top-up (#164)
        self._early_stop_for: str | None = None  # start of the episode it was planned for
        self._early_stop_plan: dict[str, Any] | None = None
        self._cooling: list[dict[str, Any]] = []
        self._last_target: float | None = None
        self._was_asked = True  # shadow mode: no warm-up from heating that was already on at the start
        # The night in progress is saved every sample (long, restarts likely).
        self._night = None
        self._heating_on: bool | None = None
        # Serialises read-modify-write of the night state file
        self._night_lock = asyncio.Lock()
        # Finished records a failed write left behind, oldest first: tried again with the next one and on stop
        self._unwritten: list[tuple[str, Any]] = []
        self._write_lock = asyncio.Lock()
        # curve_state.json could not be read: the curve waits, so it isn't written over
        self._curve_state_unread = False
        # Serialises the live refresh (after a start, a warm-up, a night, at 21:00)
        self._live_lock = asyncio.Lock()
        # Serialises every model update (start, warm-up finish, live refresh): each appends what it has not seen
        self._model_lock = asyncio.Lock()
        # Days already warned about missing burner history
        self._warned_no_burner: set[str] = set()

    # ------------------------------------------------------------- settings
    @property
    def _s(self) -> dict[str, Any]:
        return self.ctl.settings

    def _entity(self, key: str) -> str | None:
        """The entity set in the options; an empty field falls back to the DIYLess telemetry."""
        if entity_id := self._s.get(key):
            return str(entity_id)
        telemetry = self.ctl.diyless
        return telemetry.entity_for(key) if telemetry is not None else None

    @property
    def room(self) -> Room | None:
        """The room the night model and the tuning follow."""
        room_id = self._s.get(CONF_LEARN_ROOM)
        if room_id in self.ctl.rooms:
            return self.ctl.rooms[room_id]
        return next(iter(self.ctl.rooms.values()), None)

    # ------------------------------------------------------------- readers
    def _float(self, key: str, scale: float = 1.0) -> float | None:
        entity_id = self._entity(key)
        if not entity_id:
            return None
        state = self.hass.states.get(entity_id)
        value = _num(state.state) if state else None
        return value * scale if value is not None else None

    def _is_on(self, key: str) -> bool:
        entity_id = self._entity(key)
        state = self.hass.states.get(entity_id) if entity_id else None
        return state is not None and state.state == STATE_ON

    def _any_heating(self) -> bool:
        """What the CH enable switch follows: some room that drives the heat source is set to heat and not held off."""
        return any(self.ctl.is_heating(room) and room.drives for room in self.ctl.rooms.values())

    def _heat_asked(self) -> bool:
        """Control: a room that drives the heat source is set to heat. Shadow mode: the current heating is on (#282)."""
        if self.ctl.shadow is not None:
            return bool(self.ctl.shadow.asking())
        return self._any_heating()

    @property
    def _flow(self) -> bool:
        """The PID runs in the integration (Flow from the integration): advice is on its own gains (#297)."""
        return bool(self.ctl.flow.enabled)

    def _params(self, room_id: str | None = None) -> dict[str, float | None]:
        """The PID values the followed room (or room_id) runs on."""
        if self._flow:
            room = self.ctl.rooms.get(room_id or "") or self.room
            if room is None:
                return {"kp": None, "ki": None, "kd": None}
            kp, ki, kd = self.ctl.flow.gains(room)
            return {"kp": kp, "ki": ki, "kd": kd}
        return {"kp": self._float(CONF_LEARN_KP), "ki": self._float(CONF_LEARN_KI), "kd": self._float(CONF_LEARN_KD)}

    def _pid_entities(self) -> list[str]:
        return [e for e in (self._entity(k) for k in (CONF_LEARN_KP, CONF_LEARN_KI, CONF_LEARN_KD)) if e]

    @property
    def _pid_configured(self) -> bool:
        """All three PID numbers set in the options (they may still have no value), or the integration's PID."""
        return self._flow or len(self._pid_entities()) == 3

    @property
    def _pid_unsupported(self) -> str | None:
        """Why the PID advice doesn't fit this heat source, or None.

        The advice limits are on the ESPHome PID scale of thermostat.yaml. A
        heat source without a firmware PID (On/off switch, OpenTherm Gateway),
        or Kp/Ki/Kd numbers of another integration (another firmware, another
        scale), get no advice and nothing is ever written to them.
        Input number helpers and numbers not in the entity registry are
        trusted: the docs allow helpers that mirror what was flashed.
        """
        if self._flow:
            return None  # the integration's own gains, on its own scale (#297)
        if self._s.get(CONF_HEAT_SOURCE_TYPE) != HEAT_SOURCE_CLIMATE:
            return "no PID advice for this heat source: it needs a firmware PID (Climate entity)"
        registry = er.async_get(self.hass)
        for entity_id in self._pid_entities():
            entry = registry.async_get(entity_id)
            if entity_id.startswith("number.") and entry is not None and entry.platform != "esphome":
                return "no PID advice: the PID numbers are not from ESPHome, the advice only knows its scale"
        return None

    @property
    def _auto_on(self) -> bool:
        """The option Apply PID advice automatically, with the PID numbers configured on a known scale."""
        if self.ctl.shadow is not None:
            return False  # shadow mode writes nothing (#282)
        return bool(self._s.get(CONF_LEARN_AUTO_APPLY)) and self._pid_configured and self._pid_unsupported is None

    @property
    def _auto(self) -> bool:
        """Apply the PID advice now: the option is on and all three numbers have a value."""
        return self._auto_on and all(v is not None for v in self._params().values())

    def _param_key(self, name: str) -> str:
        return {"kp": CONF_LEARN_KP, "ki": CONF_LEARN_KI, "kd": CONF_LEARN_KD}[name]

    def _round_to_step(self, rec: dict[str, Any] | None) -> dict[str, Any] | None:
        """Advice rounded to the number entity's step, so the written value is what it reads back.

        When rounding lands on the old value, one step in the advised
        direction; outside the limits that is the limit.
        """
        if rec is None or not autotune.usable(rec):
            return rec
        if self._flow:
            step: float | None = GAIN_STEPS[rec["param"]]
        else:
            state = self.hass.states.get(self._entity(self._param_key(rec["param"])) or "")
            step = _num(state.attributes.get("step")) if state else None
        if not step or step <= 0:
            return rec
        new = round(round(rec["new"] / step) * step, 10)
        if autotune.same(new, rec["old"]):
            new = round(rec["old"] + (step if rec["new"] > rec["old"] else -step), 10)
        low, high = tuner_core.limits(rec["param"], rec.get("max_ch"), rec.get("schema"))
        if not low <= new <= high:
            return {**rec, "new": rec["old"], "at_limit": True}
        return {**rec, "new": new}

    async def _async_keep_samples(self, record: Episode, ep: dict[str, Any]) -> None:
        """Keep the episode's minute samples next to its record, for a model of how rooms heat up.

        The record in episodes.jsonl only holds a summary; Home Assistant's
        recorder keeps the raw history for about 10 days. Never blocks the
        rest: a failed write is logged and the episode is still recorded.
        """
        data = {
            "start": record["start"],
            "room_id": record.get("room_id"),
            "kind": record.get("kind"),
            "valid": record.get("valid"),
            "params": record.get("params"),
            "samples": ep["samples"],
        }
        try:
            await self._io(store.write_samples, self.dir, record["start"], data)
        except OSError, TypeError, ValueError:  # disk or a sample JSON can't hold
            _LOGGER.warning("Could not keep the samples of the episode started %s", record["start"], exc_info=True)

    async def _async_extra(self, update: Callable[[], list[dict[str, Any]]], what: str) -> list[dict[str, Any]]:
        """Run a model update in the executor. Never blocks the rest: the models are extra.

        Deliberately broad: these models read months of stored records, and a
        bug or an odd record in one must not stop the episode or the report.
        """
        try:
            # One model update at a time: two that read the same missing record would both append it
            async with self._model_lock:
                records: list[dict[str, Any]] = await self._io(update)
        except Exception:
            _LOGGER.warning("Could not update %s", what, exc_info=True)
            return []
        return records

    def _update_heatup(self) -> list[dict[str, Any]]:
        """
        Heat-up records for every warm-up that has none yet, oldest
        first, so each is predicted from the ones before it. Also picks up
        the samples kept before this existed. Runs in the executor.
        """
        episodes = store.read_episodes(self.f_episodes)
        records = _latest_by_start(store.read_episodes(self.f_heatup))
        done = _fitted_starts(records, episodes)
        for ep in episodes:
            if ep["start"] in done or tuner_core.episode_kind(ep) != "warm_up":
                continue
            before = [r for r in records if r["start"] < ep["start"]]
            rec = heatup_core.record(ep, store.read_samples(self.dir, ep["start"]), before)
            store.append_episode(self.f_heatup, rec)
            records = _latest_by_start([*records, rec])
        self.heatup_records = records  # comfort times read the models from here
        return records

    def _update_hold(self) -> list[dict[str, Any]]:
        """
        Hold records for every top-up that has none yet, oldest first,
        so each is predicted from the ones before it. Also picks up the
        samples kept before this existed. Runs in the executor.
        """
        episodes = store.read_episodes(self.f_episodes)
        records = _latest_by_start(store.read_episodes(self.f_hold))
        done = _fitted_starts(records, episodes)
        refitted = {r["start"] for r in records}
        factors = store.read_state(self.f_early_stop)
        changed = False
        for ep in episodes:
            if ep["start"] in done or tuner_core.episode_kind(ep) != "top_up":
                continue
            before = [r for r in records if r["start"] < ep["start"]]
            rec = hold_core.record(ep, store.read_samples(self.dir, ep["start"]), before)
            store.append_episode(self.f_hold, rec)
            records = _latest_by_start([*records, rec])
            room_id = str(rec.get("room_id"))
            # A record measured again (#353 fix) already counted once for the early-stop factor
            if ep["start"] not in refitted and (step := hold_core.next_factor(factors.get(room_id), rec)) is not None:
                factors[room_id] = step
                changed = True
        if changed:
            store.write_state(self.f_early_stop, factors)
        self.hold_records = records
        self.early_stop_factors = factors
        return records

    def _update_curve(self) -> list[dict[str, Any]]:
        """
        Heating curve records for every hold interval that has none
        yet, oldest first, so each is predicted from the ones before it. Uses
        the hold records, so it runs after _update_hold. Runs in the executor.
        """
        records = store.read_episodes(self.f_curve)
        if curve_core.upgrade(records):
            try:
                store.rewrite_episodes(self.f_curve, records)
            except OSError:
                # The old file is untouched (atomic rewrite); the values are right in memory and it is tried again later
                _LOGGER.warning("Could not rewrite %s; will retry", self.f_curve, exc_info=True)
        done = {r["start"] for r in records}
        holds = {r["start"]: r for r in store.read_episodes(self.f_hold)}
        for first, second in curve_core.pairs(store.read_episodes(self.f_episodes)):
            if first["start"] in done:
                continue
            rec = curve_core.record(first, second, holds.get(first["start"]), records)
            store.append_episode(self.f_curve, rec)
            records.append(rec)
        return records

    async def _async_write_param(self, name: str, value: float) -> bool:
        if self._flow:
            # The followed room's gain, where it comes from (its own value or the system's)
            self.ctl.flow.set_gain(self.room, name, value)
            return True
        entity_id = self._entity(self._param_key(name))
        if not entity_id:
            return False
        try:
            await self.hass.services.async_call(
                entity_id.split(".", 1)[0], "set_value", {"entity_id": entity_id, "value": value}, blocking=True
            )
        except Exception:
            _LOGGER.warning("Could not set %s to %s", entity_id, value, exc_info=True)
            return False
        return True

    async def _async_autotune(
        self,
        history: list[Episode],
        params: dict[str, float | None],
        rec: dict[str, Any] | None,
        tuner_state: dict[str, Any],
    ) -> None:
        """Apply, probe, keep or revert a PID change after a finished warm-up (autotune.decide)."""
        room = self.room
        before = tuner_state.get("auto") or {}
        now = dt_util.now().isoformat(timespec="seconds")
        action, after = autotune.decide(
            history,
            params,
            rec,
            before,
            now,
            room_id=room.room_id if room else None,
            room_name=room.name if room else None,
            probe=True,
            round_value=self._round_to_step,
        )
        if action and not await self._async_write_param(action["param"], action["value"]):
            # Keep the old state, so the same step is tried after the next warm-up
            log = [
                *list(before.get("log", [])),
                {
                    "at": now,
                    "action": "failed",
                    "param": action["param"],
                    "old": action["old"],
                    "new": action["value"],
                    "why": f"could not write the value ({action['action']})",
                },
            ]
            after = {**before, "log": log[-autotune.LOG_KEEP :]}
        elif action:
            _LOGGER.info(
                "PID %s: %s %s -> %s (%s)",
                action["action"],
                action["param"],
                action["old"],
                action["value"],
                action["why"],
            )
        tuner_state["auto"] = after

    def _sample(self, room_id: str | None = None) -> dict[str, Any]:
        """One minute of data; room and target follow room_id, else the winner.

        An episode follows the room that led it at the start: the winner turns
        Off (target = off temperature) the moment that room reaches its target,
        so the winner alone would never show the target being reached.
        """
        winner = self.ctl.winner
        room = self.room
        leader = self.ctl.rooms.get(room_id or winner.room_id or "")
        sample = {
            "t": dt_util.now().isoformat(timespec="seconds"),
            "target": self.ctl.effective_target(leader) if leader else winner.target,
            # The target comes from a schedule switch point (a change then is "schedule_changed")
            "by_schedule": bool(leader and room_decision(self.ctl, leader).reason == SCHEDULE),
            # Live temperature of the leading room (the PID process value while it wins)
            "room": leader.measured if leader else None,
            "area": winner.name if winner.room_id else WINNER_OFF,
            "flame": self._is_on(CONF_LEARN_FLAME),
            "dhw": self._is_on(CONF_LEARN_DHW),
            "water": self._float(CONF_LEARN_WATER),
            "ret": self._float(CONF_LEARN_RETURN),
            "max_ch": self._float(CONF_LEARN_MAX_CH),
            # With Flow from the integration the request it sends; the firmware's
            # own request sensor then stays at the flow limit (#353)
            "flow_req": self.ctl.flow.request if self._flow else self._float(CONF_LEARN_FLOW_REQUEST),
            "early_stop": self.early_stop(leader.room_id) if leader else 0.0,
            "people": self._float(CONF_LEARN_PEOPLE),
            "outdoor": self._float(CONF_LEARN_OUTDOOR),
            # ESPHome reports the PID terms x100
            "integral": self._float(CONF_LEARN_INTEGRAL, 0.01),
            # Kept as "garden_paused" (and garden_open / garden_doors in nights)
            # so records match older ones; it means any window of the followed room
            "garden_paused": bool(room and self.ctl.pause_reason(room) == PAUSE_WINDOW),
            "gas": self._float(CONF_LEARN_GAS),
            # Every room, for a model of rooms that heat along; not used by analyse()
            "rooms": {rid: [r.measured, self.ctl.effective_target(r)] for rid, r in self.ctl.rooms.items()},
        }
        if self._entity(CONF_LEARN_CH_ACTIVE):
            # The boiler's circulation: the radiators only cool while it stands still (#466).
            # Left out without a CH active sensor, and absent from older samples.
            sample["ch_active"] = self._is_on(CONF_LEARN_CH_ACTIVE)
        return sample

    def _night_sample(self) -> dict[str, Any]:
        room = self.room
        weather = self._entity(CONF_LEARN_WEATHER)
        wstate = self.hass.states.get(weather) if weather else None
        sun = self.hass.states.get("sun.sun")
        return {
            "t": dt_util.now().isoformat(timespec="seconds"),
            "room": room.measured if room else None,
            "outdoor": self._float(CONF_LEARN_OUTDOOR),
            "wind": _num(wstate.attributes.get("wind_speed")) if wstate else None,
            "garden_open": bool(room and room.window_open),
            "sun_up": sun is not None and sun.state == "above_horizon",
            "people": self._float(CONF_LEARN_PEOPLE),
            # Every room, for cooling per room
            "rooms": {rid: {"t": r.measured, "open": r.window_open} for rid, r in self.ctl.rooms.items()},
        }

    # ------------------------------------------------------------ lifecycle
    async def async_start(self) -> None:
        # A file that can't be read right now stays as it is; the rest of the learning still starts
        try:
            await self._async_resume_episode()
        except OSError:
            _LOGGER.warning("Could not pick up the warm-up in progress", exc_info=True)
        await self._async_load_curve_state()
        try:
            await self._async_publish_stored()
        except OSError:
            _LOGGER.warning("Could not show the stored learning results", exc_info=True)
        self._unsubs.append(async_track_time_interval(self.hass, self._async_tick, timedelta(seconds=60)))
        self._unsubs.append(
            async_track_time_interval(self.hass, self._async_night_sample, timedelta(minutes=night_core.SAMPLE_MIN))
        )
        self._unsubs.append(
            async_track_time_change(self.hass, self._async_evening, hour=EXP_SUMMARY_HOUR, minute=0, second=0)
        )
        self._unsubs.append(
            async_dispatcher_connect(self.hass, signal_update(self.ctl.entry.entry_id), self._on_controller_update)
        )
        self._unsubs.append(async_at_started(self.hass, self._async_on_started))
        if boiler := [e for e in (self._entity(CONF_LEARN_MAX_CH), self._entity(CONF_LEARN_DHW_SETPOINT)) if e]:
            self._unsubs.append(async_track_state_change_event(self.hass, boiler, self._on_boiler_change))
        if self._pid_entities():
            # An ESPHome device can connect long after Home Assistant started:
            # show the stored advice again once its numbers have values
            self._unsubs.append(
                async_track_state_change_event(self.hass, self._pid_entities(), self._on_pid_number_change)
            )
        # Config entries aren't unloaded on shutdown, so async_stop doesn't run then
        self._stop_unsub = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._async_on_stop)

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._cancel_forecast_retry()
        if self._stop_unsub is not None:
            self._stop_unsub()
            self._stop_unsub = None
        if self._episode is not None:
            await self._async_save_episode()
        await self._async_write_unwritten()

    async def _async_on_stop(self, _event: Event) -> None:
        self._stop_unsub = None  # a fired once-listener must not be removed again
        if self._episode is not None:
            await self._async_save_episode()
        await self._async_write_unwritten()

    async def _async_on_started(self, _hass: HomeAssistant) -> None:
        try:
            await self._async_resume_night()
        except OSError:
            _LOGGER.warning("Could not pick up the night in progress", exc_info=True)
        self._heating_on = self._any_heating()
        self.hass.async_create_background_task(self._async_after_start(), f"{DOMAIN} live learning data")
        self.hass.async_create_background_task(self._async_refresh_curve(), f"{DOMAIN} heating curve")
        self.hass.async_create_background_task(self._async_load_heatup(), f"{DOMAIN} heat-up models")

    async def _async_after_start(self) -> None:
        await self.async_refresh_live(gas=True)
        await self.async_check_boiler()

    @callback
    def _on_boiler_change(self, event: Event[EventStateChangedData]) -> None:
        new = event.data["new_state"]
        if new is not None and new.state not in ("unknown", "unavailable"):
            self.hass.async_create_task(self.async_check_boiler(), f"{DOMAIN} boiler settings")

    async def _async_load_heatup(self) -> None:
        """Read the heat-up models once at start, so comfort times can use them before the next warm-up."""
        await self._async_extra(self._update_heatup, "the heat-up model")
        await self._async_extra(self._update_hold, "the hold profile")
        if self.ctl.scheduler.data is not None:
            self.ctl.scheduler.apply()

    def heatup_model(self, room_id: str, outdoor: float | None) -> dict[str, Any] | None:
        """The room's heat-up model for this outdoor temperature's band, once it has enough warm-ups."""
        return heatup_core.room_model(self.heatup_records, room_id, tuner_core.outdoor_band(outdoor))

    def comfort_inputs(self) -> tuple[float | None, float | None]:
        """(outdoor temperature, flow limit) now, for comfort times."""
        return self._float(CONF_LEARN_OUTDOOR), self._float(CONF_LEARN_MAX_CH)

    async def _io(self, func: Callable[..., Any], *args: Any) -> Any:
        return await self.hass.async_add_executor_job(func, *args)

    def _set(self, key: str, value: Any, attrs: dict[str, Any]) -> None:
        self.values[key] = (value, attrs)
        async_dispatcher_send(self.hass, self.signal)

    # ------------------------------------------------------------- records
    async def _async_record(self, path: str, record: Any) -> bool:
        """Add a finished record to its file; False when it could not be written (yet)."""
        self._unwritten.append((path, record))
        return await self._async_write_unwritten()

    async def _async_write_unwritten(self) -> bool:
        async with self._write_lock:
            while self._unwritten:
                path, record = self._unwritten[0]
                try:
                    await self._io(store.append_episode, path, record)
                except OSError:
                    _LOGGER.warning("Could not write %s; will try again", path, exc_info=True)
                    return False
                self._unwritten.pop(0)
        return True

    async def _async_recorded(self, path: str, progress: dict[str, Any]) -> bool:
        """True when the saved warm-up or night already has its record (a restart before it was cleared)."""
        start = progress["samples"][0]["t"]
        return any(r["start"] == start for r in await self._io(store.read_episodes, path))

    # ------------------------------------------------------------- episodes
    async def _async_tick(self, _now: Any = None) -> None:
        await self._async_episode_tick()
        self._update_early_stop()
        await self._async_curve_tick()

    def early_stop(self, room_id: str | None) -> float:
        """Degrees below the target the heat source gets for this room now (#164), 0 for none."""
        now = self.early_stop_now
        return now["offset"] if now is not None and now["room_id"] == room_id else 0.0

    def _update_early_stop(self) -> None:
        """Stop a top-up early by the predicted coast, where the coast model has proven itself.

        Only top-ups: a warm-up starts too far below the target for the coast
        to matter. The stop is planned once, at the start of the top-up. It
        cuts in once the burner has run (or the room has risen) and the room
        is within the stop of its target, and holds until the top-up ends:
        the heat source then sees one lower target, and the start of the
        reheat is never delayed.
        """
        ep = self._episode
        was = self.early_stop_now
        if not self._s.get(CONF_LEARN_EARLY_STOP) or ep is None:
            self.early_stop_now = None
            self._early_stop_for = None
            self._early_stop_plan = None
        else:
            first, last = ep["samples"][0], ep["samples"][-1]
            if self._early_stop_for != first["t"]:
                self._early_stop_for = first["t"]
                self._early_stop_plan = self._plan_early_stop(ep)
            plan = self._early_stop_plan
            if plan is not None and was is None:
                ran = any(x.get("flame") for x in ep["samples"]) or (
                    last["room"] is not None and first["room"] is not None and last["room"] > first["room"]
                )
                near = (
                    last["room"] is not None
                    and last["target"] is not None
                    and (last["room"] >= last["target"] - plan["offset"])
                )
                if ran and near:
                    self.early_stop_now = plan
                    _LOGGER.info(
                        "Top-up stopped %.1f °C below the target: %.1f of the predicted coast %.2f",
                        plan["offset"],
                        plan["factor"],
                        plan["coast"],
                    )
        if (was or {}).get("offset") != (self.early_stop_now or {}).get("offset"):
            self.ctl.request_recompute()

    def _plan_early_stop(self, ep: dict[str, Any]) -> dict[str, Any] | None:
        first = ep["samples"][0]
        if tuner_core.episode_kind({"target": first["target"], "start_temp": first["room"]}) != "top_up":
            return None
        room_id = ep.get("room_id")
        stop = hold_core.early_stop(
            self.hold_records,
            room_id,
            hold_core.block_of(dt_util.now().hour),
            tuner_core.outdoor_band(self._float(CONF_LEARN_OUTDOOR)),
            (self.early_stop_factors.get(str(room_id)) or {}).get("factor", hold_core.FACTOR_START),
        )
        return {**stop, "room_id": ep.get("room_id")} if stop is not None else None

    async def _async_episode_tick(self) -> None:
        room_id = self._episode["room_id"] if self._episode else None
        s = self._sample(room_id)
        ch_enabled = self._heat_asked()
        # In shadow mode a warm-up starts when the current heating starts, not on the integration's target
        started = self.ctl.shadow is None or (ch_enabled and not self._was_asked)
        self._was_asked = ch_enabled
        raised = self._last_target is not None and s["target"] is not None and s["target"] > self._last_target
        self._last_target = s["target"]

        if self._episode is None:
            if (
                ch_enabled
                and started
                and s["target"] is not None
                and s["room"] is not None
                and s["area"] != WINNER_OFF
                and s["room"] < s["target"] - 0.1
            ):
                self._episode = {
                    "samples": [s],
                    "reason": "target_raised" if raised else "cooled_down",
                    "reached": None,
                    "room_id": self.ctl.winner.room_id,
                }
                self._publish_warm_up()
                await self._async_save_episode()
            return

        episode = self._episode
        episode["samples"].append(s)
        n = len(episode["samples"])
        if (
            episode["reached"] is None
            and s["room"] is not None
            and s["target"] is not None
            and s["room"] >= s["target"]
        ):
            episode["reached"] = n - 1
            self._publish_warm_up()

        watch_ended = (
            episode["reached"] is not None
            and tuner_core.watch_end(episode["samples"], episode["reached"])[0] is not None
        )
        if not ch_enabled:
            # After the room reached target, a stop ends the watch: judged on
            # what came before, unless the watch was too short to say much
            await self._async_finish(
                ["heating_stopped"]
                if episode["reached"] is None or n - episode["reached"] < tuner_core.MIN_WATCH_MIN
                else []
            )
        elif watch_ended or (episode["reached"] is None and n >= tuner_core.MAX_RISE_MIN):
            await self._async_finish([])
        elif n % EPISODE_SAVE_MIN == 0:
            await self._async_save_episode()

    async def _async_save_episode(self) -> None:
        await self._io(
            store.write_state,
            self.f_episode_state,
            {"episode": self._episode, "last_target": self._last_target},
        )

    async def _async_resume_episode(self) -> None:
        """Pick up an episode that was in progress before a restart.

        The minutes it missed are filled with its last sample, so sample
        indices stay minutes (rise time, minutes above target).
        """
        saved = await self._io(store.read_state, self.f_episode_state)
        episode = saved.get("episode")
        if not episode:
            return
        try:
            check_progress(episode, ("t", "room", "target"))
            if not {"reason", "reached", "room_id"} <= episode.keys():
                raise ValueError("fields are missing")
        except (AttributeError, KeyError, TypeError, ValueError) as err:
            await self._io(store.move_aside, self.f_episode_state, repr(err))
            return
        if await self._async_recorded(self.f_episodes, episode):
            await self._io(store.write_state, self.f_episode_state, {})
            return
        last = episode["samples"][-1]
        gap = int((dt_util.now() - parse_dt(last["t"])).total_seconds() // 60)
        if gap > EPISODE_MAX_GAP_MIN:
            _LOGGER.info("Dropped episode started %s: %d minutes without samples", episode["samples"][0]["t"], gap)
            await self._io(store.write_state, self.f_episode_state, {})
            return
        episode["samples"].extend([dict(last) for _ in range(max(gap - 1, 0))])
        self._episode = episode
        self._last_target = saved.get("last_target")
        self._publish_warm_up()
        _LOGGER.info("Resumed episode started %s after %d minutes", episode["samples"][0]["t"], gap)

    async def _async_finish(self, extra_reasons: list[str]) -> None:
        ep, self._episode = self._episode, None
        if ep is None:
            return
        self._publish_warm_up()
        params = self._params()
        record = tuner_core.analyse(
            ep["samples"],
            # The values the room that led it ran on (with the integration's PID every room has its own)
            self._params(ep.get("room_id")) if self._flow else params,
            ep["reason"],
            extra_reasons,
            room_id=ep.get("room_id"),
            followed_room_id=self.room.room_id if self.room else None,
        )
        if self.ctl.shadow is not None:
            record["shadow"] = True  # heated by the current heating: learns the room, not the PID (#282)
        if self._flow:
            record["schema"] = tuner_core.SCHEMA_FLOW
            record["flow_req_source"] = tuner_core.FLOW_REQ_INTEGRATION
        # Cost per warm-up: its gas at the price of its start
        prices = await self._async_prices(record["start"][:10])
        price = gas_core.price_at(prices, int(record["start"][11:13]))
        record["gas_price"] = price
        gas = record.get("gas_used")
        record["cost"] = round(gas * price, 2) if price is not None and gas is not None else None
        await self._async_keep_samples(record, ep)
        # The record first, then the saved progress: a crash in between must not lose the warm-up
        if not await self._async_record(self.f_episodes, record):
            return
        # A new warm-up may have started meanwhile: then save that one instead of clearing
        if self._episode is None:
            await self._io(store.write_state, self.f_episode_state, {})
        else:
            await self._async_save_episode()
        await self._async_extra(self._update_heatup, "the heat-up model")
        await self._async_extra(self._update_hold, "the hold profile")
        await self._async_extra(self._update_curve, "the heating curve")
        await self._async_refresh_curve()
        await self._async_curve_missed(record)
        history = await self._io(store.read_episodes, self.f_episodes)
        room = self.room
        tuner_state = await self._io(store.read_state, self.f_state)
        if all(v is not None for v in params.values()):
            rec = tuner_core.recommend(
                history,
                params,
                room_id=room.room_id if room else None,
                room_name=room.name if room else None,
                flow=self._flow,
            )
        else:
            # Numbers not configured, or configured but without a value (the
            # device is offline): keep the stored advice instead of losing it
            rec = tuner_state.get("recommendation")
        logged = autotune.log_lines(tuner_state.get("auto"), dt_util.now().date().isoformat())
        if self._auto:
            rec = self._round_to_step(rec)
            await self._async_autotune(history, params, rec, tuner_state)
        tuner_state["last_episode"] = record["start"]
        tuner_state["recommendation"] = rec
        await self._io(store.write_state, self.f_state, tuner_state)
        self._per_room = self._advice_per_room(history)
        self._publish_episode(record, rec, tuner_state.get("auto"))
        self._fire_warm_up(record)
        self._fire_pid_changes(logged, tuner_state.get("auto"))
        await self.async_refresh_live()
        _LOGGER.info(
            "Episode %s valid=%s overshoot=%s rec=%s",
            record["start"],
            record["valid"],
            record["overshoot"],
            rec,
        )

    def _rec_text(
        self, rec: dict[str, Any] | None, auto_state: dict[str, Any] | None = None, *, applied: bool = True
    ) -> str:
        if not self._pid_configured:
            return "no PID numbers configured"
        if (reason := self._pid_unsupported) is not None:
            return reason
        if not all(v is not None for v in self._params().values()):
            return "PID numbers unavailable"
        if rec is None:
            return "no change"
        if applied and self._auto_on and autotune.is_reverted(auto_state, rec):
            return f"{rec['param']} {rec['old']} -> {rec['new']} ({rec['why']}): tried before and reverted, not applied again"
        if rec.get("outside_range"):
            return (
                f"{rec['param']} {rec['old']} is outside the range the advice knows "
                f"({rec['low']} to {rec['high']}) - {rec['why']}"
            )
        if rec["at_limit"]:
            return f"{rec['param']} at its limit ({rec['old']}) - {rec['why']}"
        return f"{rec['param']} {rec['old']} -> {rec['new']} ({rec['why']})"

    def _publish_episode(
        self, record: Episode | None, rec: dict[str, Any] | None, auto_state: dict[str, Any] | None = None
    ) -> None:
        if record is not None:
            # .get: records copied from older versions may lack a field
            self._set(
                "last_overshoot",
                record.get("overshoot"),
                {
                    "room": record.get("area"),
                    "start": record.get("start"),
                    "rise_min": record.get("rise_min"),
                    "undershoot": record.get("undershoot"),
                    "flame_starts": record.get("flame_starts"),
                    "water_peak": record.get("water_peak"),
                    "return_avg": record.get("return_avg"),
                    "condensing_pct": record.get("condensing_pct"),
                    "gas_used": record.get("gas_used"),
                    "cost": record.get("cost"),
                    "outdoor_avg": record.get("outdoor_avg"),
                    "valid": record.get("valid"),
                    "invalid_reasons": record.get("invalid_reasons"),
                },
            )
        self._publish_advice(rec, auto_state)

    def _advice_per_room(self, history: list[Episode]) -> list[dict[str, Any]]:
        """Advice for every room with enough warm-ups; observe only, never applied."""
        params = self._params()
        if not all(v is not None for v in params.values()):
            return []
        rooms = [(r.room_id, r.name) for r in self.ctl.rooms.values()]
        # With the integration's PID every room runs on its own gains
        return tuner_core.per_room(history, params, rooms, self._params if self._flow else None, flow=self._flow)

    def _per_room_attr(self) -> list[dict[str, Any]]:
        followed = self.room.room_id if self.room else None
        return [
            {
                "room": r["room"],
                "followed": r["room_id"] == followed,
                "warm_ups": r["warm_ups"],
                # Never with the automatic-revert note: per room advice is not applied
                "advice": self._per_room_text(r),
            }
            for r in self._per_room
        ]

    def _per_room_text(self, r: dict[str, Any]) -> str:
        """A room's advice, or that its warm-ups so far ran on the other PID (#354)."""
        n, other = r["warm_ups"], r.get("other_pid", 0)
        if n < tuner_core.CONSISTENT_EPISODES and self._pid_configured and self._pid_unsupported is None:
            mine, theirs = (
                ("the integration's", "the thermostat's") if self._flow else ("the thermostat's", "the integration's")
            )
            have = f"{n} warm-up{'' if n == 1 else 's'}" if n else "no warm-ups"
            return f"{have} with {mine} PID yet ({other} with {theirs} PID)"
        return self._rec_text(r["rec"], applied=False)

    def _publish_advice(self, rec: dict[str, Any] | None, auto_state: dict[str, Any] | None = None) -> None:
        self._set(
            "recommendation",
            self._rec_text(rec, auto_state)[:255],
            {
                "mode": "auto" if self._auto_on else "observe",
                # The automatic check in progress (probing, waiting for warm-ups on new values)
                "check": self._auto_status,
                "per_room": self._per_room_attr(),
            },
        )

    def _publish_warm_up(self) -> None:
        """The warm-up in progress: idle, warming up or watching (on target, watching the overshoot)."""
        ep = self._episode
        if ep is None:
            self._set("warm_up", "idle", {})
            return
        first = ep["samples"][0]
        self._set(
            "warm_up",
            "watching" if ep["reached"] is not None else "warming_up",
            {
                "room": first.get("area"),
                "start": first.get("t"),
                "start_temperature": first.get("room"),
                "target": first.get("target"),
                "reason": ep["reason"],
            },
        )

    @callback
    def _on_pid_number_change(self, _event: Event[EventStateChangedData]) -> None:
        self.hass.async_create_task(self._async_publish_stored_advice(), f"{DOMAIN} PID advice")

    async def _async_publish_stored_advice(self) -> None:
        """Show the stored advice again, for instance once the PID numbers have values after a restart."""
        tuner_state = await self._io(store.read_state, self.f_state)
        self._per_room = self._advice_per_room(await self._io(store.read_episodes, self.f_episodes))
        self._publish_advice(tuner_state.get("recommendation"), tuner_state.get("auto"))

    async def _async_publish_stored(self) -> None:
        """Show the stored last episode, advice and prediction again after a reload or restart.

        Without this the sensors stay unknown until the next episode, or
        until 21:00 for the prediction, although the values are on disk.
        """
        history = await self._io(store.read_episodes, self.f_episodes)
        episodes = history[-1:]
        tuner_state = await self._io(store.read_state, self.f_state)
        self._per_room = self._advice_per_room(history)
        self._publish_episode(
            episodes[-1] if episodes else None, tuner_state.get("recommendation"), tuner_state.get("auto")
        )
        prediction = (await self._io(store.read_state, self.f_night_state)).get("prediction")
        if prediction:
            self._cooling = self._cooling_per_room(await self._io(store.read_episodes, self.f_nights))
            self._publish_prediction(prediction)
        if self._episode is None:
            self._publish_warm_up()
        await self._io(store.remove_file, self.f_report)
