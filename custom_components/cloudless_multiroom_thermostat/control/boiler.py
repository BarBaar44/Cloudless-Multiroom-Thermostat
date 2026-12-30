"""What the integration knows about the boiler: its entities and its minimum output."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..const import (
    CONF_FLOW_SETPOINT,
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_DHW,
    CONF_LEARN_FLAME,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_KD,
    CONF_LEARN_KI,
    CONF_LEARN_KP,
    CONF_LEARN_MAX_CH,
    CONF_LEARN_OUTDOOR,
    CONF_LEARN_RETURN,
    CONF_LEARN_WATER,
)
from ..util import to_float

if TYPE_CHECKING:
    from ..controller import HeatingController


def boiler_entities(ctl: HeatingController) -> dict[str, str]:
    """The boiler entities the integration knows, for the card's Boiler view (#343) and the overview card (#411).

    From the learning page (an empty field falls back to the DIYLess telemetry)
    and the flow setpoint of Flow from the integration. A climate flow setpoint
    (DIYLess manual) has no number to draw: the requested flow sensor stands in.
    """

    def learned(key: str) -> str | None:
        if ctl.learning is not None:
            return ctl.learning._entity(key)
        return ctl.settings.get(key) or None

    setpoint = ctl.settings.get(CONF_FLOW_SETPOINT) or None
    if setpoint is not None and setpoint.split(".")[0] not in ("number", "sensor", "input_number"):
        setpoint = None
    found = {
        "flow_temp": learned(CONF_LEARN_WATER),
        "return_temp": learned(CONF_LEARN_RETURN),
        "flow_setpoint": setpoint or learned(CONF_LEARN_FLOW_REQUEST),
        # The overview card (#411) also runs without a card configuration
        "boiler": learned(CONF_LEARN_CH_ACTIVE),
        "hot_water": learned(CONF_LEARN_DHW),
        "flame": learned(CONF_LEARN_FLAME),
        "flow_limit": learned(CONF_LEARN_MAX_CH),
        "outdoor": learned(CONF_LEARN_OUTDOOR),
        # The boiler thermostat's PID, for the settings behind Boiler PID on that card
        "kp": learned(CONF_LEARN_KP),
        "ki": learned(CONF_LEARN_KI),
        "kd": learned(CONF_LEARN_KD),
    }
    return {key: str(entity_id) for key, entity_id in found.items() if entity_id}


def boiler_min_power(ctl: HeatingController) -> float | None:
    """The boiler's minimum output in kW as learned or set on the learning page; None while unknown."""
    if ctl.learning is None:
        return None
    return to_float(ctl.learning.values.get("boiler_min_power", (None, {}))[0])
