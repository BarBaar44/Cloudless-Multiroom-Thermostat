"""Small Home Assistant helpers shared by the integration's modules."""

from __future__ import annotations

import logging
from datetime import datetime

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import State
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
