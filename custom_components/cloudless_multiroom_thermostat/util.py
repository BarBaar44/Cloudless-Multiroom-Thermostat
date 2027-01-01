"""Small Home Assistant helpers shared by the integration's modules."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Any

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, STATE_UNAVAILABLE, STATE_UNKNOWN, UnitOfTemperature
from homeassistant.core import State
from homeassistant.util import dt as dt_util

from .logic import clamp, round_to_step

BAD_STATES = (None, STATE_UNAVAILABLE, STATE_UNKNOWN, "")


_LOGGER = logging.getLogger(__name__)


class Guard:
    """What happened inside `guard`."""

    failed = False


@contextmanager
def guard(what: str) -> Iterator[Guard]:
    """Design rule 1: an error in one part is logged and the rest carries on without it."""
    result = Guard()
    try:
        yield result
    except Exception:
        result.failed = True
        _LOGGER.exception("%s failed; the rest carries on without it", what)


def parse_dt(value: str) -> datetime:
    """A timestamp the integration stored itself (ISO 8601).

    Raises ValueError for anything else, where dt_util.parse_datetime returns
    None and the caller would fail later on with a less clear TypeError.
    """
    parsed = dt_util.parse_datetime(value)
    if parsed is None:
        raise ValueError(f"Not a timestamp: {value!r}")
    return parsed


def to_float(value: Any) -> float | None:
    try:
        return float(value)
    except TypeError, ValueError:
        return None


def to_celsius(value: float | None, state: State | None) -> float | None:
    """A sensor value in °C when its entity reports °F; any other value as it is (#580).

    Only a °C Home Assistant is supported, but one sensor's unit can still be set to °F there.
    """
    if value is None or state is None or state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) != UnitOfTemperature.FAHRENHEIT:
        return value
    return (value - 32) * 5 / 9


def number_value(state: Any, value: float) -> float:
    """A value rounded to a number entity's step and kept within its limits."""
    attrs = state.attributes
    return clamp(
        round_to_step(value, to_float(attrs.get("step"))), to_float(attrs.get("min")), to_float(attrs.get("max"))
    )


def within(value: float, low: Any, high: Any) -> float:
    """The value kept within an entity's own limits (#550). A limit the entity doesn't give is not applied.

    Home Assistant refuses a value outside them, and the entity keeps what it had.
    """
    if isinstance(low, int | float):
        value = max(value, float(low))
    if isinstance(high, int | float):
        value = min(value, float(high))
    return value


class UnavailableLog:
    """Logs once when an entity the integration needs goes unavailable, and once when it is back.

    Home Assistant quality scale, log-when-unavailable: one info line each way,
    nothing on the updates in between. "unknown" is a value that is missing for
    now, not a lost entity, so it is not logged.
    """

    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger
        self._down: set[str] = set()

    def check(self, what: str, entity_id: str, state: State | None) -> None:
        """what: whose entity it is, for the log line (e.g. "Living temperature sensor")."""
        down = state is None or state.state == STATE_UNAVAILABLE
        if down and entity_id not in self._down:
            self._down.add(entity_id)
            self._logger.info("%s %s is unavailable", what, entity_id)
        elif not down and entity_id in self._down:
            self._down.discard(entity_id)
            self._logger.info("%s %s is available again", what, entity_id)
