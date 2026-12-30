"""Learning runner: gas split and gas per degree-day."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import STATE_ON
from homeassistant.util import dt as dt_util

from ..const import (
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_DHW,
    CONF_LEARN_DHW_RATE,
    CONF_LEARN_DHW_SETPOINT,
    CONF_LEARN_FLAME,
    CONF_LEARN_GAS,
    CONF_LEARN_GAS_AFTER6,
    CONF_LEARN_GAS_BEFORE6,
    CONF_LEARN_MAX_CH,
    CONF_LEARN_OUTDOOR,
    CONF_LEARN_PEOPLE,
    DEFAULT_DHW_RATE,
    EXP_SUMMARY_HOUR,
)
from . import gas_core, store
from .runner_common import _LOGGER, SPLIT_DAYS_BACK, _day_start, _num, _stat_date, _stat_dt, _value_at

if TYPE_CHECKING:
    from .runner import LearningRunner


class GasMixin:
    """Gas split and gas per degree-day (mixin of LearningRunner)."""

    # ---------------------------------------------------- gas per degree-day
    async def _async_read_gas_days(self: LearningRunner) -> dict[str, dict[str, Any]]:
        """Stored gas days by date; a later line for a date updates the earlier one."""
        days: dict[str, dict[str, Any]] = {}
        for d in await self._io(store.read_episodes, self.f_gas_days, 800):
            days.setdefault(d["date"], {}).update(d)
        return days

    def _dhw_rate(self: LearningRunner, stored: dict[str, dict[str, Any]]) -> dict[str, Any]:
        """The hot water gas rate for the split: the setting, else measured, else the default."""
        setting = _num(self._s.get(CONF_LEARN_DHW_RATE))
        measured, minutes = gas_core.measured_rate(stored)
        if setting:
            return {"rate": setting, "source": "setting", "minutes": minutes}
        if measured:
            return {"rate": measured, "source": "measured", "minutes": minutes}
        return {"rate": DEFAULT_DHW_RATE, "source": "default", "minutes": minutes}

    async def _async_statistics(
        self: LearningRunner, ids: set[str], start: datetime, end: datetime | None, period: str, types: set[str]
    ) -> dict[str, list[Any]]:
        from homeassistant.components.recorder.statistics import (
            statistics_during_period,
        )
        from homeassistant.helpers.recorder import get_instance

        return await get_instance(self.hass).async_add_executor_job(
            statistics_during_period, self.hass, start, end, ids, period, None, types
        )

    async def _async_history(
        self: LearningRunner, ids: list[str], start: datetime, end: datetime
    ) -> dict[str, list[Any]]:
        from homeassistant.components.recorder import history
        from homeassistant.helpers.recorder import get_instance

        return await get_instance(self.hass).async_add_executor_job(
            lambda: history.get_significant_states(
                self.hass,
                dt_util.as_utc(start),
                dt_util.as_utc(end),
                ids,
                None,
                include_start_time_state=True,
                significant_changes_only=False,
                minimal_response=False,
                no_attributes=True,
            )
        )

    async def _async_prices(self: LearningRunner, date: str) -> tuple[float, float] | None:
        """
        Gas prices (before 06:00, after 06:00) that applied on `date`: the
        "tomorrow" price sensors as they were at EXP_SUMMARY_HOUR the evening
        before, when the night prediction reads them too. None unless both
        are set and known.
        """
        before6, after6 = self._entity(CONF_LEARN_GAS_BEFORE6), self._entity(CONF_LEARN_GAS_AFTER6)
        if not before6 or not after6:
            return None
        ids = [before6, after6]
        when = _day_start(date) - timedelta(days=1) + timedelta(hours=EXP_SUMMARY_HOUR)
        try:
            states = await self._async_history(ids, when - timedelta(hours=1), when + timedelta(minutes=1))
        except Exception as err:
            _LOGGER.debug("No gas prices for %s: %s", date, err)
            return None
        low = _value_at(states.get(before6, []), when)
        high = _value_at(states.get(after6, []), when)
        return None if low is None or high is None else (low, high)

    def _away(self: LearningRunner, people: list[tuple[datetime, Any]], date: str) -> bool:
        """True if nobody was home the whole of `date`."""
        if not self._entity(CONF_LEARN_PEOPLE):
            return False
        d0 = _day_start(date)
        return gas_core.nobody_home(people, d0, d0 + timedelta(days=1))

    async def _async_store_gas_splits(self: LearningRunner, now: datetime) -> None:
        """Split each complete recent day not stored yet; add the away flag where missing."""
        gas_id = self._entity(CONF_LEARN_GAS)
        flame, dhw, ch = (self._entity(k) for k in (CONF_LEARN_FLAME, CONF_LEARN_DHW, CONF_LEARN_CH_ACTIVE))
        if not (gas_id and flame and dhw and ch):
            return
        people_id = self._entity(CONF_LEARN_PEOPLE)
        # Boiler settings stored with each day: the value in effect at its end
        settings = {
            key: eid
            for key, eid in (
                ("dhw_setpoint", self._entity(CONF_LEARN_DHW_SETPOINT)),
                ("max_ch", self._entity(CONF_LEARN_MAX_CH)),
            )
            if eid
        }
        stored = await self._async_read_gas_days()
        midnight = dt_util.start_of_local_day(now)
        window = [(midnight - timedelta(days=n)).date().isoformat() for n in range(SPLIT_DAYS_BACK, 0, -1)]
        dates = [d for d in window if "dhw_gas" not in stored.get(d, {})]
        unflagged = [d for d in window if d in stored and "away" not in stored[d]]
        if not dates and not unflagged:
            return
        start = _day_start(min(dates + unflagged))
        stats = await self._async_statistics({gas_id}, start, midnight, "hour", {"change"})
        ids = [ch, dhw, flame] + ([people_id] if people_id else []) + list(settings.values())
        states = await self._async_history(ids, start, midnight)
        changes = {
            eid: [(st.last_changed, st.state == STATE_ON) for st in states.get(eid, [])] for eid in (ch, dhw, flame)
        }
        people = [(st.last_changed, _num(st.state)) for st in states.get(people_id, [])] if people_id else []

        for date in unflagged:
            flag = {"date": date, "away": self._away(people, date)}
            await self._io(store.append_episode, self.f_gas_days, flag)

        rate = self._dhw_rate(stored)
        for date in dates:
            hours = _gas_hours(stats.get(gas_id, []), date, changes[ch], changes[dhw], changes[flame])
            if len(hours) < 23:  # 23 on the spring DST day
                _LOGGER.debug("%d gas hours for %s, not split", len(hours), date)
                continue
            await self._async_store_gas_split(date, hours, rate, people, settings, states)

    async def _async_store_gas_split(
        self: LearningRunner,
        date: str,
        hours: list[dict[str, Any]],
        rate: dict[str, Any],
        people: list[tuple[datetime, Any]],
        settings: dict[str, str],
        states: dict[str, list[Any]],
    ) -> None:
        """Split one day's gas over heating and hot water and store it."""
        split = gas_core.split_day(hours, rate["rate"])
        split["dhw_rate_source"] = rate["source"]
        gas = sum(max(h["gas"] or 0.0, 0.0) for h in hours)
        if split["flame_min"] == 0 and gas > 0.05:
            # Retried on every run while the day is in the window: warn once
            log = _LOGGER.debug if date in self._warned_no_burner else _LOGGER.warning
            self._warned_no_burner.add(date)
            log("No burner history for %s, gas not split", date)
            return
        split["date"] = date
        split["gas"] = round(gas, 3)
        split["away"] = self._away(people, date)
        # Cost per day: the prices read the evening before, like the night prediction
        prices = await self._async_prices(date)
        if prices:
            split["gas_price_before6"], split["gas_price_after6"] = prices
            split["cost"] = gas_core.day_cost(hours, prices)
        day_end = _day_start(date) + timedelta(days=1)
        for key, eid in settings.items():
            split[key] = _value_at(states.get(eid, []), day_end)
        await self._io(store.append_episode, self.f_gas_days, split)

    async def _async_gas_summary(self: LearningRunner) -> dict[str, Any] | None:
        """Heating gas per degree-day from up to a year of daily statistics."""
        gas_id, outdoor_id = self._entity(CONF_LEARN_GAS), self._entity(CONF_LEARN_OUTDOOR)
        if not (gas_id and outdoor_id):
            return None
        now = dt_util.now()
        try:
            await self._async_store_gas_splits(now)
        except Exception as err:
            _LOGGER.warning("Gas split failed: %s", err)
        try:
            # From local midnight: a start mid-day makes the first daily row a partial day
            stats = await self._async_statistics(
                {gas_id, outdoor_id},
                dt_util.start_of_local_day(now - timedelta(days=365)),
                None,
                "day",
                {"change", "mean"},
            )
        except Exception as err:
            _LOGGER.warning("No statistics for gas per degree-day: %s", err)
            return None
        gas = {_stat_date(r["start"]): r.get("change") for r in stats.get(gas_id, [])}
        outdoor = {_stat_date(r["start"]): r.get("mean") for r in stats.get(outdoor_id, [])}
        splits = await self._async_read_gas_days()
        s = gas_core.summary(gas_core.build_days(gas, outdoor, now.date().isoformat(), splits))
        if all(self._entity(k) for k in (CONF_LEARN_FLAME, CONF_LEARN_DHW, CONF_LEARN_CH_ACTIVE)):
            s["rate"] = self._dhw_rate(splits)
        w7, w28 = s["w7"] or {}, s["w28"] or {}
        self._set(
            "gas_per_degree_day",
            w7.get("per_dd"),
            {
                "per_dd_28": w28.get("per_dd"),
                "degree_days_7": w7.get("dd"),
                "degree_days_28": w28.get("dd"),
                "gas_7": w7.get("gas"),
                "heating_gas_7": w7.get("heating_gas"),
                "base_per_day": s["base"],
                "base_days": s["base_days"],
                "base_source": s["base_source"],
                "away_days_28": s["away_28"],
                "last_day": s["last"],
                "hot_water_rate": (s.get("rate") or {}).get("rate"),
                "hot_water_rate_source": (s.get("rate") or {}).get("source"),
            },
        )
        return s


def _gas_hours(
    rows: list[dict[str, Any]],
    date: str,
    ch: list[tuple[datetime, bool]],
    dhw: list[tuple[datetime, bool]],
    flame: list[tuple[datetime, bool]],
) -> list[dict[str, Any]]:
    """The hourly gas of one day with the minutes heating, hot water and flame were on."""
    hours = []
    for r in rows:
        if _stat_date(r["start"]) != date:
            continue
        h0 = _stat_dt(r["start"])
        h1 = h0 + timedelta(hours=1)
        hours.append(
            {
                "hour": dt_util.as_local(h0).hour,
                "gas": r.get("change"),
                "ch": gas_core.on_minutes(ch, h0, h1),
                "dhw": gas_core.on_minutes(dhw, h0, h1),
                "flame": gas_core.on_minutes(flame, h0, h1),
            }
        )
    return hours
