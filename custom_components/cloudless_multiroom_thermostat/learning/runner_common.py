"""Constants and helpers shared by the learning runner modules."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from datetime import time as dt_time
from typing import TYPE_CHECKING, Any

from homeassistant.util import dt as dt_util

from ..const import (
    DOMAIN,
)
from ..util import parse_dt

if TYPE_CHECKING:
    pass


_LOGGER = logging.getLogger(__package__ + ".runner")  # one logger name for all runner modules

# A missing forecast at 21:00 is tried again this often and this much later
FORECAST_RETRIES = 2
FORECAST_RETRY_DELAY = timedelta(hours=1)

MIN_NIGHT_HOURS = 4  # shorter heating pauses are not nights
EPISODE_SAVE_MIN = 5  # save the episode in progress every this many samples
EPISODE_MAX_GAP_MIN = 15  # a longer gap (restart) drops the episode
SPLIT_DAYS_BACK = 6  # complete days still fully in the recorder's 7-day history


def signal_learning(entry_id: str) -> str:
    """Fired when an learning sensor value changes."""
    return f"{DOMAIN}_{entry_id}_learning"


def signal_learning_event(entry_id: str) -> str:
    """Fired with (event type, data) for the learning event entity."""
    return f"{DOMAIN}_{entry_id}_learning_event"


def _parse_time(value: str | None, default: str) -> dt_time:
    try:
        return dt_time.fromisoformat(value or default)
    except ValueError:
        return dt_time.fromisoformat(default)


def _stat_dt(start: Any) -> datetime:
    """Statistics rows start as a UTC timestamp (recorder API) or datetime/ISO string."""
    if isinstance(start, (int, float)):
        return dt_util.utc_from_timestamp(start)
    if isinstance(start, str):
        return parse_dt(start)
    moment: datetime = start
    return moment


def _stat_date(start: Any) -> str:
    """Local ISO date of a daily statistics row (rows start at local midnight)."""
    return dt_util.as_local(_stat_dt(start)).date().isoformat()


def _day_start(date: str) -> datetime:
    return dt_util.start_of_local_day(parse_dt(date + "T12:00:00"))


def _num(value: Any) -> float | None:
    try:
        return float(value)
    except TypeError, ValueError:
        return None


def _value_at(states: list[Any], when: datetime) -> float | None:
    """The last numeric state that changed at or before `when` (history is in time order)."""
    value = None
    for st in states:
        if st.last_changed > when:
            break
        number = _num(st.state)
        if number is not None:
            value = number
    return value


def check_progress(progress: dict[str, Any], keys: tuple[str, ...]) -> None:
    """Raise when a saved warm-up or night lacks what picking it up needs."""
    samples = progress["samples"]
    if not samples or any(key not in s for s in samples for key in keys):
        raise ValueError("samples are missing or incomplete")
    parse_dt(samples[0]["t"])
    parse_dt(samples[-1]["t"])
