"""What's missing (#311): tell the user what a missing or silent piece costs, once it matters.

Instead of asking for every optional sensor up front, the integration raises a
repair when something it would use is missing or has gone quiet, saying what
it blocks. Nothing is changed automatically: the fixable ones ask for the
entity in the repair itself, the rest point at the device.

- no outdoor temperature sensor while the learning features are on: warm-ups
  all land in one outdoor band, and comfort times and the heating curve can't
  follow the weather;
- no flame sensor while the learning features are on: warm-ups can't tell
  burning from pumping;
- anything the heating uses that is gone or unavailable, in two repairs:
  what it needs to heat (heat source, its switches and flow setpoint, room
  temperature sensors; an error) and the rest (TRVs and their inputs, window
  sensors, floor heating pumps and their return sensors, presence; a
  warning). Room sensors and TRVs also count when they haven't reported for
  hours.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Final

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.helpers import issue_registry as ir

from .const import (
    CONF_CH_SWITCH,
    CONF_EXT_SELECT,
    CONF_EXT_TEMP,
    CONF_FLOW_MODE_SWITCH,
    CONF_FLOW_SETPOINT,
    CONF_HEAT_SOURCE_ENTITY,
    CONF_LEARN_FLAME,
    CONF_LEARN_OUTDOOR,
    CONF_PRESENCE,
    CONF_PUMP,
    CONF_PUMP_RETURN,
    CONF_SOURCE_CONTROL,
    CONF_SOURCE_ROOM_TEMP,
    CONF_TEMP_SENSOR,
    CONF_TRVS,
    CONF_WINDOWS,
    DOMAIN,
)
from .features import FEATURE_LEARNING, FEATURE_PRESENCE, FEATURE_WINDOWS

if TYPE_CHECKING:
    from .controller import HeatingController

DOWN_AFTER: Final = timedelta(minutes=30)  # a restart or a short drop is not worth a repair
SILENT_AFTER: Final = timedelta(hours=6)  # longer than any sensor's regular report interval
CHECK_EVERY: Final = timedelta(minutes=15)

# Repair key -> (learning option it asks for, entity domain, device class)
FIXABLE: Final[dict[str, tuple[str, str, str | None]]] = {
    "no_outdoor": (CONF_LEARN_OUTDOOR, "sensor", "temperature"),
    "no_flame": (CONF_LEARN_FLAME, "binary_sensor", None),
}


def issue_id(key: str, entry_id: str) -> str:
    return f"{key}_{entry_id}"


def missing_learning(ctl: HeatingController) -> list[str]:
    """Learning inputs that are missing while the learning features are on."""
    if not ctl.feature(FEATURE_LEARNING):
        return []
    settings = ctl.settings
    out = []
    if not settings.get(CONF_LEARN_OUTDOOR):
        out.append("no_outdoor")
    telemetry = ctl.diyless
    if not settings.get(CONF_LEARN_FLAME) and (telemetry is None or telemetry.entity_for(CONF_LEARN_FLAME) is None):
        out.append("no_flame")
    return out


def _inputs(ctl: HeatingController) -> list[tuple[str, str, bool, bool]]:
    """(what, entity, needed to heat, reports regularly) for every entity the heating uses."""
    settings = ctl.settings
    out: list[tuple[str, str, bool, bool]] = []

    def add(what: str, entity_id: Any, critical: bool, regular: bool = False) -> None:
        if entity_id:
            out.append((what, str(entity_id), critical, regular))

    add("Heat source", settings.get(CONF_HEAT_SOURCE_ENTITY), True)
    add("Central heating switch", settings.get(CONF_CH_SWITCH), True)
    if ctl.flow.enabled:
        add("Flow setpoint", settings.get(CONF_FLOW_SETPOINT), True)
        add("Flow setpoint mode switch", settings.get(CONF_FLOW_MODE_SWITCH), True)
    add("Room temperature input", settings.get(CONF_SOURCE_ROOM_TEMP), False)
    add("Room temperature mode", settings.get(CONF_SOURCE_CONTROL), False)
    if ctl.feature(FEATURE_PRESENCE):
        add("Presence", settings.get(CONF_PRESENCE), False)
    windows = ctl.feature(FEATURE_WINDOWS)
    for room in ctl.rooms.values():
        cfg = room.config
        add(f"{room.name} temperature sensor", cfg.get(CONF_TEMP_SENSOR), True, regular=True)
        for trv in cfg.get(CONF_TRVS) or []:
            add(f"{room.name} TRV", trv, False, regular=True)
        for number in cfg.get(CONF_EXT_TEMP) or []:
            add(f"{room.name} TRV external temperature input", number, False)
        for select in cfg.get(CONF_EXT_SELECT) or []:
            add(f"{room.name} TRV external sensor select", select, False)
        for window in (cfg.get(CONF_WINDOWS) or []) if windows else []:
            add(f"{room.name} window sensor", window, False)
        _add_pump(add, room.name, cfg)
    return out


def _add_pump(add: Callable[..., None], name: str, cfg: dict[str, Any]) -> None:
    """A floor heating pump, and its return sensor only while there is a pump (#324)."""
    if cfg.get(CONF_PUMP):
        add(f"{name} floor heating pump", cfg[CONF_PUMP], False)
        add(f"{name} pump return temperature", cfg.get(CONF_PUMP_RETURN), False)


def _hours(age: timedelta) -> str:
    minutes = age.total_seconds() / 60
    return f"{minutes:.0f} min" if minutes < 90 else f"{minutes / 60:.0f} h"


def not_working(ctl: HeatingController, now: datetime) -> tuple[list[str], list[str]]:
    """Lines for the inputs not working: (needed to heat, the rest).

    Not found; unavailable (a temperature sensor also unknown) for DOWN_AFTER;
    or, for room temperature sensors and TRVs, which report on their own all
    the time, quiet for SILENT_AFTER. Other entities only report on a change,
    so quiet says nothing about them.
    """
    critical: list[str] = []
    other: list[str] = []
    seen: set[str] = set()
    for what, entity_id, needed, regular in _inputs(ctl):
        if entity_id in seen:
            continue
        seen.add(entity_id)
        state = ctl.hass.states.get(entity_id)
        bad = (
            (STATE_UNAVAILABLE, STATE_UNKNOWN) if regular and entity_id.startswith("sensor.") else (STATE_UNAVAILABLE,)
        )
        reason = None
        if state is None:
            reason = "not found"
        elif state.state in bad and now - state.last_changed >= DOWN_AFTER:
            reason = f"{state.state} for {_hours(now - state.last_changed)}"
        elif regular and now - state.last_reported >= SILENT_AFTER:
            reason = f"quiet for {_hours(now - state.last_reported)}"
        if reason:
            (critical if needed else other).append(f"- {what}: {entity_id} ({reason})")
    return critical, other


def update_repairs(ctl: HeatingController, now: datetime) -> None:
    """Raise a repair for each missing piece, and take it away once it's there."""
    hass, entry = ctl.hass, ctl.entry
    wanted = set(missing_learning(ctl))
    for key, (option, _domain, _class) in FIXABLE.items():
        if key not in wanted:
            ir.async_delete_issue(hass, DOMAIN, issue_id(key, entry.entry_id))
            continue
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id(key, entry.entry_id),
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key=key,
            translation_placeholders={"system": entry.title},
            data={"entry_id": entry.entry_id, "key": key, "option": option},
        )
    _shadow_repairs(ctl)
    critical, other = not_working(ctl, now)
    for key, lines, severity in (
        ("heating_inputs", critical, ir.IssueSeverity.ERROR),
        ("other_inputs", other, ir.IssueSeverity.WARNING),
    ):
        if not lines:
            ir.async_delete_issue(hass, DOMAIN, issue_id(key, entry.entry_id))
            continue
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id(key, entry.entry_id),
            is_fixable=False,
            severity=severity,
            translation_key=key,
            translation_placeholders={"system": entry.title, "inputs": "\n".join(lines)},
        )


SHADOW_LEARNING: Final = "shadow_learning"
SHADOW_READY: Final = "shadow_ready"

_MISSING_TEXT: Final = {
    "no_heating_sensor": "Nothing says when your heating is on: add a CH active or burner flame sensor on the learning page",
    "learning_off": "The learning features are off: switch them on, so warm-ups are learned",
}


def _shadow_repairs(ctl: HeatingController) -> None:
    """In shadow mode: what is still missing for Control, or a repair that switches to it (#312)."""
    hass, entry = ctl.hass, ctl.entry
    shadow = ctl.shadow
    state = shadow.readiness() if shadow is not None else None
    for key in (SHADOW_LEARNING, SHADOW_READY):
        wanted = state is not None and state["ready"] == (key == SHADOW_READY)
        if not wanted:
            ir.async_delete_issue(hass, DOMAIN, issue_id(key, entry.entry_id))
    if state is None:
        return
    if state["ready"]:
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id(SHADOW_READY, entry.entry_id),
            is_fixable=True,
            severity=ir.IssueSeverity.WARNING,
            translation_key=SHADOW_READY,
            translation_placeholders={"system": entry.title},
            data={"entry_id": entry.entry_id, "key": SHADOW_READY},
        )
        return
    lines = [f"- {_MISSING_TEXT[key]}" for key in state["missing"]]
    lines += [f"- {r['room']}: {r['warm_ups']} of {state['needed']} warm-ups learned" for r in state["rooms"]]
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id(SHADOW_LEARNING, entry.entry_id),
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=SHADOW_LEARNING,
        translation_placeholders={"system": entry.title, "missing": "\n".join(lines)},
    )
