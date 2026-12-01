"""Experimental runner: the 21:00 report and the forecast retry."""

from __future__ import annotations

from datetime import datetime, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.core import CALLBACK_TYPE
from homeassistant.helpers.event import (
    async_call_later,
)
from homeassistant.util import dt as dt_util

from ..const import (
    CONF_EXP_DHW_SETPOINT,
    CONF_EXP_MAX_CAPACITY,
    CONF_EXP_MAX_CH,
    CONF_EXP_MEMBER_ID,
    CONF_EXP_MIN_MODULATION,
    CONF_EXP_MIN_POWER,
    CONF_EXP_NOTIFY,
    DEFAULT_NOTIFY,
    DOCS_EXPERIMENTAL_URL,
    DOMAIN,
    NOTIFY_EVENTS,
    NOTIFY_FULL,
    NOTIFY_SUMMARY,
)
from . import autotune, curve_core, gas_core, heatup_core, hold_core, night_core, progress, store, tuner_core
from .runner_common import FORECAST_RETRIES, FORECAST_RETRY_DELAY, _num

if TYPE_CHECKING:
    from .runner import ExperimentalRunner


class ReportMixin:
    """The 21:00 report and the forecast retry (mixin of ExperimentalRunner)."""

    _forecast_retry_unsub: CALLBACK_TYPE | None

    # --------------------------------------------------------------- report
    async def _async_scheduled_report(self: ExperimentalRunner, _now: Any = None) -> None:
        self._cancel_forecast_retry()
        await self.async_report(predict=True)
        self._schedule_forecast_retry(FORECAST_RETRIES)

    def _cancel_forecast_retry(self: ExperimentalRunner) -> None:
        if self._forecast_retry_unsub is not None:
            self._forecast_retry_unsub()
            self._forecast_retry_unsub = None

    def _schedule_forecast_retry(self: ExperimentalRunner, retries_left: int) -> None:
        """Try the prediction again later if the forecast was missing."""
        if self._forecast_missing and retries_left > 0:
            self._forecast_retry_unsub = async_call_later(
                self.hass,
                FORECAST_RETRY_DELAY,
                partial(self._async_forecast_retry, retries_left - 1),
            )

    async def _async_forecast_retry(self: ExperimentalRunner, retries_left: int, _now: Any = None) -> None:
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
        else:
            # Replace tonight's report with one that has the prediction
            await self.async_report(repost=True)

    async def async_report(self: ExperimentalRunner, predict: bool = False, repost: bool = False) -> None:
        """Post today's episodes, the night and gas as a persistent notification.

        repost replaces tonight's report and keeps its boiler line. Only the
        21:00 report (predict) stores the boiler settings, so a manual report
        doesn't take the change line away from the evening report.
        """
        today = dt_util.now().date().isoformat()
        episodes = await self._io(store.read_episodes, self.f_episodes)
        todays = [e for e in episodes if e["start"][:10] == today]
        tuner_state = await self._io(store.read_state, self.f_state)
        rec = tuner_state.get("recommendation")
        p = self._params()
        boiler = {"max_ch": self._float(CONF_EXP_MAX_CH), "dhw_setpoint": self._float(CONF_EXP_DHW_SETPOINT)}
        boiler_line = self._boiler_line if repost else tuner_core.boiler_change_line(tuner_state.get("boiler"), boiler)
        if predict:
            self._boiler_line = boiler_line
        if predict and any(v is not None for v in boiler.values()):
            # Keep the last known value of a setting that is unavailable right now
            known = {**(tuner_state.get("boiler") or {}), **{k: v for k, v in boiler.items() if v is not None}}
            if known != tuner_state.get("boiler"):
                tuner_state["boiler"] = known
                await self._io(store.write_state, self.f_state, tuner_state)
        lines = [tuner_core.summary_line(e) for e in todays] or ["- no complete warm-up episodes today"]
        # The prediction is made once a day at 21:00; a manual report shows the stored one.
        if predict:
            prediction = await self._async_predict()
        else:
            prediction = (await self._io(store.read_state, self.f_night_state)).get("prediction")
        nights = await self._io(store.read_episodes, self.f_nights)
        night_lines = [night_core.night_line(n) for n in nights if n["end"][:10] == today] or ["- no night recorded"]
        if prediction:
            night_lines.append(night_core.prediction_line(prediction))
        heatup = heatup_core.summary(
            await self._async_update_heatup(), [(r.room_id, r.name) for r in self.ctl.rooms.values()]
        )
        heatup_line = heatup_core.summary_line(heatup)
        hold = hold_core.summary(
            await self._async_update_hold(), [(r.room_id, r.name) for r in self.ctl.rooms.values()]
        )
        hold_line = hold_core.summary_line(hold)
        followed = self.room
        curve = (
            curve_core.summary(await self._async_update_curve(), episodes, followed.room_id, followed.name)
            if followed
            else None
        )
        curve_learned_line = curve_core.summary_line(curve)
        cooling = night_core.cooling_line(self._cooling_per_room(nights))
        if cooling:
            night_lines.append(cooling)
        gas = await self._async_gas_summary()

        pid_lines = []
        if all(v is not None for v in p.values()):
            pid_lines.append(f"Current: Kp {p['kp']}, Ki {p['ki']}, Kd {p['kd']}")
        auto_lines: list[str] = []
        changes_today: list[str] = []
        if self._auto_on:
            auto_state = tuner_state.get("auto")
            rec_text = self._rec_text(rec, auto_state)
            pid_lines.append(f"Advice (applied automatically): {rec_text}")
            changes_today = autotune.log_lines(auto_state, today)
            auto_lines = list(changes_today)
            followed = self.room
            status = autotune.status_line(
                auto_state, episodes, followed.room_id if followed else None, followed.name if followed else None
            )
            if status:
                auto_lines.append(status)
        else:
            rec_text = self._rec_text(rec)
            pid_lines.append(f"Would change (observe mode, nothing applied): {rec_text}")
        self._per_room = self._advice_per_room(episodes)
        if self._per_room:
            pid_lines.append("Per room (observe only, never applied):")
            pid_lines += [
                f"- {r['room']}{' (followed)' if r['followed'] else ''}, {r['warm_ups']} warm-ups: {r['advice']}"
                for r in self._per_room_attr()
            ]
        room = self.room
        night_title = f"Night, {room.name if room else 'no room'} (observe mode):"
        gas_line = (
            gas_core.summary_line(gas) if gas else "Gas per degree-day: set a gas meter and an outdoor sensor to enable"
        )
        curve_line = tuner_core.curve_line(episodes)
        identity = {
            "member_id": self._float(CONF_EXP_MEMBER_ID),
            "max_capacity": self._float(CONF_EXP_MAX_CAPACITY),
            "min_modulation": self._float(CONF_EXP_MIN_MODULATION),
        }
        min_power = tuner_core.min_power(
            episodes,
            _num(self._s.get(CONF_EXP_MIN_POWER)),
            tuner_core.boiler_min_power(identity["max_capacity"], identity["min_modulation"]),
        )
        identity_line = tuner_core.boiler_identity_line(identity)
        low_load = [e for e in episodes if e.get("low_load")]
        maturity = progress.statuses(
            gas,
            nights,
            episodes,
            room.room_id if room else None,
            room.name if room else None,
            optimum=autotune.optimum_bands(tuner_state.get("auto")),
        )
        progress_lines = progress.lines_from(maturity)

        message = "\n".join(lines) + "\n\n" + "\n".join(pid_lines)
        if auto_lines:
            message += "\n\nAutomatic PID changes:\n" + "\n".join(auto_lines)
        if boiler_line:
            message += f"\n\n{boiler_line}"
        message += f"\n\n{night_title}\n" + "\n".join(night_lines)
        message += f"\n\n{gas_line}"
        if curve_line:
            message += f"\n\n{curve_line}"
        if heatup_line:
            message += f"\n\n{heatup_line}"
        if hold_line:
            message += f"\n\n{hold_line}"
        if curve_learned_line:
            message += f"\n\n{curve_learned_line}"
        if low_load or min_power["source"] != "measuring":
            message += f"\n\n{tuner_core.min_power_line(min_power)}"
        if identity_line:
            message += f"\n\n{identity_line}"
        message += "\n\nLearning progress:\n" + "\n".join(progress_lines)
        message += f"\n\n[What these mean]({DOCS_EXPERIMENTAL_URL})"

        # Events since the last evening report; only the 21:00 report moves that baseline
        saved = await self._io(store.read_state, self.f_report)
        now = dt_util.now()
        events = list(saved.get("events") or []) if repost else []
        if predict:
            events = [*changes_today]
            if boiler_line:
                events.append(f"- {boiler_line}")
            events += progress.maturity_events(saved.get("done"), maturity)
            since = saved.get("events_at")
            since_ts = datetime.fromisoformat(since).timestamp() if since else (now - timedelta(days=1)).timestamp()
            events += [
                f"- Unreadable learning file moved aside: {name}"
                for name in await self._io(store.moved_aside_since, self.dir, since_ts)
            ]
        summary = self._summary_lines(todays, rec_text)
        attrs = {
            "summary": summary,
            "events": events,
            "warm_ups": lines,
            "pid": pid_lines,
            "automatic_changes": auto_lines,
            "boiler": boiler_line,
            "night": [night_title, *night_lines],
            "gas": gas_line,
            "heating_curve": curve_line,
            "min_power": min_power,
            "heatup": [
                {
                    "room": r["room"],
                    "bands": {
                        b: {"fits": v["fits"], "model": v["model"], "errors": v["errors"]}
                        for b, v in r["bands"].items()
                    },
                }
                for r in heatup
            ],
            "hold": [{"room": r["room"], "top_ups": r["top_ups"], "blocks": r["blocks"]} for r in hold],
            "curve": {"room": curve["room"], "limit": curve["limit"], "bands": curve["bands"]} if curve else None,
            "boiler_identity": identity,
            "progress": progress_lines,
            "text": message,
            "docs": DOCS_EXPERIMENTAL_URL,
        }
        record = {**saved, "at": now.isoformat(), "attrs": attrs, "events": events}
        if predict:
            record["events_at"] = now.isoformat()
            record["done"] = {key: st["done"] for key, st in maturity.items()}
        await self._io(store.write_state, self.f_report, record)
        self._set("report", now, attrs)

        title = f"{self.ctl.entry.title}: learning features report {today}"
        if not (predict or repost):
            body = message  # asked for: always the whole report
        else:
            mode = self._s.get(CONF_EXP_NOTIFY) or DEFAULT_NOTIFY
            body = None
            if mode == NOTIFY_FULL:
                body = message
            elif mode == NOTIFY_SUMMARY:
                body = "\n".join(summary)
                if events:
                    body += "\n\n" + "\n".join(events)
            elif mode == NOTIFY_EVENTS and events and predict:
                title = f"{self.ctl.entry.title}: learning features {today}"
                body = "\n".join(events)
            if body is not None and mode != NOTIFY_FULL:
                body += "\n\nFull report: the Learning features report sensor."
        if body is not None:
            persistent_notification.async_create(
                self.hass,
                body,
                title=title,
                notification_id=f"{DOMAIN}_{self.ctl.entry.entry_id}_report",
            )

    def _summary_lines(self: ExperimentalRunner, todays: list[dict[str, Any]], rec_text: str) -> list[str]:
        """At most three short lines for the summary notification."""
        warm = f"Warm-ups today: {len(todays)}"
        overshoot = self.values.get("last_overshoot", (None, {}))[0]
        if todays and overshoot is not None:
            warm += f", last overshoot {overshoot} degC"
        third = []
        start = self.values.get("night_prediction", (None, {}))[0]
        if start is not None:
            third.append(f"Night: start {start}" if start != "learning" else "Night: learning")
        per_dd = self.values.get("gas_per_degree_day", (None, {}))[0]
        if per_dd is not None:
            third.append(f"Gas {per_dd} m³/°Cd")
        return [warm, f"PID: {rec_text}", *([" · ".join(third)] if third else [])]
