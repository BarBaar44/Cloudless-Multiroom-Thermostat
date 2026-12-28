"""No heat request into closed valves (#186).

While the heat source is asked to heat, the TRVs are watched. When none of them
is open for longer than a delay, the heat request stops, so the boiler doesn't
fire into a closed circuit. A room without TRVs always has an open radiator, so
a house with one never stops. A TRV counts as closed when it says it isn't
heating (`hvac_action` idle or off) or reports a valve opening of 10 % or less;
a TRV that says neither counts as open, so an unknown never stops the heating.

No Home Assistant imports, so it is unit testable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Final

CLOSED_ACTIONS: Final = ("idle", "off")
# Valve opening attributes some TRVs put on their climate entity
POSITION_ATTRS: Final = ("valve_position", "position", "pi_heating_demand")
CLOSED_AT_OR_BELOW: Final = 10.0  # % : about closed on a Sonoff TRVZB (#209)


def valve_reading(attrs: dict[str, Any]) -> tuple[float | None, bool | None]:
    """A TRV's valve: (opening in %, open). None for what the TRV doesn't say."""
    for key in POSITION_ATTRS:
        value = attrs.get(key)
        if isinstance(value, int | float):
            return float(value), not float(value) <= CLOSED_AT_OR_BELOW
    action = attrs.get("hvac_action")
    return None, action not in CLOSED_ACTIONS if action else None


def trv_closed(attrs: dict[str, Any]) -> bool:
    """A TRV that says it doesn't let water through."""
    return valve_reading(attrs)[1] is False


@dataclass
class ValveGuard:
    """Whether every valve has been closed for too long while heat is asked."""

    closed_since: float | None = None
    stopped: bool = False
    closed_trvs: list[str] = field(default_factory=list)

    def update(self, asked: bool, open_path: bool, closed: list[str], now: float, delay_s: float) -> bool:
        """True while the heat request must stop. Clears as soon as a valve opens or nothing is asked."""
        if not asked or open_path:
            self.closed_since, self.stopped, self.closed_trvs = None, False, []
            return False
        if self.closed_since is None:
            self.closed_since = now
        self.closed_trvs = closed
        self.stopped = now - self.closed_since >= delay_s
        return self.stopped

    def due_in(self, now: float, delay_s: float) -> float | None:
        """Seconds until the guard would stop the request, to check again then."""
        if self.closed_since is None or self.stopped:
            return None
        return max(0.0, self.closed_since + delay_s - now)
