"""Learning runner: night cooldown recording and the morning prediction."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, cast

from homeassistant.core import callback
from homeassistant.util import dt as dt_util

from ..const import (
    CONF_LEARN_COMFORT_WEEKDAY,
    CONF_LEARN_COMFORT_WEEKEND,
    CONF_LEARN_GAS,
    CONF_LEARN_GAS_AFTER6,
    CONF_LEARN_GAS_BEFORE6,
    CONF_LEARN_WEATHER,
    DEFAULT_COMFORT_WEEKDAY,
    DEFAULT_COMFORT_WEEKEND,
    SCHEDULE_ACTIVE,
)
from ..schedule import current_point, occurrences
from ..sun import FORECAST_TIMEOUT
from ..util import parse_dt
from . import night_core, store
from .records import Night
from .runner_common import _LOGGER, MIN_NIGHT_HOURS, _parse_time, check_progress

if TYPE_CHECKING:
    from ..control.room import Room
    from .runner import LearningRunner


class NightMixin:
    """Night cooldown recording and the morning prediction (mixin of LearningRunner)."""

    _forecast_missing: bool
    _heating_on: bool | None

    # --------------------------------------------------------------- nights
    @callback
    def _on_controller_update(self: LearningRunner) -> None:
        heating = self._any_heating()
        previous, self._heating_on = self._heating_on, heating
        if previous is None or heating == previous:
            return
        if heating:
            if self._night is not None:
                self.hass.async_create_task(self._async_finish_night("heating_on"))
        elif self._night is None and night_core.starts_night(dt_util.now().hour):
            room = self.room
            self._night = {
                "samples": [self._night_sample()],
                "gas_start": self._float(CONF_LEARN_GAS),
                "room_id": room.room_id if room else None,
            }
            self.hass.async_create_task(self._async_save_night())

    async def _async_update_night_state(self: LearningRunner, **changes: Any) -> dict[str, Any]:
        """Read, change and write night_state.json; returns the state before the change."""
        async with self._night_lock:
            night_state = await self._io(store.read_state, self.f_night_state)
            before = dict(night_state)
            night_state.update(changes)
            await self._io(store.write_state, self.f_night_state, night_state)
            return before

    async def _async_save_night(self: LearningRunner) -> None:
        await self._async_update_night_state(night=self._night)

    async def _async_resume_night(self: LearningRunner) -> None:
        """Pick up a night that was in progress before a restart."""
        saved = (await self._io(store.read_state, self.f_night_state)).get("night")
        if not saved:
            return
        try:
            check_progress(saved, ("t", "room", "outdoor"))
        except (AttributeError, KeyError, TypeError, ValueError) as err:
            await self._io(store.move_aside, self.f_night_state, repr(err))
            return
        if await self._async_recorded(self.f_nights, saved):
            await self._async_update_night_state(night=None)
            return
        room = self.room
        if saved.get("room_id") not in (None, room.room_id if room else None):
            # Room to follow changed meanwhile: the samples would mix two rooms
            _LOGGER.info("Dropped night started %s: the room to follow changed", saved["samples"][0]["t"])
            await self._async_update_night_state(night=None)
            return
        self._night = saved
        if self._any_heating():
            await self._async_finish_night("heating_on")
        else:
            _LOGGER.info("Resumed night started %s", saved["samples"][0]["t"])

    async def _async_night_sample(self: LearningRunner, _now: Any = None) -> None:
        if self._night is None:
            return
        self._night["samples"].append(self._night_sample())
        hour = dt_util.now().hour
        if night_core.NIGHT_MAX_END_HOUR <= hour < night_core.NIGHT_START_HOURS[0]:
            await self._async_finish_night("timeout")
        else:
            await self._async_save_night()

    async def _async_finish_night(self: LearningRunner, end_reason: str) -> None:
        n, self._night = self._night, None
        if n is None:
            return
        n["samples"].append(self._night_sample())
        try:
            prediction = (await self._io(store.read_state, self.f_night_state)).get("prediction")
        except OSError:
            _LOGGER.warning("Could not read the night's prediction", exc_info=True)
            prediction = None

        samples = n["samples"]
        hours = (parse_dt(samples[-1]["t"]) - parse_dt(samples[0]["t"])).total_seconds() / 3600
        if hours < MIN_NIGHT_HOURS:
            _LOGGER.info("Heating pause of %.1f h from %s is not a night", hours, samples[0]["t"])
            await self._async_save_night()
            return
        # Only compare with the prediction made for this night
        if prediction and not (samples[0]["t"][:10] <= prediction["made"] <= samples[-1]["t"]):
            prediction = None
        record = night_core.analyse(samples, end_reason, prediction, n.get("gas_start"), self._float(CONF_LEARN_GAS))
        record["room_id"] = n.get("room_id")
        record["rooms"] = night_core.room_nights(samples)
        # The record first, then the saved progress: a crash in between must not lose the night
        if not await self._async_record(self.f_nights, record):
            return
        await self._async_save_night()  # clears it, or saves a new night that started meanwhile
        _LOGGER.info(
            "Night %s valid=%s tau_h=%s error=%s",
            record["start"],
            record["valid"],
            record["tau_h"],
            record["prediction_error"],
        )
        await self.async_refresh_live()

    def _comfort_at(self: LearningRunner, now: datetime) -> datetime:
        day = now + timedelta(days=1) if now.hour >= 12 else now
        weekend = day.weekday() >= 5
        comfort = _parse_time(
            self._s.get(CONF_LEARN_COMFORT_WEEKEND if weekend else CONF_LEARN_COMFORT_WEEKDAY),
            DEFAULT_COMFORT_WEEKEND if weekend else DEFAULT_COMFORT_WEEKDAY,
        )
        return day.replace(hour=comfort.hour, minute=comfort.minute, second=0, microsecond=0)

    def _morning(self: LearningRunner, room: Room, now: datetime) -> tuple[datetime, float, str]:
        """(time, target, source) of the morning: from the room's schedule, or the comfort time settings (#304).

        With an active schedule: the first switch point on the morning's day (tomorrow
        after noon, else today) to a preset warmer than the coldest one in force since
        now, so a living room still on Warm at 21:00 waits for the night's Eco first.
        """
        scheduler = self.ctl.scheduler
        if scheduler.state(room) == SCHEDULE_ACTIVE:
            tz = scheduler.tz
            week = scheduler._week(room)
            coldest = self._schedule_temp(room, current_point(week, now, tz)["preset"])
            local = now.astimezone(tz)
            day = (local + timedelta(days=1)).date() if local.hour >= 12 else local.date()
            for instant, point in occurrences(week, now, tz):
                when = instant.astimezone(tz)
                if instant <= now:
                    continue
                if when.date() > day:
                    break
                temp = self._schedule_temp(room, point["preset"])
                if when.date() == day and temp > coldest:
                    return instant.astimezone(now.tzinfo), temp, "schedule"
                coldest = min(coldest, temp)
        return self._comfort_at(now), room.warm_temp, "settings"

    def _schedule_temp(self: LearningRunner, room: Room, preset: str) -> float:
        """A preset's temperature in this room; Off and not used count as the off temperature."""
        scheduler = self.ctl.scheduler
        return self.ctl.off_temp if scheduler.preset_is_off(room, preset) else scheduler.preset_temp(room, preset)

    async def _async_predict(
        self: LearningRunner, room_now: float | None = None, at: datetime | None = None
    ) -> dict[str, Any] | None:
        """Predict tonight. room_now and at default to the room temperature and time now."""
        self._forecast_missing = False
        room = self.room
        if room is None:
            return None
        now = at or dt_util.now()
        if room_now is None:
            room_now = room.measured
        forecast: list[tuple[str, float | None]] = []
        weather = self._entity(CONF_LEARN_WEATHER)
        if weather:
            try:
                async with asyncio.timeout(FORECAST_TIMEOUT):
                    response = await self.hass.services.async_call(
                        "weather",
                        "get_forecasts",
                        {"entity_id": weather, "type": "hourly"},
                        blocking=True,
                        return_response=True,
                    )
                forecasts = cast(dict[str, Any], response)
                forecast = [(f["datetime"], f.get("temperature")) for f in forecasts[weather]["forecast"]]
            except Exception as err:
                _LOGGER.warning("No hourly forecast from %s: %r", weather, err)
            self._forecast_missing = not forecast
        morning_at, morning_target, comfort_from = self._morning(room, now)
        prediction = night_core.predict(
            room_now,
            now.isoformat(timespec="seconds"),
            forecast,
            night_core.for_room(await self._io(store.read_episodes, self.f_nights), room.room_id),
            await self._io(store.read_episodes, self.f_episodes),
            morning_at.isoformat(timespec="seconds"),
            self._float(CONF_LEARN_GAS_BEFORE6),
            self._float(CONF_LEARN_GAS_AFTER6),
            room_id=room.room_id,
            room_name=room.name,
            morning_target=morning_target,
        )
        prediction["comfort_from"] = comfort_from
        await self._async_update_night_state(prediction=prediction)
        self._cooling = self._cooling_per_room(await self._io(store.read_episodes, self.f_nights))
        self._publish_prediction(prediction)
        return prediction

    def _cooling_per_room(self: LearningRunner, nights: list[Night]) -> list[dict[str, Any]]:
        return night_core.cooling_per_room(nights, [(r.room_id, r.name) for r in self.ctl.rooms.values()])

    def _publish_prediction(self: LearningRunner, prediction: dict[str, Any]) -> None:
        room = self.room
        self._set(
            "night_prediction",
            prediction["suggested_start"][11:16] if prediction["suggested_start"] else "learning",
            {
                "mode": "observe",
                "room": room.name if room else None,
                "comfort_at": prediction["comfort_at"],
                "comfort_from": prediction.get("comfort_from", "settings"),
                "morning_target": prediction.get("morning_target"),
                "room_at_comfort": prediction["room_at_comfort"],
                "warmup_min": prediction["warmup_min"],
                "tau_h": prediction["tau_h"],
                "evening_drop": prediction["evening_drop"],
                "outdoor_min": prediction["outdoor_min"],
                "nights_used": prediction["nights_used"],
                "warmups_used": prediction["warmups_used"],
                "gas_before6": prediction["gas_before6"],
                "gas_after6": prediction["gas_after6"],
                "cooling_per_room": [
                    {"room": r["room"], "tau_h": r["tau_h"], "nights": r["nights"]} for r in self._cooling
                ],
                **self._night_error,
            },
        )
