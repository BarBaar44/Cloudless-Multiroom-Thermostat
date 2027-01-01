"""
curve_apply - the heating curve applied: the flow limit per outdoor band (#75)
-------------------------------------------------------------------------------
Plain Python, no Home Assistant. With the option on, the flow limit number
of the thermostat follows the outdoor temperature in fixed steps, one value
per outdoor band (the same bands as the learning): the value you set for the
band, or else the limit learned for it (curve_core's suggestion).

When in doubt the house stays warm (#563). A learned limit is never lower
than the value of a warmer band. A band with neither value goes back to the
limit from before the curve, or to the highest known value if that is higher.
The same happens for MISS_DAYS after a warm-up that didn't reach its target,
for its band and the colder ones, unless the learned limit is higher than the
one that fell short.

The outdoor temperature is the mean of the last SMOOTH_H hours, which also
keeps the limit from flipping at a band boundary. The limit is never changed
during a warm-up or a top-up (an episode), only between them.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from . import tuner_core
from .records import Episode

SMOOTH_H = 3.0  # hours of outdoor temperature in the mean
MIN_CHANGE = 0.25  # degC; the number's step is 0.5
ROUNDING = 1.0  # degC; a boiler may round a written limit by less than this (#569)
MISS_DAYS = 7  # how long a missed warm-up keeps a learned limit from being used
MISS_MIN = 120  # minutes; a shorter warm-up says nothing about the limit

# What the curve is doing (the sensor's `status` attribute)
CHANGED = "changed"
AT_VALUE = "at_value"
WAITING = "waiting_for_episode"  # a warm-up or top-up runs: changed after it
NO_OUTDOOR = "no_outdoor_temperature"
NO_VALUE = "no_value_for_band"  # not set and not learned yet: left as it is
NOT_WRITABLE = "flow_limit_not_writable"
UNAVAILABLE = "flow_limit_unavailable"
WRITE_FAILED = "write_failed"


def prune(samples: list[tuple[float, float]], now_ts: float) -> list[tuple[float, float]]:
    """Samples (timestamp, outdoor) of the last SMOOTH_H hours."""
    return [(t, v) for t, v in samples if now_ts - t <= SMOOTH_H * 3600]


def mean_outdoor(samples: list[tuple[float, float]]) -> float | None:
    values = [v for _, v in samples]
    return round(sum(values) / len(values), 2) if values else None


def choose(
    band: str,
    set_values: dict[str, float | None],
    learned: dict[str, float | None],
    before: float | None = None,
    missed: dict[str, float] | None = None,
) -> tuple[float | None, str | None]:
    """
    (limit, source) for a band: your value ("set"), else the learned one
    ("learned"), else the way back ("fallback"), else (None, None) when no
    band has a value at all. before is the limit from before the curve,
    missed the limit per band at which a warm-up fell short.
    """
    value = set_values.get(band)
    if value is not None:
        return float(value), "set"
    bands = list(tuner_core.BAND_NAMES)  # coldest first
    warmer = bands[bands.index(band) :]
    known = {b: v for b in bands if (v := _first(set_values.get(b), learned.get(b))) is not None}
    if not known:
        return None, None
    if learned.get(band) is not None:
        value = max(known[b] for b in warmer if b in known)
        short = max((v for b, v in (missed or {}).items() if b in warmer), default=None)
        if short is None or value > short:
            return float(value), "learned"
    return float(max([*known.values(), *([] if before is None else [before])])), "fallback"


def _first(*values: float | None) -> float | None:
    return next((v for v in values if v is not None), None)


def missed_limit(record: Episode) -> float | None:
    """The flow limit a warm-up fell short at, or None when the episode says nothing about it."""
    reasons = set(record.get("invalid_reasons") or [])
    if (
        record.get("kind") != "warm_up"
        or "target_not_reached" not in reasons
        or reasons & {"garden_doors", "hot_water", "target_changed"}
        or _minutes(record["start"], record["end"]) < MISS_MIN
    ):
        return None
    return record.get("max_ch")


def _minutes(a: str, b: str) -> float:
    return (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() / 60


def current_misses(missed: dict[str, Any], now_ts: float) -> dict[str, float]:
    """{band: limit} of the misses still younger than MISS_DAYS."""
    return {b: m["limit"] for b, m in missed.items() if now_ts - m["at"] <= MISS_DAYS * 86400}


def same_limit(current: float, written: float | None) -> bool:
    """True when current is what was written, as far as the boiler's rounding goes."""
    return written is not None and abs(current - written) < ROUNDING


def status(
    *,
    writable: bool,
    outdoor: float | None,
    wanted: float | None,
    current: float | None,
    episode: bool,
    available: bool = True,
    written: float | None = None,
) -> str | None:
    """What to do now; None means write `wanted`."""
    if not writable:
        return NOT_WRITABLE
    if not available:
        return UNAVAILABLE
    if outdoor is None:
        return NO_OUTDOOR
    if wanted is None:
        return NO_VALUE
    if current is not None and abs(current - wanted) < MIN_CHANGE:
        return AT_VALUE
    # Written before: the boiler rounded it, or shows no value at all
    if written == wanted and (current is None or same_limit(current, written)):
        return AT_VALUE
    if episode:
        return WAITING
    return None


def learned_limits(summary: dict[str, Any] | None) -> dict[str, float | None]:
    """The suggested limit per band from curve_core.summary()."""
    if not summary:
        return {}
    return {band: v.get("suggested") for band, v in summary["bands"].items()}


def band_of(outdoor: float | None) -> str | None:
    return None if outdoor is None else tuner_core.outdoor_band(outdoor)
