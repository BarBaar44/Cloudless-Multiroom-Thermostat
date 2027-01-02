"""Learning runner: live sensors, events and the evening prediction (#119).

Replaces the 21:00 report: every model, the learning progress and the boiler's
minimum power are sensors that update when their data changes, and what used
to be a report line about a change (an automatic PID change, a boiler setting,
a feature that became proven, a file moved aside, a finished warm-up) is an
event on the learning event entity, for an automation to notify from.
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from functools import partial
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from ..const import (
    CONF_LEARN_DHW_SETPOINT,
    CONF_LEARN_MAX_CAPACITY,
    CONF_LEARN_MAX_CH,
    CONF_LEARN_MEMBER_ID,
    CONF_LEARN_MIN_MODULATION,
    CONF_LEARN_MIN_POWER,
)
from . import autotune, curve_core, heatup_core, hold_core, progress, readiness_core, store, tuner_core
from .records import Episode
from .runner_common import _LOGGER, FORECAST_RETRIES, FORECAST_RETRY_DELAY, _num, signal_learning_event

if TYPE_CHECKING:
    from .runner import LearningRunner

# Event types of the learning event entity; translated in en.json and nl.json
EVENT_WARM_UP = "warm_up_finished"
EVENT_PID = "pid_changed"
EVENT_BOILER = "boiler_settings_changed"
EVENT_PROVEN = "feature_proven"
EVENT_MORE_DATA = "feature_needs_more_data"
EVENT_FILE = "file_moved_aside"
EVENT_TYPES = [EVENT_WARM_UP, EVENT_PID, EVENT_BOILER, EVENT_PROVEN, EVENT_MORE_DATA, EVENT_FILE]


def _heatup_attr(heatup: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "room": r["room"],
            "bands": {
                b: {"fits": v["fits"], "model": v["model"], "errors": v["errors"]} for b, v in r["bands"].items()
            },
        }
        for r in heatup
    ]


class LiveMixin:
    """Live learning sensors, learning events and the evening prediction (mixin of LearningRunner)."""

    _forecast_retry_unsub: CALLBACK_TYPE | None
    _auto_status: str | None
    _night_error: dict[str, Any]
    _live_lock: asyncio.Lock

    # ------------------------------------------------------------ evening
    async def _async_evening(self: LearningRunner, _now: Any = None) -> None:
        """21:00: predict tonight (the night model measures the evening drop from then) and refresh."""
        self._cancel_forecast_retry()
        await self._async_predict()
        self._schedule_forecast_retry(FORECAST_RETRIES)
        await self.async_refresh_live(gas=True)

    def _cancel_forecast_retry(self: LearningRunner) -> None:
        if self._forecast_retry_unsub is not None:
            self._forecast_retry_unsub()
            self._forecast_retry_unsub = None

    def _schedule_forecast_retry(self: LearningRunner, retries_left: int) -> None:
        """Try the prediction again later if the forecast was missing."""
        if self._forecast_missing and retries_left > 0:
            self._forecast_retry_unsub = async_call_later(
                self.hass,
                FORECAST_RETRY_DELAY,
                partial(self._async_forecast_retry, retries_left - 1),
            )

    async def _async_forecast_retry(self: LearningRunner, retries_left: int, _now: Any = None) -> None:
        self._forecast_retry_unsub = None
        # Predict as of 21:00: the learned evening drop runs from 21:00, so
        # starting from the room temperature now would count part of it twice
        stored = (await self._io(store.read_state, self.f_night_state)).get("prediction") or {}
        if stored.get("room_now") is not None and stored.get("made"):
            await self._async_predict(room_now=stored["room_now"], at=datetime.fromisoformat(stored["made"]))
        else:
            await self._async_predict()
        if self._forecast_missing:
            self._schedule_forecast_retry(retries_left)

    # ------------------------------------------------------------- events
    def _fire(self: LearningRunner, event_type: str, **data: Any) -> None:
        """An event on the learning event entity."""
        async_dispatcher_send(self.hass, signal_learning_event(self.ctl.entry.entry_id), event_type, data)

    def _fire_warm_up(self: LearningRunner, record: Episode) -> None:
        self._fire(
            EVENT_WARM_UP,
            room=record.get("area"),
            start=record.get("start"),
            valid=record.get("valid"),
            invalid_reasons=record.get("invalid_reasons") or [],
            overshoot=record.get("overshoot"),
            rise_min=record.get("rise_min"),
            text=tuner_core.summary_line(record).removeprefix("- "),
        )

    def _fire_pid_changes(self: LearningRunner, before: list[str], auto_state: Any) -> None:
        """An event for each automatic PID change logged since before."""
        for line in autotune.log_lines(auto_state, dt_util.now().date().isoformat()):
            if line not in before:
                self._fire(EVENT_PID, text=line.removeprefix("- "))

    async def async_check_boiler(self: LearningRunner) -> None:
        """An event when the boiler's maximum flow or hot water setpoint changed; stores the new values."""
        boiler = {"max_ch": self._float(CONF_LEARN_MAX_CH), "dhw_setpoint": self._float(CONF_LEARN_DHW_SETPOINT)}
        if all(v is None for v in boiler.values()):
            return
        async with self._state_lock:
            tuner_state = await self._io(store.read_state, self.f_state)
            before: Any = tuner_state.get("boiler")
            line = tuner_core.boiler_change_line(before, boiler)
            # Keep the last known value of a setting that is unavailable right now
            known = {**(before or {}), **{k: v for k, v in boiler.items() if v is not None}}
            if known != before:
                tuner_state["boiler"] = known
                await self._io(store.write_state, self.f_state, tuner_state)
        if line:
            self._fire(EVENT_BOILER, before=before, after=known, text=line)

    # -------------------------------------------------------------- live
    async def async_refresh_live(self: LearningRunner, gas: bool = False) -> None:
        """Recompute the model sensors, the learning progress and the minimum power.

        Runs after every warm-up, every night, at 21:00 and once after a start.
        gas also reads a year of gas statistics (21:00 and the start only).
        """
        try:
            # One at a time: the model updates append records for what they haven't seen yet
            async with self._live_lock:
                await self._async_refresh_live(gas)
        except Exception:
            # An odd record must not stop the warm-up or night that asked for this
            _LOGGER.exception("Updating the live learning sensors failed")

    async def _async_refresh_live(self: LearningRunner, gas: bool) -> None:
        episodes = await self._io(store.read_episodes, self.f_episodes)
        nights = await self._io(store.read_episodes, self.f_nights)
        tuner_state = await self._io(store.read_state, self.f_state)
        rooms = [(r.room_id, r.name) for r in self.ctl.rooms.values()]
        heatup = heatup_core.summary(await self._async_extra(self._update_heatup, "the heat-up model"), rooms)
        hold = hold_core.summary(await self._async_extra(self._update_hold, "the hold profile"), rooms)
        curve = await self._async_live_curve(episodes)
        if gas:
            self._gas = await self._async_gas_summary()
        room = self.room
        auto_state: Any = tuner_state.get("auto")
        maturity = progress.statuses(
            self._gas,
            nights,
            episodes,
            room.room_id if room else None,
            room.name if room else None,
            optimum=autotune.optimum_bands(auto_state),
        )

        self._set(
            "heat_up_model",
            sum(1 for r in heatup for v in r["bands"].values() if v["model"] is not None),
            {"rooms": _heatup_attr(heatup), "text": heatup_core.summary_line(heatup)},
        )
        self._set(
            "hold_profile",
            sum(r["top_ups"] for r in hold),
            {
                "rooms": [{"room": r["room"], "top_ups": r["top_ups"], "blocks": r["blocks"]} for r in hold],
                "text": hold_core.summary_line(hold),
            },
        )
        self._set(
            "heating_curve",
            sum(1 for b in curve["bands"].values() if b.get("hold_flow") is not None) if curve else 0,
            {
                "room": curve["room"] if curve else None,
                "limit": curve["limit"] if curve else None,
                "bands": curve["bands"] if curve else {},
                "text": curve_core.summary_line(curve) if curve else None,
                "flow_at_limit": tuner_core.curve_line(episodes),
            },
        )
        ready = readiness_core.report(await self._io(store.read_episodes, self.f_curve), rooms)
        self._set(
            "heat_pump_readiness",
            ready["flow"],
            {**ready, "text": readiness_core.summary_line(ready)},
        )
        identity, min_power = self._boiler_identity(episodes)
        self._set(
            "boiler_min_power",
            min_power["kw"],
            {
                "source": min_power["source"],
                "burner_minutes": min_power["minutes"],
                **identity,
                "text": tuner_core.min_power_line(min_power),
                "identity": tuner_core.boiler_identity_line(identity),
            },
        )
        self._set(
            "learning_progress",
            sum(1 for st in maturity.values() if st["done"]),
            {
                "features": len(maturity),
                **{
                    key: {"proven": st["done"], "text": st["text"], "count": st.get("count")}
                    for key, st in maturity.items()
                },
            },
        )
        followed = self.room
        mine = [n for n in nights if followed and n.get("room_id") == followed.room_id]
        last = next((n for n in reversed(mine) if n.get("prediction_error") is not None), None)
        # How far off the last night's prediction was (room at the end, measured minus predicted)
        self._night_error = {"last_error": last["prediction_error"], "last_night": last["start"]} if last else {}
        if "night_prediction" in self.values:
            value, attrs = self.values["night_prediction"]
            self._set("night_prediction", value, {**attrs, **self._night_error})
        self._auto_status = (
            autotune.status_line(
                auto_state, episodes, followed.room_id if followed else None, followed.name if followed else None
            )
            if self._auto_on
            else None
        )
        self._publish_advice(tuner_state.get("recommendation"), auto_state)
        await self._async_live_events(maturity)

    async def _async_live_events(self: LearningRunner, maturity: dict[str, Any]) -> None:
        """Events for features that became proven or need more data, and files moved aside."""
        saved = await self._io(store.read_state, self.f_live)
        done = {key: st["done"] for key, st in maturity.items()}
        before = saved.get("done")
        for key, name in progress.FEATURES:
            if before is not None and key in before and before[key] != done[key]:
                self._fire(
                    EVENT_PROVEN if done[key] else EVENT_MORE_DATA,
                    feature=key,
                    text=f"{name}: " + ("proven" if done[key] else "needs more data again"),
                )
        now = dt_util.now()
        since = saved.get("files_at")
        if since:
            for name in await self._io(store.moved_aside_since, self.dir, datetime.fromisoformat(since).timestamp()):
                self._fire(EVENT_FILE, file=name, text=f"Unreadable learning file moved aside: {name}")
        await self._io(store.write_state, self.f_live, {"done": done, "files_at": now.isoformat()})

    async def _async_live_curve(self: LearningRunner, episodes: list[Episode]) -> dict[str, Any] | None:
        followed = self.room
        if not followed:
            return None
        return curve_core.summary(
            await self._async_extra(self._update_curve, "the heating curve"), episodes, followed.room_id, followed.name
        )

    def _boiler_identity(
        self: LearningRunner, episodes: list[Episode]
    ) -> tuple[dict[str, float | None], dict[str, Any]]:
        """The boiler identity settings and its minimum power."""
        identity = {
            "member_id": self._float(CONF_LEARN_MEMBER_ID),
            "max_capacity": self._float(CONF_LEARN_MAX_CAPACITY),
            "min_modulation": self._float(CONF_LEARN_MIN_MODULATION),
        }
        min_power = tuner_core.min_power(
            episodes,
            _num(self._s.get(CONF_LEARN_MIN_POWER)),
            tuner_core.boiler_min_power(identity["max_capacity"], identity["min_modulation"]),
        )
        return identity, min_power

    # ------------------------------------------------------------ history
    async def async_history(self: LearningRunner, kind: str, days: int) -> list[dict[str, Any]]:
        """The records of one learning file from the last days, oldest first (get_learning_history)."""
        path = {
            "warm_ups": self.f_episodes,
            "nights": self.f_nights,
            "heat_up": self.f_heatup,
            "hold": self.f_hold,
            "heating_curve": self.f_curve,
            "gas_days": self.f_gas_days,
        }[kind]
        records: list[dict[str, Any]] = await self._io(store.read_episodes, path)
        since = (dt_util.now().date().toordinal() - days + 1) if days else None
        out = []
        for r in records:
            day = str(r.get("start") or r.get("date") or r.get("t") or "")[:10]
            try:
                if since is not None and datetime.fromisoformat(day).date().toordinal() < since:
                    continue
            except ValueError:
                pass
            # Kept minute samples stay in the files: the history is the summary of each record
            out.append({k: v for k, v in r.items() if k != "samples"})
        return out
