"""Suggestions for the setup forms, from what Home Assistant already knows (#308, #310).

Everything here only fills in form fields the user then sees and saves; nothing
is stored or acted on. A field gets a suggestion only when exactly one entity
fits: a guess between two is no help and can be wrong. A search that fails is
logged and gives no suggestions, so the form still opens (#574).
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass, field
from functools import wraps
from typing import Any, Final, cast

from homeassistant.components.climate.const import HVACMode
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_CH_SWITCH,
    CONF_EXT_SELECT,
    CONF_EXT_TEMP,
    CONF_FLOW_MODE_SWITCH,
    CONF_FLOW_SETPOINT,
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_DHW,
    CONF_LEARN_DHW_SETPOINT,
    CONF_LEARN_FLAME,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_INTEGRAL,
    CONF_LEARN_KD,
    CONF_LEARN_KI,
    CONF_LEARN_KP,
    CONF_LEARN_MAX_CAPACITY,
    CONF_LEARN_MAX_CH,
    CONF_LEARN_MEMBER_ID,
    CONF_LEARN_MIN_MODULATION,
    CONF_LEARN_OUTDOOR,
    CONF_LEARN_RETURN,
    CONF_LEARN_WEATHER,
    CONF_SOURCE_CONTROL,
    CONF_SOURCE_ROOM_TEMP,
    CONF_TEMP_SENSOR,
    CONF_TRVS,
    DOMAIN,
    HEAT_SOURCE_CLIMATE,
    HEAT_SOURCE_OTGW,
)
from .diyless import diyless_mac

_LOGGER = logging.getLogger(__name__)
_WORD = re.compile(r"[a-z0-9]+")
_LIMITS: Final = frozenset({"bound", "upper", "lower"})
_SETTINGS: Final = frozenset({"enabled", "enable", "present", "transfer", "read", "write", "setpoint"})


def _or_nothing[**P, T](empty: Callable[[], Any]) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Give ``empty()`` when a search fails: suggestions must never block a form."""

    def wrap(search: Callable[P, T]) -> Callable[P, T]:
        @wraps(search)
        def run(*args: P.args, **kwargs: P.kwargs) -> T:
            try:
                return search(*args, **kwargs)
            except Exception:
                _LOGGER.exception("Could not search for suggestions; the form opens without them")
                return cast(T, empty())

        return run

    return wrap


class _Rule:
    """Which entity on the heat source device fills a learning field."""

    def __init__(
        self,
        domain: str,
        any_of: Iterable[set[str]],
        exclude: Iterable[str] = (),
        device_class: str | None = None,
    ) -> None:
        self.domain = domain
        self.any_of = [frozenset(words) for words in any_of]
        self.exclude = frozenset(exclude)
        self.device_class = device_class

    def fits(self, entry: er.RegistryEntry, words: set[str]) -> bool:
        if entry.domain != self.domain or words & self.exclude:
            return False
        if self.device_class and (entry.device_class or entry.original_device_class) != self.device_class:
            return False
        return any(group <= words for group in self.any_of)


# Names as thermostat.yaml (ESPHome), DIYLess and the OpenTherm Gateway give them
LEARNING_RULES: Final[dict[str, _Rule]] = {
    CONF_LEARN_FLAME: _Rule("binary_sensor", [{"flame"}]),
    CONF_LEARN_DHW: _Rule("binary_sensor", [{"dhw"}, {"hot", "water"}], {*_SETTINGS, "flame", "central", "ch"}),
    CONF_LEARN_CH_ACTIVE: _Rule(
        "binary_sensor",
        [{"central", "heating"}, {"ch"}],
        {*_SETTINGS, "dhw", "domestic", "maximum", "max", "compensation", "fault"},
    ),
    CONF_LEARN_RETURN: _Rule("sensor", [{"return"}], device_class="temperature"),
    CONF_LEARN_OUTDOOR: _Rule("sensor", [{"outside"}, {"outdoor"}], device_class="temperature"),
    CONF_LEARN_MAX_CH: _Rule("sensor", [{"maximum", "allowable"}, {"max", "ch", "setpoint"}], _LIMITS),
    CONF_LEARN_FLOW_REQUEST: _Rule("sensor", [{"requested", "flow"}, {"flow", "request"}]),
    CONF_LEARN_MEMBER_ID: _Rule("sensor", [{"member", "id"}]),
    CONF_LEARN_MAX_CAPACITY: _Rule("sensor", [{"maximum", "capacity"}, {"max", "capacity"}]),
    CONF_LEARN_MIN_MODULATION: _Rule("sensor", [{"minimum", "modulation"}, {"min", "modulation"}]),
    CONF_LEARN_DHW_SETPOINT: _Rule("sensor", [{"dhw", "setpoint"}, {"hot", "water", "setpoint"}], _LIMITS),
    CONF_LEARN_KP: _Rule("number", [{"kp"}]),
    CONF_LEARN_KI: _Rule("number", [{"ki"}]),
    CONF_LEARN_KD: _Rule("number", [{"kd"}]),
    CONF_LEARN_INTEGRAL: _Rule("sensor", [{"integral"}]),
}


def _words(entry: er.RegistryEntry) -> set[str]:
    text = " ".join(
        part
        for part in (entry.entity_id.split(".", 1)[1], entry.original_name, entry.name, entry.translation_key)
        if part
    )
    return set(_WORD.findall(text.lower()))


def _the_one(candidates: list[str]) -> str | None:
    return candidates[0] if len(candidates) == 1 else None


@_or_nothing(dict)
def learning_suggestions(hass: HomeAssistant, heat_source: str | None) -> dict[str, str]:
    """Learning fields filled from the entities on the heat source's own device."""
    suggestions: dict[str, str] = {}
    entities = er.async_get(hass)
    source = entities.async_get(heat_source) if heat_source else None
    if source is not None and source.device_id:
        siblings = [
            (entry, _words(entry))
            for entry in er.async_entries_for_device(entities, source.device_id)
            if entry.entity_id != heat_source
        ]
        for key, rule in LEARNING_RULES.items():
            if found := _the_one([entry.entity_id for entry, words in siblings if rule.fits(entry, words)]):
                suggestions[key] = found
    if weather := _the_one(hass.states.async_entity_ids("weather")):
        suggestions[CONF_LEARN_WEATHER] = weather
    return suggestions


def _area_entities(hass: HomeAssistant, area_id: str) -> list[er.RegistryEntry]:
    """Entities in an area: their own area, or their device's when they have none."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    found = {entry.entity_id: entry for entry in er.async_entries_for_area(entities, area_id)}
    for device in dr.async_entries_for_area(devices, area_id):
        for entry in er.async_entries_for_device(entities, device.id):
            if entry.area_id is None:
                found.setdefault(entry.entity_id, entry)
    return [entry for entry in found.values() if not entry.disabled_by and entry.platform != DOMAIN]


def _select_has_remote(hass: HomeAssistant, entity_id: str) -> bool:
    state = hass.states.get(entity_id)
    options = state.attributes.get("options", []) if state else []
    return any(("remote" in str(o).lower() or "external" in str(o).lower()) for o in options)


def free_areas(hass: HomeAssistant, room_names: Iterable[str]) -> dict[str, str]:
    """Area id to name for the areas no room is named after yet (#362), by name."""
    used = {name.casefold() for name in room_names}
    areas = {area.id: area.name for area in ar.async_get(hass).async_list_areas() if area.name.casefold() not in used}
    return dict(sorted(areas.items(), key=lambda item: item[1].casefold()))


def _can_be_trv(hass: HomeAssistant, entry: er.RegistryEntry) -> bool:
    """A thermostat that can heat and does not cool: not an air conditioner (#573)."""
    state = hass.states.get(entry.entity_id)
    # The registry still knows the modes of a valve that is asleep or unavailable
    modes = (state and state.attributes.get("hvac_modes")) or (entry.capabilities or {}).get("hvac_modes") or []
    return HVACMode.HEAT in modes and not {HVACMode.COOL, HVACMode.HEAT_COOL} & set(modes)


@_or_nothing(dict)
def room_suggestions(
    hass: HomeAssistant, room_name: str, heat_sources: Collection[str], area_id: str | None = None
) -> dict[str, Any]:
    """Room sensor and TRVs from the area picked at Add room, else the area with the room's name."""
    registry = ar.async_get(hass)
    area = registry.async_get_area(area_id) if area_id else registry.async_get_area_by_name(room_name)
    if area is None:
        return {}
    in_area = _area_entities(hass, area.id)
    trvs = sorted(
        entry.entity_id
        for entry in in_area
        if entry.domain == "climate" and entry.entity_id not in heat_sources and _can_be_trv(hass, entry)
    )
    entities = er.async_get(hass)
    trv_devices = {dev for trv in trvs if (entry := entities.async_get(trv)) and (dev := entry.device_id)}
    on_trvs = [
        (entry, _words(entry))
        for device_id in trv_devices
        for entry in er.async_entries_for_device(entities, device_id)
        if not entry.disabled_by
    ]
    suggestions: dict[str, Any] = {}
    # A TRV's own sensor sits on the radiator and reads warm: only a sensor of its own
    if sensor := _the_one(
        [
            entry.entity_id
            for entry in in_area
            if entry.domain == "sensor"
            and (entry.device_class or entry.original_device_class) == "temperature"
            and entry.device_id not in trv_devices
        ]
    ):
        suggestions[CONF_TEMP_SENSOR] = sensor
    if trvs:
        suggestions[CONF_TRVS] = trvs
        ext = sorted(
            entry.entity_id
            for entry, words in on_trvs
            if entry.domain == "number" and {"external", "remote"} & words and {"temperature", "temp"} & words
        )
        if ext:
            suggestions[CONF_EXT_TEMP] = ext
        selects = sorted(
            entry.entity_id
            for entry, _ in on_trvs
            if entry.domain == "select" and _select_has_remote(hass, entry.entity_id)
        )
        if selects:
            suggestions[CONF_EXT_SELECT] = selects
    return suggestions


# ---------------------------------------------------------------- heat sources (#310)
KIND_OTGW: Final = "OpenTherm Gateway"
KIND_DIYLESS: Final = "DIYLess"
KIND_EMS_ESP: Final = "EMS-ESP"
KIND_THERMOSTAT_YAML: Final = "ESPHome thermostat.yaml"
_EMS_ESP: Final = re.compile(r"ems[-_ ]?esp", re.IGNORECASE)

# Entities on the thermostat's own device, by the names thermostat.yaml and EMS-ESP give them
_FLOW_SETPOINT = _Rule("number", [{"flow", "setpoint"}], {"max", "maximum", "mode", *_LIMITS})
_FLOW_MODE = _Rule("switch", [{"flow", "setpoint", "mode"}])
_CH_ENABLE = _Rule("switch", [{"central", "heating", "enabled"}, {"ch", "enable"}])
_REMOTE_TEMP = _Rule("number", [{"remotetemp"}, {"remote", "temp"}, {"remote", "temperature"}])
_CONTROL = _Rule("select", [{"control"}])


@dataclass(frozen=True)
class FoundSource:
    """A heat source recognised at setup: shown as a choice, used only when the user picks it."""

    kind: str
    entity_id: str
    source_type: str
    fields: dict[str, str] = field(default_factory=dict)

    def label(self, hass: HomeAssistant) -> str:
        state = hass.states.get(self.entity_id)
        name = state.attributes.get("friendly_name") if state else None
        return f"{self.kind}: {name} ({self.entity_id})" if name else f"{self.kind}: {self.entity_id}"


def _is_ems_esp(entry: er.RegistryEntry, device: Any) -> bool:
    texts: list[str | None] = [entry.unique_id, entry.entity_id]
    if device is not None:
        texts += [device.manufacturer, device.model, device.name]
        # Another integration's identifier can have any number of parts (#574)
        texts += [str(part) for identifier in device.identifiers for part in identifier[1:]]
    return any(_EMS_ESP.search(text) for text in texts if text)


def _on_device(siblings: list[tuple[er.RegistryEntry, set[str]]], rules: dict[str, _Rule]) -> dict[str, str]:
    """Fields filled from the device's entities, each only when exactly one fits."""
    out: dict[str, str] = {}
    for key, rule in rules.items():
        if found := _the_one([entry.entity_id for entry, words in siblings if rule.fits(entry, words)]):
            out[key] = found
    return out


@_or_nothing(list)
def heat_sources(hass: HomeAssistant, taken: Iterable[str] = ()) -> list[FoundSource]:
    """The supported heat sources Home Assistant knows, not in use by another heating system.

    Only ones recognised for sure: an OpenTherm Gateway climate, a DIYLess
    thermostat (its MAC), an EMS-ESP climate, and an ESPHome climate with the
    flow setpoint of thermostat.yaml on its device. Any other climate stays
    for "Something else": it could be a TRV.
    """
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    used = set(taken)
    found: list[FoundSource] = []
    for entry in sorted(entities.entities.values(), key=lambda e: e.entity_id):
        if entry.domain != "climate" or entry.disabled_by or entry.platform == DOMAIN or entry.entity_id in used:
            continue
        device = devices.async_get(entry.device_id) if entry.device_id else None
        siblings = (
            [(e, _words(e)) for e in er.async_entries_for_device(entities, entry.device_id) if not e.disabled_by]
            if entry.device_id
            else []
        )
        if entry.platform == "opentherm_gw":
            found.append(FoundSource(KIND_OTGW, entry.entity_id, HEAT_SOURCE_OTGW))
        elif diyless_mac(hass, entry.entity_id):
            found.append(FoundSource(KIND_DIYLESS, entry.entity_id, HEAT_SOURCE_CLIMATE))
        elif _is_ems_esp(entry, device):
            fields = _on_device(siblings, {CONF_SOURCE_ROOM_TEMP: _REMOTE_TEMP, CONF_SOURCE_CONTROL: _CONTROL})
            found.append(FoundSource(KIND_EMS_ESP, entry.entity_id, HEAT_SOURCE_CLIMATE, fields))
        elif entry.platform == "esphome":
            fields = _on_device(
                siblings,
                {CONF_FLOW_SETPOINT: _FLOW_SETPOINT, CONF_FLOW_MODE_SWITCH: _FLOW_MODE, CONF_CH_SWITCH: _CH_ENABLE},
            )
            if CONF_FLOW_SETPOINT in fields:
                found.append(FoundSource(KIND_THERMOSTAT_YAML, entry.entity_id, HEAT_SOURCE_CLIMATE, fields))
    return found
