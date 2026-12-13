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
- a room temperature sensor or TRV that hasn't reported for hours.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Final

from homeassistant.helpers import issue_registry as ir

from .const import CONF_LEARN_FLAME, CONF_LEARN_OUTDOOR, CONF_TEMP_SENSOR, CONF_TRVS, DOMAIN
from .features import FEATURE_LEARNING

if TYPE_CHECKING:
    from .controller import HeatingController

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


def silent(ctl: HeatingController, now: datetime) -> list[tuple[str, str, float | None]]:
    """(what, entity, hours since it last reported) of room sensors and TRVs gone quiet; None: not there."""
    out: list[tuple[str, str, float | None]] = []
    for room in ctl.rooms.values():
        inputs = [(f"{room.name} temperature sensor", room.config[CONF_TEMP_SENSOR])]
        inputs += [(f"{room.name} TRV", trv) for trv in room.config.get(CONF_TRVS) or []]
        for what, entity_id in inputs:
            state = ctl.hass.states.get(entity_id)
            if state is None:
                out.append((what, entity_id, None))
            elif (age := now - state.last_reported) >= SILENT_AFTER:
                out.append((what, entity_id, age.total_seconds() / 3600))
    return out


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
    quiet = silent(ctl, now)
    if not quiet:
        ir.async_delete_issue(hass, DOMAIN, issue_id("silent_inputs", entry.entry_id))
        return
    lines = "\n".join(
        f"- {what}: {entity_id} ({'not found' if hours is None else f'{hours:.0f} h'})"
        for what, entity_id, hours in quiet
    )
    ir.async_create_issue(
        hass,
        DOMAIN,
        issue_id("silent_inputs", entry.entry_id),
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="silent_inputs",
        translation_placeholders={"system": entry.title, "inputs": lines},
    )
