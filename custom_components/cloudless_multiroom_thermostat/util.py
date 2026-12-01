"""Small Home Assistant helpers shared by the integration's modules."""

from __future__ import annotations

from datetime import datetime

from homeassistant.util import dt as dt_util


def parse_dt(value: str) -> datetime:
    """A timestamp the integration stored itself (ISO 8601).

    Raises ValueError for anything else, where dt_util.parse_datetime returns
    None and the caller would fail later on with a less clear TypeError.
    """
    parsed = dt_util.parse_datetime(value)
    if parsed is None:
        raise ValueError(f"Not a timestamp: {value!r}")
    return parsed
