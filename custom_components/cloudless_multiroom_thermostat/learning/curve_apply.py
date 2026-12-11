"""
curve_apply - the heating curve applied: the flow limit per outdoor band (#75)
-------------------------------------------------------------------------------
Plain Python, no Home Assistant. With the option on, the flow limit number
of the thermostat follows the outdoor temperature in fixed steps, one value
per outdoor band (the same bands as the learning): the value you set for the
band, or else the limit learned for it (curve_core's suggestion). A band
with neither keeps the limit as it is.

The outdoor temperature is the mean of the last SMOOTH_H hours, which also
keeps the limit from flipping at a band boundary. The limit is never changed
during a warm-up or a top-up (an episode), only between them.
"""

from __future__ import annotations

from typing import Any

from . import tuner_core

SMOOTH_H = 3.0  # hours of outdoor temperature in the mean
MIN_CHANGE = 0.25  # degC; the number's step is 0.5

# What the curve is doing (the sensor's `status` attribute)
CHANGED = "changed"
AT_VALUE = "at_value"
WAITING = "waiting_for_episode"  # a warm-up or top-up runs: changed after it
NO_OUTDOOR = "no_outdoor_temperature"
NO_VALUE = "no_value_for_band"  # not set and not learned yet: left as it is
NOT_WRITABLE = "flow_limit_not_writable"
WRITE_FAILED = "write_failed"


def prune(samples: list[tuple[float, float]], now_ts: float) -> list[tuple[float, float]]:
    """Samples (timestamp, outdoor) of the last SMOOTH_H hours."""
    return [(t, v) for t, v in samples if now_ts - t <= SMOOTH_H * 3600]


def mean_outdoor(samples: list[tuple[float, float]]) -> float | None:
    values = [v for _, v in samples]
    return round(sum(values) / len(values), 2) if values else None


def choose(
    band: str, set_values: dict[str, float | None], learned: dict[str, float | None]
) -> tuple[float | None, str | None]:
    """(limit, source) for a band: your value ("set"), else the learned one ("learned"), else (None, None)."""
    value = set_values.get(band)
    if value is not None:
        return float(value), "set"
    value = learned.get(band)
    if value is not None:
        return float(value), "learned"
    return None, None


def status(
    *,
    writable: bool,
    outdoor: float | None,
    wanted: float | None,
    current: float | None,
    episode: bool,
) -> str | None:
    """What to do now; None means write `wanted`."""
    if not writable:
        return NOT_WRITABLE
    if outdoor is None:
        return NO_OUTDOOR
    if wanted is None:
        return NO_VALUE
    if current is not None and abs(current - wanted) < MIN_CHANGE:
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
