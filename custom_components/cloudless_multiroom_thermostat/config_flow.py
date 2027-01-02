"""Config flow: the heating system, its options, and rooms as subentries."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any, Final, Literal

import probatio as vol
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryData,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector

from .const import (
    AWAY_MODES,
    CONF_AWAY_MODE,
    CONF_BUFFER,
    CONF_BYPASS,
    CONF_CH_SWITCH,
    CONF_COMFORT_FALLBACK,
    CONF_DRIVES_SOURCE,
    CONF_ECO_TEMP,
    CONF_EMITTER_KW,
    CONF_EXT_SELECT,
    CONF_EXT_TEMP,
    CONF_FLOW_CONTROL,
    CONF_FLOW_FLOOR_RETURN,
    CONF_FLOW_KD,
    CONF_FLOW_KI,
    CONF_FLOW_KP,
    CONF_FLOW_MAX,
    CONF_FLOW_MIN,
    CONF_FLOW_MODE_SWITCH,
    CONF_FLOW_SETPOINT,
    CONF_GUIDED_START,
    CONF_HEARTBEAT_MIN,
    CONF_HEAT_SOURCE_ENTITY,
    CONF_HEAT_SOURCE_FOUND,
    CONF_HEAT_SOURCE_TYPE,
    CONF_HYSTERESIS,
    CONF_INITIAL_SCHEDULE,
    CONF_LEARN_AUTO_APPLY,
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_COMFORT_WEEKDAY,
    CONF_LEARN_COMFORT_WEEKEND,
    CONF_LEARN_CURVE,
    CONF_LEARN_DHW,
    CONF_LEARN_DHW_RATE,
    CONF_LEARN_DHW_SETPOINT,
    CONF_LEARN_DIYLESS,
    CONF_LEARN_EARLY_STOP,
    CONF_LEARN_FLAME,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_GAS,
    CONF_LEARN_GAS_AFTER6,
    CONF_LEARN_GAS_BEFORE6,
    CONF_LEARN_INTEGRAL,
    CONF_LEARN_KD,
    CONF_LEARN_KI,
    CONF_LEARN_KP,
    CONF_LEARN_MAX_CAPACITY,
    CONF_LEARN_MAX_CH,
    CONF_LEARN_MEMBER_ID,
    CONF_LEARN_MIN_MODULATION,
    CONF_LEARN_MIN_POWER,
    CONF_LEARN_OUTDOOR,
    CONF_LEARN_PEOPLE,
    CONF_LEARN_RETURN,
    CONF_LEARN_ROOM,
    CONF_LEARN_WATER,
    CONF_LEARN_WEATHER,
    CONF_MANUAL_HOURS,
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_MODE,
    CONF_NO_SCHEDULE_TEMP,
    CONF_OFF_TEMP,
    CONF_PRESENCE,
    CONF_PUMP,
    CONF_PUMP_OVERRUN,
    CONF_PUMP_RETURN,
    CONF_PUMP_RUN,
    CONF_ROOM_NAME,
    CONF_SIDEBAR,
    CONF_SKIP_UNCHANGED,
    CONF_SOURCE_CONTROL,
    CONF_SOURCE_ROOM_TEMP,
    CONF_STEP,
    CONF_TAKES_EXCESS,
    CONF_TEMP_SENSOR,
    CONF_TRV_BY_HAND,
    CONF_TRVS,
    CONF_VALVE_DELAY_MIN,
    CONF_VALVE_EXERCISE,
    CONF_VALVE_GUARD,
    CONF_WARM_TEMP,
    CONF_WINDOW_CLOSE_DELAY,
    CONF_WINDOW_OPEN_DELAY,
    CONF_WINDOWS,
    CURVE_BANDS,
    DEFAULT_AWAY_MODE,
    DEFAULT_BUFFER,
    DEFAULT_COMFORT_FALLBACK,
    DEFAULT_COMFORT_WEEKDAY,
    DEFAULT_COMFORT_WEEKEND,
    DEFAULT_DRIVES_SOURCE,
    DEFAULT_ECO_TEMP,
    DEFAULT_FLOW_FLOOR_RETURN,
    DEFAULT_FLOW_KD,
    DEFAULT_FLOW_KI,
    DEFAULT_FLOW_KP,
    DEFAULT_FLOW_MAX,
    DEFAULT_FLOW_MIN,
    DEFAULT_HEARTBEAT_MIN,
    DEFAULT_HYSTERESIS,
    DEFAULT_INITIAL_SCHEDULE,
    DEFAULT_MANUAL_HOURS,
    DEFAULT_MAX_TEMP,
    DEFAULT_MIN_TEMP,
    DEFAULT_NO_SCHEDULE_TEMP,
    DEFAULT_OFF_TEMP,
    DEFAULT_SKIP_UNCHANGED,
    DEFAULT_STEP,
    DEFAULT_TRV_BY_HAND,
    DEFAULT_VALVE_DELAY_MIN,
    DEFAULT_VALVE_GUARD,
    DEFAULT_WARM_TEMP,
    DEFAULT_WEEK_CHOICE,
    DEFAULT_WINDOW_CLOSE_DELAY,
    DEFAULT_WINDOW_OPEN_DELAY,
    DOCS_LEARNING_URL,
    DOCS_SHADOW_URL,
    DOMAIN,
    FOUND_OTHER,
    HEAT_SOURCE_CLIMATE,
    HEAT_SOURCE_OTGW,
    HEAT_SOURCE_SWITCH,
    HEAT_SOURCE_TYPES,
    MODE_CONTROL,
    MODE_SHADOW,
    MODES,
    PRESET_ECO,
    PRESET_WARM,
    SCHEDULING_OFF_CHOICE,
    SUBENTRY_ROOM,
    curve_key,
)
from .discovery import FoundSource, free_areas, heat_sources, learning_suggestions, room_suggestions
from .diyless import diyless_mac
from .features import (
    FEATURE_LEARNING,
    FEATURE_PRESENCE,
    FEATURE_SUN,
    FEATURE_WINDOWS,
    FEATURES,
    feature_on,
)
from .sun import (
    CONF_SUN_CHECK_DELAY,
    CONF_SUN_COLD_BELOW,
    CONF_SUN_CONDITIONS,
    CONF_SUN_DARK_BELOW,
    CONF_SUN_FORECAST,
    CONF_SUN_HOLD,
    CONF_SUN_LUX,
    CONF_SUN_MILD_ABOVE,
    CONF_SUN_ROOMS,
    CONF_SUN_WINDOW_END,
    CONF_SUN_WINDOW_START,
    DEFAULT_SUN_CHECK_DELAY,
    DEFAULT_SUN_COLD_BELOW,
    DEFAULT_SUN_CONDITIONS,
    DEFAULT_SUN_DARK_BELOW,
    DEFAULT_SUN_HOLD,
    DEFAULT_SUN_MILD_ABOVE,
    DEFAULT_SUN_WINDOW_END,
    DEFAULT_SUN_WINDOW_START,
    SUN_CONDITIONS,
)

if TYPE_CHECKING:
    from . import CMTConfigEntry

DEFAULT_TITLE = "Heating"

# Collapsed form sections (#308): fields with good defaults stay out of sight
SECTION_ADVANCED = "advanced"
SECTION_FLOW = "flow"
SECTION_PUMP = "pump"  # floor heating pump (#324): out of sight for radiator-only rooms
SECTIONS = (SECTION_ADVANCED, SECTION_FLOW, SECTION_PUMP)


def _section(fields: dict[Any, Any], collapsed: bool = True) -> section:
    return section(vol.Schema(fields), {"collapsed": collapsed})


def flatten(user_input: dict[str, Any]) -> dict[str, Any]:
    """Form input with its sections taken apart: settings are stored flat."""
    flat = {k: v for k, v in user_input.items() if k not in SECTIONS}
    for name in SECTIONS:
        flat.update(user_input.get(name) or {})
    return flat


def nest(schema: vol.Schema, values: dict[str, Any]) -> dict[str, Any]:
    """Flat values put into the schema's sections, for suggested values."""
    nested = dict(values)
    for key, val in schema.schema.items():
        if isinstance(val, section):
            inner = {str(k) for k in val.schema.schema}
            nested[str(key)] = {k: v for k, v in values.items() if k in inner}
    return nested


def field_names(schema: vol.Schema) -> set[str]:
    """Every field of a schema, inside sections too."""
    names: set[str] = set()
    for key, val in schema.schema.items():
        names |= field_names(val.schema) if isinstance(val, section) else {str(key)}
    return names


def cleared_fields(schema: vol.Schema, values: dict[str, Any]) -> set[str]:
    """Optional fields the form showed that came back empty (#572).

    An emptied field is left out of the input, so merging over the stored
    settings would keep the old value. Fields the form didn't show stay.
    """
    names: set[str] = set()
    for key, val in schema.schema.items():
        if isinstance(val, section):
            names |= cleared_fields(val.schema, values)
        elif isinstance(key, vol.Optional) and key.default is vol.UNDEFINED and values.get(str(key)) in (None, ""):
            names.add(str(key))
    return names


def _temp(minimum: float, maximum: float, step: float = 0.5) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement="°C",
        )
    )


def _seconds() -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0, max=3600, step=1, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="s"
        )
    )


def _entities(domain: str | list[str], multiple: bool = False, **kwargs: Any) -> selector.EntitySelector:
    config = selector.EntitySelectorConfig(domain=domain, multiple=multiple)
    config.update(kwargs)  # type: ignore[typeddict-item]
    return selector.EntitySelector(config)


def heat_source_schema(source_type: str, flow_open: bool = False, gains: bool = True) -> vol.Schema:
    """Entities and tuning that depend on the heat source type.

    Flow from the integration and its tuning sit in a section, collapsed
    unless it is on.
    """
    if source_type == HEAT_SOURCE_SWITCH:
        return vol.Schema(
            {
                vol.Required(CONF_HEAT_SOURCE_ENTITY): _entities(["switch", "input_boolean"]),
                vol.Required(CONF_HYSTERESIS, default=DEFAULT_HYSTERESIS): _temp(0.1, 2.0, 0.1),
            }
        )
    source = (
        _entities("climate", integration="opentherm_gw") if source_type == HEAT_SOURCE_OTGW else _entities("climate")
    )
    fields: dict[Any, Any] = {
        vol.Required(CONF_HEAT_SOURCE_ENTITY): source,
        vol.Optional(CONF_CH_SWITCH): _entities(["switch", "input_boolean"]),
    }
    if source_type == HEAT_SOURCE_CLIMATE:
        fields[vol.Optional(CONF_SOURCE_ROOM_TEMP)] = _entities("number")
        fields[vol.Optional(CONF_SOURCE_CONTROL)] = _entities("select")
    fields[vol.Required(SECTION_FLOW)] = _section(flow_schema(source_type, gains), collapsed=not flow_open)
    return vol.Schema(fields)


GAINS: Final = (CONF_FLOW_KP, CONF_FLOW_KI, CONF_FLOW_KD)


def _gain(maximum: float, step: float | Literal["any"]) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=maximum, step=step, mode=selector.NumberSelectorMode.BOX)
    )


def flow_schema(source_type: str, gains: bool = True) -> dict[Any, Any]:
    """Flow from the integration (#82): the switch, where the flow setpoint goes, the limit and the gains."""
    fields: dict[Any, Any] = {vol.Required(CONF_FLOW_CONTROL, default=False): selector.BooleanSelector()}
    if source_type == HEAT_SOURCE_CLIMATE:
        fields[vol.Optional(CONF_FLOW_SETPOINT)] = _entities(["number", "input_number", "climate"])
        fields[vol.Optional(CONF_FLOW_MODE_SWITCH)] = _entities(["switch", "input_boolean"])
    fields.update(
        {
            vol.Required(CONF_FLOW_MAX, default=DEFAULT_FLOW_MAX): _temp(25, 80),
            vol.Required(CONF_FLOW_KP, default=DEFAULT_FLOW_KP): _gain(500, 0.5),
            vol.Required(CONF_FLOW_KI, default=DEFAULT_FLOW_KI): _gain(5, "any"),
            vol.Required(CONF_FLOW_KD, default=DEFAULT_FLOW_KD): _gain(100000, "any"),
            vol.Required(CONF_FLOW_FLOOR_RETURN, default=DEFAULT_FLOW_FLOOR_RETURN): selector.BooleanSelector(),
            vol.Required(CONF_FLOW_MIN, default=DEFAULT_FLOW_MIN): _temp(0, 60),
        }
    )
    if not gains:
        fields = {k: v for k, v in fields.items() if str(k) not in GAINS}
    return fields


# Optional heat source fields: left empty on the form, they are stored as None (cleared).
OPTIONAL_SOURCE_FIELDS = (
    CONF_CH_SWITCH,
    CONF_SOURCE_ROOM_TEMP,
    CONF_SOURCE_CONTROL,
    CONF_FLOW_SETPOINT,
    CONF_FLOW_MODE_SWITCH,
)


def source_fields() -> set[str]:
    """Every setting that belongs to the heat source, over all types."""
    names = {CONF_HEAT_SOURCE_TYPE}
    for source_type in HEAT_SOURCE_TYPES:
        names |= field_names(heat_source_schema(source_type))
    return names


def carried_over(current: dict[str, Any], source_type: str) -> dict[str, Any]:
    """Current heat source settings that still fit the type picked on reconfigure.

    The entity only stays for the same type: a relay is no thermostat, and the
    OTGW form only offers OpenTherm Gateway climates.
    """
    fields = field_names(heat_source_schema(source_type))
    if source_type != current.get(CONF_HEAT_SOURCE_TYPE):
        fields.discard(CONF_HEAT_SOURCE_ENTITY)
    return {k: v for k, v in current.items() if k in fields and v is not None}


def replace_source(
    entry: CMTConfigEntry, source_type: str, values: dict[str, Any], fields: set[str]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """New entry data and options: every heat source setting replaced by the form's.

    Settings of the old type that the new one has no field for go, so their
    defaults apply again (no hysteresis on a thermostat, no flow on a relay).
    """
    old = source_fields()
    for optional in OPTIONAL_SOURCE_FIELDS:
        if optional in fields:
            values.setdefault(optional, None)  # cleared really clears
    data = {k: v for k, v in entry.data.items() if k not in old} | {CONF_HEAT_SOURCE_TYPE: source_type} | values
    options = {k: v for k, v in entry.options.items() if k not in old}
    return data, options


PRESENCE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_PRESENCE): _entities(
            ["binary_sensor", "input_boolean", "person", "zone", "group", "device_tracker"]
        ),
        vol.Required(CONF_AWAY_MODE, default=DEFAULT_AWAY_MODE): selector.SelectSelector(
            selector.SelectSelectorConfig(options=AWAY_MODES, translation_key=CONF_AWAY_MODE)
        ),
    }
)

MODE_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(options=MODES, translation_key=CONF_MODE, mode=selector.SelectSelectorMode.LIST)
)

SETTINGS_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_OFF_TEMP, default=DEFAULT_OFF_TEMP): _temp(5, 16),
        vol.Required(CONF_NO_SCHEDULE_TEMP, default=DEFAULT_NO_SCHEDULE_TEMP): _temp(5, 21),
        vol.Required(CONF_SKIP_UNCHANGED, default=DEFAULT_SKIP_UNCHANGED): selector.BooleanSelector(),
        vol.Required(CONF_HEARTBEAT_MIN, default=DEFAULT_HEARTBEAT_MIN): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=5, max=240, step=5, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="min"
            )
        ),
        vol.Required(CONF_VALVE_GUARD, default=DEFAULT_VALVE_GUARD): selector.BooleanSelector(),
        vol.Required(CONF_VALVE_EXERCISE, default=False): selector.BooleanSelector(),
        vol.Required(CONF_VALVE_DELAY_MIN, default=DEFAULT_VALVE_DELAY_MIN): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1, max=60, step=1, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="min"
            )
        ),
    }
)


# One check for every form that takes a heat source or radiator valves (#573)
def heat_sources_in_use(hass: HomeAssistant, own: str | None = None) -> set[str]:
    """The heat sources of every heating system, without the entry `own`."""
    return {
        source
        for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
        if entry.entry_id != own and (source := {**entry.data, **entry.options}.get(CONF_HEAT_SOURCE_ENTITY))
    }


def _is_cloudless(hass: HomeAssistant, entity_id: str) -> bool:
    entry = er.async_get(hass).async_get(entity_id)
    return entry is not None and entry.platform == DOMAIN


def heat_source_errors(hass: HomeAssistant, source: str, own: str | None = None) -> dict[str, str]:
    """Why a heat source cannot be used, on its form field. `own` is the system being changed."""
    rooms = [
        sub.data
        for entry in hass.config_entries.async_entries(DOMAIN)
        for sub in entry.subentries.values()
        if sub.subentry_type == SUBENTRY_ROOM
    ]
    if source in heat_sources_in_use(hass, own):
        error = "already_configured"  # two systems would fight over it
    elif _is_cloudless(hass, source):
        error = "heat_source_is_cloudless"
    elif any(source in (room.get(CONF_TRVS) or []) for room in rooms):
        error = "heat_source_is_trv"
    else:
        return {}
    return {CONF_HEAT_SOURCE_ENTITY: error}


def trv_errors(hass: HomeAssistant, data: dict[str, Any], heat_source: str | None = None) -> dict[str, str]:
    """A thermostat that is no radiator valve: it would get the room's target, or pass it round in a circle.

    ``heat_source`` is the one of a system still being set up.
    """
    sources = heat_sources_in_use(hass) | {heat_source}
    chosen = data.get(CONF_TRVS) or []
    if any(trv in sources for trv in chosen):
        return {CONF_TRVS: "trv_is_heat_source"}
    if any(_is_cloudless(hass, trv) for trv in chosen):
        return {CONF_TRVS: "trv_is_cloudless"}
    return {}


def other_room_trvs(hass: HomeAssistant, own_id: str | None = None) -> dict[str, list[str]]:
    """The TRVs of every room but `own_id`, over all heating systems."""
    return {
        sub.title: list(sub.data.get(CONF_TRVS) or [])
        for entry in hass.config_entries.async_entries(DOMAIN)
        for sub in entry.subentries.values()
        if sub.subentry_type == SUBENTRY_ROOM and sub.subentry_id != own_id
    }


class CloudlessMultiroomThermostatFlow(ConfigFlow, domain=DOMAIN):
    """Create a heating system."""

    VERSION = 1
    MINOR_VERSION = 2  # 1.2: the experimental settings are called learning settings

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._room: dict[str, Any] = {}
        self._found: list[FoundSource] = []
        self._preselect: dict[str, Any] = {}

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: CMTConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_ROOM: RoomSubentryFlow}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: CMTConfigEntry) -> OptionsFlow:
        return SettingsOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Name, and the heat source: one that was found (#310), or its type for the form as before."""
        if self.hass.config.units.temperature_unit != UnitOfTemperature.CELSIUS:
            return self.async_abort(reason="fahrenheit")
        if user_input is None:
            self._found = heat_sources(self.hass, heat_sources_in_use(self.hass))
        if user_input is not None:
            self._data[CONF_NAME] = user_input[CONF_NAME]
            if CONF_HEAT_SOURCE_FOUND not in user_input:
                self._data[CONF_HEAT_SOURCE_TYPE] = user_input[CONF_HEAT_SOURCE_TYPE]
                return await self.async_step_heat_source()
            picked = next((f for f in self._found if f.entity_id == user_input[CONF_HEAT_SOURCE_FOUND]), None)
            if picked is None:
                return await self.async_step_heat_source_type()
            # Preselected only: the heat source form shows it all and the user saves it
            self._data[CONF_HEAT_SOURCE_TYPE] = picked.source_type
            self._preselect = {CONF_HEAT_SOURCE_ENTITY: picked.entity_id, **picked.fields}
            return await self.async_step_heat_source()
        if self._found:
            options = [selector.SelectOptionDict(value=f.entity_id, label=f.label(self.hass)) for f in self._found] + [
                selector.SelectOptionDict(value=FOUND_OTHER, label=FOUND_OTHER)
            ]
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema(
                    {
                        vol.Required(CONF_NAME, default=DEFAULT_TITLE): selector.TextSelector(),
                        # No default: what was found is offered, never picked for the user
                        vol.Required(CONF_HEAT_SOURCE_FOUND): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=options,
                                translation_key=CONF_HEAT_SOURCE_FOUND,
                                mode=selector.SelectSelectorMode.LIST,
                            )
                        ),
                    }
                ),
            )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NAME, default=DEFAULT_TITLE): selector.TextSelector(),
                    vol.Required(CONF_HEAT_SOURCE_TYPE, default=HEAT_SOURCE_CLIMATE): selector.SelectSelector(
                        selector.SelectSelectorConfig(options=HEAT_SOURCE_TYPES, translation_key=CONF_HEAT_SOURCE_TYPE)
                    ),
                }
            ),
        )

    async def async_step_heat_source_type(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Something else than what was found: the heat source type, as without a find."""
        if user_input is not None:
            self._data[CONF_HEAT_SOURCE_TYPE] = user_input[CONF_HEAT_SOURCE_TYPE]
            return await self.async_step_heat_source()
        return self.async_show_form(
            step_id="heat_source_type",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HEAT_SOURCE_TYPE, default=HEAT_SOURCE_CLIMATE): selector.SelectSelector(
                        selector.SelectSelectorConfig(options=HEAT_SOURCE_TYPES, translation_key=CONF_HEAT_SOURCE_TYPE)
                    ),
                }
            ),
        )

    async def async_step_heat_source(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self.source == SOURCE_RECONFIGURE:
            return await self._reconfigure_source(user_input)
        errors: dict[str, str] = {}
        if user_input is not None and not (
            errors := heat_source_errors(self.hass, user_input[CONF_HEAT_SOURCE_ENTITY])
        ):
            self._data.update(flatten(user_input))
            return await self.async_step_room()
        schema = heat_source_schema(self._data[CONF_HEAT_SOURCE_TYPE])
        values = flatten(user_input) if user_input is not None else self._preselect
        return self.async_show_form(
            step_id="heat_source",
            data_schema=self.add_suggested_values_to_schema(schema, nest(schema, values)),
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Another heat source, or another type of it (#363). Rooms and other settings stay."""
        entry = self._get_reconfigure_entry()
        current = {**entry.data, **entry.options}
        if user_input is not None:
            source_type = user_input[CONF_HEAT_SOURCE_TYPE]
            self._data[CONF_HEAT_SOURCE_TYPE] = source_type
            self._preselect = carried_over(current, source_type)
            if source_type != current[CONF_HEAT_SOURCE_TYPE]:
                found = heat_sources(self.hass, heat_sources_in_use(self.hass, entry.entry_id))
                if pick := next((f for f in found if f.source_type == source_type), None):
                    self._preselect |= {CONF_HEAT_SOURCE_ENTITY: pick.entity_id, **pick.fields}
            return await self.async_step_heat_source()
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_HEAT_SOURCE_TYPE, default=current[CONF_HEAT_SOURCE_TYPE]
                    ): selector.SelectSelector(
                        selector.SelectSelectorConfig(options=HEAT_SOURCE_TYPES, translation_key=CONF_HEAT_SOURCE_TYPE)
                    ),
                }
            ),
        )

    async def _reconfigure_source(self, user_input: dict[str, Any] | None) -> ConfigFlowResult:
        """The heat source form for the type picked; saving replaces every heat source setting."""
        entry = self._get_reconfigure_entry()
        source_type = self._data[CONF_HEAT_SOURCE_TYPE]
        schema = heat_source_schema(source_type, flow_open=bool(self._preselect.get(CONF_FLOW_CONTROL)))
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = heat_source_errors(self.hass, user_input[CONF_HEAT_SOURCE_ENTITY], entry.entry_id)
            if not errors:
                data, options = replace_source(entry, source_type, flatten(user_input), field_names(schema))
                # A running system has an update listener that reloads it, and asking for
                # a reload as well is deprecated. One that failed to start has none.
                finish = self.async_update_and_abort if entry.update_listeners else self.async_update_reload_and_abort
                return finish(entry, data=data, options=options)
        values = flatten(user_input) if user_input is not None else self._preselect
        return self.async_show_form(
            step_id="heat_source",
            data_schema=self.add_suggested_values_to_schema(schema, nest(schema, values)),
            errors=errors,
        )

    # The first room: setup asks only for the heat source and one room.
    async def async_step_room(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = flatten({**user_input, CONF_ROOM_NAME: user_input[CONF_ROOM_NAME].strip()})
            errors = validate_room(user_input)
            if not user_input[CONF_ROOM_NAME]:
                errors[CONF_ROOM_NAME] = "name_required"
            if not errors:
                user_input[CONF_STEP] = float(user_input[CONF_STEP])
                self._room.update(user_input)
                return await self.async_step_room_sensors()
        return self.async_show_form(
            step_id="room",
            data_schema=self.add_suggested_values_to_schema(ROOM_SCHEMA, nest(ROOM_SCHEMA, user_input or {})),
            errors=errors,
        )

    async def async_step_room_sensors(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        other = ""
        if user_input is not None:
            flat = flatten(user_input)
            errors = validate_pump(flat) or trv_errors(self.hass, flat, self._data.get(CONF_HEAT_SOURCE_ENTITY))
            if not errors:
                errors, other = validate_trvs(flat, other_room_trvs(self.hass))
            if not errors:
                self._room.update(flat)
                return await self.async_step_room_schedule()
        suggested = flatten(user_input) if user_input is not None else {}
        suggested = suggested or room_suggestions(
            self.hass,
            self._room[CONF_ROOM_NAME],
            heat_sources_in_use(self.hass) | {self._data[CONF_HEAT_SOURCE_ENTITY]},
        )
        schema = sensors_schema(windows=False, pump_open=bool(suggested.get(CONF_PUMP)))
        return self.async_show_form(
            step_id="room_sensors",
            data_schema=self.add_suggested_values_to_schema(schema, nest(schema, suggested)),
            errors=errors,
            description_placeholders={"room": self._room[CONF_ROOM_NAME], "other": other},
        )

    async def async_step_room_schedule(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            self._room[CONF_INITIAL_SCHEDULE] = user_input[CONF_INITIAL_SCHEDULE]
            return await self.async_step_start()
        return self.async_show_form(
            step_id="room_schedule",
            data_schema=initial_schedule_schema(),
            description_placeholders={"room": self._room[CONF_ROOM_NAME]},
        )

    async def async_step_start(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The last question: Control now, or start in shadow mode (#312)."""
        if user_input is not None:
            room = dict(self._room)
            title = self._data.pop(CONF_NAME)
            options = self._learning_defaults()
            options[CONF_MODE] = user_input[CONF_MODE]
            if user_input[CONF_MODE] == MODE_SHADOW:
                # Started in shadow: gains come from the defaults and the PID advice, never asked
                self._data[CONF_GUIDED_START] = True
            return self.async_create_entry(
                title=title,
                data=self._data,
                options=options,
                subentries=[
                    ConfigSubentryData(
                        data=room, subentry_type=SUBENTRY_ROOM, title=room[CONF_ROOM_NAME], unique_id=None
                    )
                ],
            )
        return self.async_show_form(
            step_id="start",
            data_schema=vol.Schema({vol.Required(CONF_MODE, default=MODE_CONTROL): MODE_SELECTOR}),
            description_placeholders={"docs_url": DOCS_SHADOW_URL},
        )

    def _learning_defaults(self) -> dict[str, Any]:
        """A new system starts with learning on, observing only (#309).

        Fields fill from the heat source's own device, like the learning page
        does. Nothing that writes is turned on: Apply PID advice automatically
        and the heating curve stay off. Existing systems keep what they have.
        """
        source = self._data.get(CONF_HEAT_SOURCE_ENTITY)
        diyless = diyless_mac(self.hass, source) is not None
        options: dict[str, Any] = {FEATURE_LEARNING: True}
        if diyless:
            options[CONF_LEARN_DIYLESS] = True
        if self.hass.states.get("zone.home"):
            options[CONF_LEARN_PEOPLE] = "zone.home"
        options.update(learning_suggestions(self.hass, None if diyless else source))
        return options


def initial_schedule_schema() -> vol.Schema:
    """The default week, or scheduling off."""
    options = [DEFAULT_WEEK_CHOICE, SCHEDULING_OFF_CHOICE]
    return vol.Schema(
        {
            vol.Required(CONF_INITIAL_SCHEDULE, default=DEFAULT_INITIAL_SCHEDULE): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=options,
                    translation_key=CONF_INITIAL_SCHEDULE,
                    mode=selector.SelectSelectorMode.LIST,
                )
            )
        }
    )


def learning_schema(rooms: dict[str, str], diyless: bool = False) -> vol.Schema:
    """Entities for the learning features; everything optional.

    With a DIYLess thermostat as the heat source, one switch reads its boiler
    telemetry over MQTT and feeds the fields left empty.
    """
    room_options = [selector.SelectOptionDict(value=k, label=v) for k, v in rooms.items()]
    fields: dict[Any, Any] = {}
    if room_options:
        fields[vol.Required(CONF_LEARN_ROOM, default=room_options[0]["value"])] = selector.SelectSelector(
            selector.SelectSelectorConfig(options=room_options, mode=selector.SelectSelectorMode.DROPDOWN)
        )
    fields.update(
        {
            vol.Required(CONF_LEARN_COMFORT_WEEKDAY, default=DEFAULT_COMFORT_WEEKDAY): selector.TimeSelector(),
            vol.Required(CONF_LEARN_COMFORT_WEEKEND, default=DEFAULT_COMFORT_WEEKEND): selector.TimeSelector(),
        }
    )
    if diyless:
        fields[vol.Required(CONF_LEARN_DIYLESS, default=True)] = selector.BooleanSelector()
    fields.update(
        {
            vol.Optional(CONF_LEARN_OUTDOOR): _entities("sensor", device_class="temperature"),
            vol.Optional(CONF_LEARN_WEATHER): _entities("weather"),
            vol.Optional(CONF_LEARN_PEOPLE): _entities(["zone", "sensor"]),
            vol.Optional(CONF_LEARN_GAS): _entities("sensor"),
            vol.Optional(CONF_LEARN_FLAME): _entities("binary_sensor"),
            vol.Optional(CONF_LEARN_DHW): _entities("binary_sensor"),
            vol.Optional(CONF_LEARN_CH_ACTIVE): _entities("binary_sensor"),
            vol.Optional(CONF_LEARN_DHW_RATE): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.001,
                    max=0.1,
                    step=0.001,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="m³/min",
                )
            ),
            vol.Optional(CONF_LEARN_WATER): _entities("sensor"),
            vol.Optional(CONF_LEARN_RETURN): _entities("sensor"),
            vol.Optional(CONF_LEARN_MAX_CH): _entities(["sensor", "number", "input_number"]),
            vol.Optional(CONF_LEARN_FLOW_REQUEST): _entities("sensor"),
            vol.Optional(CONF_LEARN_MEMBER_ID): _entities("sensor"),
            vol.Optional(CONF_LEARN_MAX_CAPACITY): _entities("sensor"),
            vol.Optional(CONF_LEARN_MIN_MODULATION): _entities("sensor"),
            vol.Optional(CONF_LEARN_MIN_POWER): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=40,
                    step=0.1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="kW",
                )
            ),
            vol.Optional(CONF_LEARN_DHW_SETPOINT): _entities("sensor"),
            vol.Optional(CONF_LEARN_KP): _entities("number"),
            vol.Optional(CONF_LEARN_KI): _entities("number"),
            vol.Optional(CONF_LEARN_KD): _entities("number"),
            vol.Optional(CONF_LEARN_INTEGRAL): _entities("sensor"),
            vol.Required(CONF_LEARN_AUTO_APPLY, default=False): selector.BooleanSelector(),
            vol.Required(CONF_LEARN_EARLY_STOP, default=False): selector.BooleanSelector(),
            vol.Required(CONF_LEARN_CURVE, default=False): selector.BooleanSelector(),
            vol.Optional(CONF_LEARN_GAS_BEFORE6): _entities("sensor"),
            vol.Optional(CONF_LEARN_GAS_AFTER6): _entities("sensor"),
        }
    )
    return vol.Schema(_with_curve(fields))


def _with_curve(fields: dict[Any, Any]) -> dict[Any, Any]:
    """Your flow limit per outdoor band, right after the heating curve switch."""
    out: dict[Any, Any] = {}
    for key, value in fields.items():
        out[key] = value
        if key == CONF_LEARN_CURVE:
            for band in CURVE_BANDS:
                out[vol.Optional(curve_key(band))] = selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=25, max=80, step=0.5, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="°C"
                    )
                )
    return out


class SettingsOptionsFlow(OptionsFlow):
    """A menu: system settings, Features, and a page per feature that is on and has settings."""

    def __init__(self) -> None:
        self._options: dict[str, Any] = {}
        self._pages: list[str] = []

    @property
    def _current(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options, **self._options}

    def _on(self, key: str) -> bool:
        rooms = [sub.data for sub in self.config_entry.subentries.values() if sub.subentry_type == SUBENTRY_ROOM]
        return feature_on(self._current, rooms, key)

    async def _save(self, changes: dict[str, Any]) -> ConfigFlowResult:
        self._options.update(changes)
        if self._pages:
            step: Callable[[], Awaitable[ConfigFlowResult]] = getattr(self, f"async_step_{self._pages.pop(0)}")
            return await step()
        return self.async_create_entry(data={**self.config_entry.options, **self._options})

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        menu = ["settings", "mode", "features"]
        if self._on(FEATURE_PRESENCE):
            menu.append("presence")
        if self._on(FEATURE_SUN):
            menu.append("sun_assist")
        if self._on(FEATURE_LEARNING):
            menu.append("learning")
        return self.async_show_menu(step_id="init", menu_options=menu)

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        current = self._current
        source = heat_source_schema(
            current[CONF_HEAT_SOURCE_TYPE], flow_open=bool(current.get(CONF_FLOW_CONTROL)), gains=asks_gains(current)
        )
        menu = {vol.Required(CONF_SIDEBAR, default=True): selector.BooleanSelector()}
        schema = vol.Schema({**source.schema, **SETTINGS_SCHEMA.schema, **menu})
        errors: dict[str, str] = {}
        values = current
        if user_input is not None:
            changes = flatten(user_input)
            fields = field_names(schema)
            errors = heat_source_errors(self.hass, changes[CONF_HEAT_SOURCE_ENTITY], self.config_entry.entry_id)
            if not errors:
                for optional in OPTIONAL_SOURCE_FIELDS:
                    if optional in fields:
                        changes.setdefault(optional, None)  # cleared really clears
                return await self._save(changes)
            values = changes  # what was filled in stays
        return self.async_show_form(
            step_id="settings",
            data_schema=self.add_suggested_values_to_schema(
                schema, nest(schema, {k: v for k, v in values.items() if v is not None})
            ),
            errors=errors,
        )

    async def async_step_mode(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Control or Shadow (#282): one switch for the whole system."""
        if user_input is not None:
            return await self._save({CONF_MODE: user_input[CONF_MODE]})
        return self.async_show_form(
            step_id="mode",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MODE, default=self._current.get(CONF_MODE) or MODE_CONTROL): MODE_SELECTOR,
                }
            ),
            description_placeholders={"docs_url": DOCS_SHADOW_URL},
        )

    async def async_step_features(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            was = {key: self._on(key) for key in FEATURES}
            changes = {key: bool(user_input[key]) for key in FEATURES}
            # A feature switched on that needs settings opens its page next
            if changes[FEATURE_PRESENCE] and (not was[FEATURE_PRESENCE] or not self._current.get(CONF_PRESENCE)):
                self._pages.append("presence")
            if changes[FEATURE_SUN] and (not was[FEATURE_SUN] or not self._current.get(CONF_SUN_FORECAST)):
                self._pages.append("sun_assist")
            if changes[FEATURE_LEARNING] and not was[FEATURE_LEARNING]:
                self._pages.append("learning")
            return await self._save(changes)
        schema = vol.Schema({vol.Required(key): selector.BooleanSelector() for key in FEATURES})
        return self.async_show_form(
            step_id="features",
            data_schema=self.add_suggested_values_to_schema(schema, {key: self._on(key) for key in FEATURES}),
            description_placeholders={"docs_url": DOCS_LEARNING_URL},
        )

    async def async_step_sun_assist(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Sun assist settings live here, never in the card."""
        if user_input is not None:
            changes = dict(user_input)
            changes.setdefault(CONF_SUN_LUX, None)  # cleared really clears
            changes.setdefault(CONF_SUN_MILD_ABOVE, None)
            changes[CONF_SUN_CHECK_DELAY] = int(changes[CONF_SUN_CHECK_DELAY])
            return await self._save(changes)
        rooms = [
            selector.SelectOptionDict(value=sub.subentry_id, label=sub.title)
            for sub in self.config_entry.subentries.values()
            if sub.subentry_type == SUBENTRY_ROOM
        ]
        schema = vol.Schema(
            {
                vol.Required(CONF_SUN_FORECAST): _entities("weather"),
                vol.Required(CONF_SUN_CONDITIONS, default=DEFAULT_SUN_CONDITIONS): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=SUN_CONDITIONS, multiple=True, translation_key=CONF_SUN_CONDITIONS
                    )
                ),
                vol.Required(CONF_SUN_ROOMS, default=[]): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=rooms, multiple=True)
                ),
                vol.Optional(CONF_SUN_MILD_ABOVE): _temp(-10, 30),
                vol.Required(CONF_SUN_HOLD, default=DEFAULT_SUN_HOLD): _temp(5, 21),
                vol.Required(CONF_SUN_WINDOW_START, default=DEFAULT_SUN_WINDOW_START): selector.TimeSelector(),
                vol.Required(CONF_SUN_WINDOW_END, default=DEFAULT_SUN_WINDOW_END): selector.TimeSelector(),
                vol.Required(CONF_SUN_COLD_BELOW, default=DEFAULT_SUN_COLD_BELOW): _temp(5, 25),
                vol.Optional(CONF_SUN_LUX): _entities("sensor", device_class="illuminance"),
                vol.Required(CONF_SUN_DARK_BELOW, default=DEFAULT_SUN_DARK_BELOW): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=100000, step=1, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="lx"
                    )
                ),
                vol.Required(CONF_SUN_CHECK_DELAY, default=DEFAULT_SUN_CHECK_DELAY): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=15, max=420, step=15, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="min"
                    )
                ),
            }
        )
        current = self._current
        known = {room["value"] for room in rooms}  # a removed room drops off the list
        current = {**current, CONF_SUN_ROOMS: [r for r in current.get(CONF_SUN_ROOMS) or [] if r in known]}
        if CONF_SUN_MILD_ABOVE not in current:  # first time: suggest the default, can be cleared
            current = {**current, CONF_SUN_MILD_ABOVE: DEFAULT_SUN_MILD_ABOVE}
        return self.async_show_form(
            step_id="sun_assist",
            data_schema=self.add_suggested_values_to_schema(
                schema, {k: v for k, v in current.items() if v is not None}
            ),
        )

    async def async_step_presence(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return await self._save(dict(user_input))
        current = self._current
        return self.async_show_form(
            step_id="presence",
            data_schema=self.add_suggested_values_to_schema(
                PRESENCE_SCHEMA, {k: v for k, v in current.items() if v is not None}
            ),
        )

    async def async_step_learning(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        rooms = {
            sub.subentry_id: sub.title
            for sub in self.config_entry.subentries.values()
            if sub.subentry_type == SUBENTRY_ROOM
        }
        current = self._current
        source = current.get(CONF_HEAT_SOURCE_ENTITY)
        diyless = diyless_mac(self.hass, source) is not None
        schema = learning_schema(rooms, diyless)
        if user_input is not None:
            cleared = dict.fromkeys(cleared_fields(schema, user_input))  # cleared fields really clear
            return await self._save({**user_input, **cleared})
        suggested = {k: v for k, v in current.items() if v is not None}
        if CONF_LEARN_PEOPLE not in current and self.hass.states.get("zone.home"):
            suggested[CONF_LEARN_PEOPLE] = "zone.home"
        # Fields never set yet get the entity that fits from the heat source's own
        # device (#308). A cleared field stays cleared; a DIYLess fills its own.
        for key, entity_id in learning_suggestions(self.hass, None if diyless else source).items():
            if key not in current:
                suggested[key] = entity_id
        if suggested.get(CONF_LEARN_ROOM) not in rooms:
            suggested.pop(CONF_LEARN_ROOM, None)
        return self.async_show_form(
            step_id="learning",
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            description_placeholders={"docs_url": DOCS_LEARNING_URL},
        )


# Step 1: name and temperature settings
ROOM_ADVANCED: dict[Any, Any] = {
    vol.Required(CONF_BUFFER, default=DEFAULT_BUFFER): _temp(0, 3, 0.1),
    vol.Required(CONF_MIN_TEMP, default=DEFAULT_MIN_TEMP): _temp(5, 30),
    vol.Required(CONF_MAX_TEMP, default=DEFAULT_MAX_TEMP): _temp(5, 35),
    vol.Required(CONF_STEP, default=str(DEFAULT_STEP)): selector.SelectSelector(
        selector.SelectSelectorConfig(options=["0.1", "0.5", "1.0"])
    ),
    vol.Optional(CONF_FLOW_KP): _gain(500, 0.5),
    vol.Optional(CONF_FLOW_KI): _gain(5, "any"),
    vol.Optional(CONF_FLOW_KD): _gain(100000, "any"),
    vol.Required(CONF_MANUAL_HOURS, default=DEFAULT_MANUAL_HOURS): selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0, max=24, step=0.5, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="h"
        )
    ),
    vol.Required(CONF_COMFORT_FALLBACK, default=DEFAULT_COMFORT_FALLBACK): selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0, max=240, step=15, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="min"
        )
    ),
    vol.Required(CONF_TAKES_EXCESS, default=False): selector.BooleanSelector(),
    vol.Optional(CONF_EMITTER_KW): selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0.1, max=20, step=0.1, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="kW"
        )
    ),
}


def room_schema(gains: bool = True) -> vol.Schema:
    """Step 1 of a room; without the PID gains for a system started in shadow mode (#312)."""
    advanced = ROOM_ADVANCED if gains else {k: v for k, v in ROOM_ADVANCED.items() if str(k) not in GAINS}
    return vol.Schema(
        {
            vol.Required(CONF_ROOM_NAME): selector.TextSelector(),
            vol.Required(CONF_ECO_TEMP, default=DEFAULT_ECO_TEMP): _temp(5, 30),
            vol.Required(CONF_WARM_TEMP, default=DEFAULT_WARM_TEMP): _temp(5, 30),
            vol.Required(CONF_DRIVES_SOURCE, default=DEFAULT_DRIVES_SOURCE): selector.BooleanSelector(),
            vol.Required(SECTION_ADVANCED): _section(advanced),
        }
    )


ROOM_SCHEMA = room_schema()


def asks_gains(settings: dict[str, Any]) -> bool:
    """A system started in shadow mode never asks for PID gains: defaults, then the PID advice (#312)."""
    return not settings.get(CONF_GUIDED_START)


# Step 2: sensors and valves; window fields only with the Windows feature on
def pump_schema() -> dict[Any, Any]:
    """The room's floor heating pump (#324)."""
    return {
        vol.Optional(CONF_PUMP): _entities(["switch", "input_boolean"]),
        vol.Optional(CONF_PUMP_OVERRUN): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0, max=60, step=1, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="min"
            )
        ),
        vol.Optional(CONF_PUMP_RETURN): _entities("sensor", device_class="temperature"),
        vol.Required(CONF_PUMP_RUN, default=False): selector.BooleanSelector(),
    }


def sensors_schema(windows: bool, pump_open: bool = False) -> vol.Schema:
    fields: dict[Any, Any] = {
        vol.Required(CONF_TEMP_SENSOR): _entities("sensor", device_class="temperature"),
        vol.Optional(CONF_TRVS, default=[]): _entities("climate", multiple=True),
        vol.Optional(CONF_EXT_TEMP, default=[]): _entities("number", multiple=True),
        vol.Optional(CONF_EXT_SELECT, default=[]): _entities("select", multiple=True),
        vol.Required(CONF_TRV_BY_HAND, default=DEFAULT_TRV_BY_HAND): selector.BooleanSelector(),
        vol.Required(CONF_BYPASS, default=False): selector.BooleanSelector(),
    }
    if windows:
        fields.update(
            {
                vol.Optional(CONF_WINDOWS, default=[]): _entities(["binary_sensor", "input_boolean"], multiple=True),
                vol.Required(CONF_WINDOW_OPEN_DELAY, default=DEFAULT_WINDOW_OPEN_DELAY): _seconds(),
                vol.Required(CONF_WINDOW_CLOSE_DELAY, default=DEFAULT_WINDOW_CLOSE_DELAY): _seconds(),
            }
        )
    # Closed unless the room has a pump: most rooms have radiators only
    fields[vol.Required(SECTION_PUMP)] = _section(pump_schema(), collapsed=not pump_open)
    return vol.Schema(fields)


def validate_pump(data: dict[str, Any]) -> dict[str, str]:
    """With a pump: exactly one of overrun minutes (0: no overrun) or return temperature sensor (#324)."""
    if not data.get(CONF_PUMP):
        return {}
    if (data.get(CONF_PUMP_OVERRUN) is not None) == bool(data.get(CONF_PUMP_RETURN)):
        return {"base": "pump_overrun_one"}
    return {}


def validate_trvs(data: dict[str, Any], others: dict[str, list[str]]) -> tuple[dict[str, str], str]:
    """A TRV belongs to one room: two rooms would keep setting it to their own target (#551).

    ``others`` maps each other room to its TRVs. Returns the form error and the room that has one.
    """
    chosen = set(data.get(CONF_TRVS) or [])
    for name, trvs in others.items():
        if chosen.intersection(trvs):
            return {"base": "trv_in_other_room"}, name
    return {}, ""


def validate_room(data: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    low, high = float(data[CONF_MIN_TEMP]), float(data[CONF_MAX_TEMP])
    if low >= high:
        errors[CONF_MAX_TEMP] = "max_below_min"
    for key in (CONF_ECO_TEMP, CONF_WARM_TEMP):
        if not low <= float(data[key]) <= high:
            errors[key] = "preset_out_of_range"
    return errors


CONF_AREA_CHOICE = "area_choice"


class RoomSubentryFlow(ConfigSubentryFlow):
    """Add or edit a room in two steps: room and temperatures, then sensors."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._cleared: set[str] = set()  # emptied on step 1
        self._editing = False
        self._area_id: str | None = None
        self._area_asked = False

    @property
    def _current(self) -> dict[str, Any]:
        """Stored room data when editing, else empty.

        Eco and Warm live in the schedule file; the form shows them from
        there and hands edits back through the room, which moves them on load.
        """
        if not self._editing:
            return {}
        sub = self._get_reconfigure_subentry()
        current = dict(sub.data)
        entry = self._get_entry()
        controller = getattr(entry, "runtime_data", None)
        store = getattr(controller, "schedules", None)
        temps = store.temperatures(sub.subentry_id) if store is not None else None
        for preset, key in ((PRESET_ECO, CONF_ECO_TEMP), (PRESET_WARM, CONF_WARM_TEMP)):
            if temps and temps.get(preset) is not None:
                current[key] = temps[preset]
        return current

    def _windows_on(self) -> bool:
        entry = self._get_entry()
        rooms = [sub.data for sub in entry.subentries.values() if sub.subentry_type == SUBENTRY_ROOM]
        return feature_on({**entry.data, **entry.options}, rooms, FEATURE_WINDOWS)

    def _name_taken(self, name: str) -> bool:
        own_id = self._get_reconfigure_subentry().subentry_id if self._editing else None
        return any(
            sub.subentry_type == SUBENTRY_ROOM and sub.subentry_id != own_id and sub.title.casefold() == name.casefold()
            for sub in self._get_entry().subentries.values()
        )

    # Step 1 -----------------------------------------------------------------
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        if not self._area_asked:
            rooms = [sub.title for sub in self._get_entry().subentries.values() if sub.subentry_type == SUBENTRY_ROOM]
            if areas := free_areas(self.hass, rooms):
                return await self.async_step_area(None, areas)
        return await self._room_step("user", user_input)

    async def async_step_area(
        self, user_input: dict[str, Any] | None = None, areas: dict[str, str] | None = None
    ) -> SubentryFlowResult:
        """Start from a Home Assistant area (#362), or from an empty room. Nothing is saved here."""
        if user_input is not None:
            self._area_asked = True
            area_id = user_input.get(CONF_AREA_CHOICE) or None
            if area_id:
                self._area_id = area_id
                name = ar.async_get(self.hass).async_get_area(area_id)
                if name is not None:
                    self._data[CONF_ROOM_NAME] = name.name
            return await self._room_step("user", None)
        options = [selector.SelectOptionDict(value=k, label=v) for k, v in (areas or {}).items()]
        schema = vol.Schema(
            {
                vol.Optional(CONF_AREA_CHOICE): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.DROPDOWN)
                )
            }
        )
        return self.async_show_form(step_id="area", data_schema=schema)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        self._editing = True
        return await self._room_step("reconfigure", user_input)

    async def _room_step(self, step_id: str, user_input: dict[str, Any] | None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_entry()
        schema = room_schema(asks_gains({**entry.data, **entry.options}))
        if user_input is not None:
            user_input = flatten({**user_input, CONF_ROOM_NAME: user_input[CONF_ROOM_NAME].strip()})
            errors = validate_room(user_input)
            if not user_input[CONF_ROOM_NAME]:
                errors[CONF_ROOM_NAME] = "name_required"
            elif self._name_taken(user_input[CONF_ROOM_NAME]):
                errors[CONF_ROOM_NAME] = "name_exists"
            if not errors:
                user_input[CONF_STEP] = float(user_input[CONF_STEP])
                self._data.update(user_input)
                self._cleared = cleared_fields(schema, user_input)
                return await self.async_step_sensors()
        values = user_input if user_input is not None else self._current or dict(self._data)
        if values:
            values = {**values, CONF_STEP: str(values.get(CONF_STEP, DEFAULT_STEP))}
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(schema, nest(schema, values)),
            errors=errors,
        )

    # Step 3 (Add room only) ---------------------------------------------------
    async def async_step_schedule(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """A new room never starts without a schedule: the default week, or scheduling off."""
        if user_input is not None:
            data = {**self._data, CONF_INITIAL_SCHEDULE: user_input[CONF_INITIAL_SCHEDULE]}
            return self.async_create_entry(title=data[CONF_ROOM_NAME], data=data)
        return self.async_show_form(
            step_id="schedule",
            data_schema=initial_schedule_schema(),
            description_placeholders={"room": self._data[CONF_ROOM_NAME]},
        )

    # Step 2 -----------------------------------------------------------------
    async def async_step_sensors(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        other = ""
        if user_input is not None:
            flat = flatten(user_input)
            errors = validate_pump(flat) or trv_errors(self.hass, flat)
            if not errors:
                own_id = self._get_reconfigure_subentry().subentry_id if self._editing else None
                errors, other = validate_trvs(flat, other_room_trvs(self.hass, own_id))
        if errors:
            suggested: dict[str, Any] = flatten(user_input or {})
        elif user_input is not None:
            # "area" was stored by an earlier version; drop it on edit. Fields
            # of a feature that is off (windows) aren't in the form: keep them.
            kept = dict(self._get_reconfigure_subentry().data) if self._editing else {}
            user_input = flatten(user_input)
            data = {**kept, **{k: v for k, v in self._data.items() if k != "area"}, **user_input}
            data.pop("area", None)
            # Cleared on either step really clears (overrun 0 is kept: no overrun)
            shown = sensors_schema(self._windows_on())
            for key in self._cleared | cleared_fields(shown, user_input):
                data.pop(key, None)
            title = data[CONF_ROOM_NAME]
            if self._editing:
                return self.async_update_and_abort(
                    self._get_entry(), self._get_reconfigure_subentry(), title=title, data=data
                )
            self._data = data
            return await self.async_step_schedule()
        else:
            # A new room gets its sensor and TRVs suggested from the area with its name (#308)
            suggested = self._current or room_suggestions(
                self.hass, self._data[CONF_ROOM_NAME], heat_sources_in_use(self.hass), self._area_id
            )
        schema = sensors_schema(self._windows_on(), pump_open=bool(suggested.get(CONF_PUMP)))
        return self.async_show_form(
            step_id="sensors",
            data_schema=self.add_suggested_values_to_schema(schema, nest(schema, suggested)),
            errors=errors,
            description_placeholders={"room": self._data[CONF_ROOM_NAME], "other": other},
        )
