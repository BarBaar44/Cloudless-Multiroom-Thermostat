"""Cloudless Multiroom Thermostat: multi-room heating from one heat source."""

from __future__ import annotations

import logging
import os
from collections.abc import Callable, Coroutine, Mapping
from typing import Any

import probatio as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_CORE_CONFIG_UPDATE, Platform, UnitOfTemperature
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ConfigEntryError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ECO_TEMP,
    CONF_HEAT_SOURCE_ENTITY,
    CONF_INITIAL_SCHEDULE,
    CONF_LEARN_DIYLESS,
    CONF_LEARNING,
    CONF_WARM_TEMP,
    DEFAULT_ECO_TEMP,
    DEFAULT_WARM_TEMP,
    DEFAULT_WEEK_CHOICE,
    DOMAIN,
    SCHEDULING_OFF_CHOICE,
    SERVICE_EXPORT_LEARNING_DATA,
    SERVICE_GET_LEARNING_HISTORY,
    SERVICE_RESUME_SCHEDULES,
    SERVICE_SET_ALL_OFF,
    SERVICE_SET_GUEST_MODE,
    SERVICE_SET_PRESETS,
    SERVICE_SUSPEND_SCHEDULES,
)
from .control.remote_temp import remote_issue_id
from .control.source import source_issue_ids
from .control.switches import async_release_left_switches
from .control.trvs import trv_issue_id
from .control.valves import valves_issue_id
from .controller import HeatingController
from .diyless import DiylessTelemetry, diyless_mac
from .exercise import ValveExercise
from .frontend import async_remove_frontend, async_setup_frontend
from .missing import missing_issue_ids
from .panel import async_update_panel
from .room_store import RoomStore
from .schedule import SCHEDULING_OFF, SCHEDULING_ON, default_week, one_block_week
from .schedule_store import ScheduleStore
from .scheduler import issue_ids
from .shadow import async_remove_shadow
from .util import guard

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.CLIMATE,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.EVENT,
    Platform.BUTTON,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type CMTConfigEntry = ConfigEntry[HeatingController]


ENTRY_IDS_SCHEMA = {vol.Optional("config_entry_id"): vol.All(cv.ensure_list, [cv.string])}

EXPORT_SCHEMA = vol.Schema(
    {
        **ENTRY_IDS_SCHEMA,
        vol.Optional("days", default=14): vol.All(vol.Coerce(int), vol.Range(min=1, max=365)),
        vol.Optional("house_type"): cv.string,
        vol.Optional("build_year"): vol.All(vol.Coerce(int), vol.Range(min=1500, max=2100)),
        vol.Optional("radiators"): cv.string,
        vol.Optional("boiler"): cv.string,
    }
)

LEARNING_HISTORY_KINDS = ["warm_ups", "nights", "heat_up", "hold", "heating_curve", "gas_days"]
LEARNING_HISTORY_SCHEMA = vol.Schema(
    {
        **ENTRY_IDS_SCHEMA,
        vol.Required("kind"): vol.In(LEARNING_HISTORY_KINDS),
        # 0: everything in the file
        vol.Optional("days", default=14): vol.All(vol.Coerce(int), vol.Range(min=0, max=3660)),
    }
)

SET_PRESETS_SCHEMA = vol.Schema(
    {
        **ENTRY_IDS_SCHEMA,
        vol.Optional("presets"): [
            vol.Schema(
                {
                    vol.Optional("id"): cv.string,
                    vol.Required("name"): cv.string,
                    vol.Optional("color"): vol.Any(None, cv.string),
                },
                extra=vol.REMOVE_EXTRA,
            )
        ],
        vol.Optional("temperatures"): {cv.entity_id: {cv.string: vol.Any(None, vol.Coerce(float))}},
    }
)

SET_GUEST_MODE_SCHEMA = vol.Schema(
    {
        **ENTRY_IDS_SCHEMA,
        vol.Optional("on", default=True): cv.boolean,
        vol.Exclusive("until", "end"): cv.datetime,
        vol.Exclusive("duration", "end"): vol.All(cv.time_period, cv.positive_timedelta),
    }
)

type ServiceHandler = Callable[[ServiceCall], Coroutine[Any, Any, None]]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register domain services and the bundled dashboard card."""
    await async_setup_frontend(hass)
    services: list[tuple[str, ServiceHandler, vol.Schema]] = [
        (SERVICE_SET_ALL_OFF, _set_all_off_handler(hass), vol.Schema(ENTRY_IDS_SCHEMA)),
        (SERVICE_SUSPEND_SCHEDULES, _suspend_handler(hass, True), vol.Schema(ENTRY_IDS_SCHEMA)),
        (SERVICE_RESUME_SCHEDULES, _suspend_handler(hass, False), vol.Schema(ENTRY_IDS_SCHEMA)),
        (SERVICE_SET_PRESETS, _set_presets_handler(hass), SET_PRESETS_SCHEMA),
        (SERVICE_SET_GUEST_MODE, _set_guest_mode_handler(hass), SET_GUEST_MODE_SCHEMA),
    ]
    for service, handler, schema in services:
        hass.services.async_register(DOMAIN, service, handler, schema=schema)
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_LEARNING_HISTORY,
        _learning_history_handler(hass),
        schema=LEARNING_HISTORY_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_EXPORT_LEARNING_DATA,
        _export_handler(hass),
        schema=EXPORT_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    from .learning.export import register_download

    register_download(hass)
    return True


def _called_entries(hass: HomeAssistant, call: ServiceCall) -> list[CMTConfigEntry]:
    """The loaded heating systems a call is for: those in config_entry_id, or all of them."""
    entry_ids = call.data.get("config_entry_id")
    loaded: list[CMTConfigEntry] = hass.config_entries.async_loaded_entries(DOMAIN)
    return [e for e in loaded if not entry_ids or e.entry_id in entry_ids]


def _set_all_off_handler(hass: HomeAssistant) -> ServiceHandler:
    async def _set_all_off(call: ServiceCall) -> None:
        for entry in _called_entries(hass, call):
            controller: HeatingController = entry.runtime_data
            for room_id in controller.rooms:
                controller.set_room_state(room_id, hvac_on=False)
            # All off is final: no change by hand turns a room back on later
            await controller.scheduler.async_clear_manual()

    return _set_all_off


def _suspend_handler(hass: HomeAssistant, suspended: bool) -> ServiceHandler:
    async def _handler(call: ServiceCall) -> None:
        for entry in _called_entries(hass, call):
            await entry.runtime_data.scheduler.async_suspend(suspended)

    return _handler


def _system(hass: HomeAssistant, call: ServiceCall) -> CMTConfigEntry:
    """The heating system a call is for: config_entry_id, or the only one there is."""
    loaded = _called_entries(hass, call)
    if len(loaded) != 1:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="which_system")
    return loaded[0]


def _room_id(registry: er.EntityRegistry, entry: CMTConfigEntry, entity_id: str) -> str:
    """The room of a climate entity of this heating system."""
    reg = registry.async_get(entity_id)
    room_id = reg.unique_id.removesuffix("_climate") if reg and reg.config_entry_id == entry.entry_id else None
    if room_id is None or room_id not in entry.runtime_data.rooms:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="not_a_room",
            translation_placeholders={"entity": entity_id},
        )
    return room_id


def _set_presets_handler(hass: HomeAssistant) -> ServiceHandler:
    async def _set_presets(call: ServiceCall) -> None:
        entry = _system(hass, call)
        registry = er.async_get(hass)
        temperatures: dict[str, Any] = {
            _room_id(registry, entry, entity_id): values
            for entity_id, values in (call.data.get("temperatures") or {}).items()
        }
        await entry.runtime_data.scheduler.async_set_presets(call.data.get("presets"), temperatures)

    return _set_presets


def _set_guest_mode_handler(hass: HomeAssistant) -> ServiceHandler:
    async def _set_guest_mode(call: ServiceCall) -> None:
        until = call.data.get("until")
        if (duration := call.data.get("duration")) is not None:
            until = dt_util.utcnow() + duration
        for entry in _called_entries(hass, call):
            await entry.runtime_data.scheduler.async_set_guest(call.data["on"], until)

    return _set_guest_mode


def _learning_history_handler(hass: HomeAssistant) -> Callable[[ServiceCall], Coroutine[Any, Any, ServiceResponse]]:
    async def _history(call: ServiceCall) -> ServiceResponse:
        entry = _system(hass, call)
        runner = entry.runtime_data.learning
        if runner is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_learning")
        records = await runner.async_history(call.data["kind"], call.data["days"])
        return {"kind": call.data["kind"], "records": records}

    return _history


async def async_migrate_entry(hass: HomeAssistant, entry: CMTConfigEntry) -> bool:
    """Bring a config entry made by an older version up to date."""
    if entry.version > 1:
        return False  # made by a newer version: leave it alone
    if entry.minor_version < 2:
        # 1.2: the experimental settings are the learning settings, and their sensors follow
        hass.config_entries.async_update_entry(
            entry, data=_learning_keys(entry.data), options=_learning_keys(entry.options)
        )
        with guard("Renaming the learning sensors") as renamed:
            await _async_rename_learning_sensors(hass, entry)
        if not renamed.failed:  # otherwise tried again at the next start
            hass.config_entries.async_update_entry(entry, minor_version=2)
    return True


async def _async_rename_learning_sensors(hass: HomeAssistant, entry: CMTConfigEntry) -> None:
    old = f"{entry.entry_id}_exp_"
    registry = er.async_get(hass)

    @callback
    def _unique_id(reg: er.RegistryEntry) -> dict[str, Any] | None:
        if not reg.unique_id.startswith(old):
            return None
        new = f"{entry.entry_id}_learn_{reg.unique_id.removeprefix(old)}"
        if registry.async_get_entity_id(reg.domain, reg.platform, new) is not None:
            return None  # the new sensor exists already (an earlier try failed): the old one stays
        return {"new_unique_id": new}

    await er.async_migrate_entries(hass, entry.entry_id, _unique_id)


def _learning_keys(settings: Mapping[str, Any]) -> dict[str, Any]:
    """Settings with the old experimental keys renamed to the learning ones."""

    def renamed(key: str) -> str:
        if key == "experimental":
            return CONF_LEARNING
        return f"learn_{key.removeprefix('exp_')}" if key.startswith("exp_") else key

    return {renamed(key): value for key, value in settings.items()}


async def async_setup_entry(hass: HomeAssistant, entry: CMTConfigEntry) -> bool:
    if hass.config.units.temperature_unit != UnitOfTemperature.CELSIUS:
        # TRV and heat source temperatures would be in °F and taken as °C (#580)
        await async_release_left_switches(hass, entry.entry_id)
        raise ConfigEntryError(translation_domain=DOMAIN, translation_key="fahrenheit")
    controller = HeatingController(hass, entry)
    entry.runtime_data = controller
    if controller.settings.get(CONF_LEARNING):
        from .learning.runner import LearningRunner

        controller.learning = LearningRunner(hass, controller)
        if controller.settings.get(CONF_LEARN_DIYLESS) and (
            mac := diyless_mac(hass, controller.settings.get(CONF_HEAT_SOURCE_ENTITY))
        ):
            controller.diyless = DiylessTelemetry(hass, entry.entry_id, mac)

    system_device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer="Cloudless Multiroom Thermostat",
        model="Heating system",
    )
    controller.system_device_id = system_device.id

    await _async_load_schedules(hass, entry, controller)
    with guard("Loading the room states"):
        await controller.room_states.async_load(controller.rooms)

    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        await controller.async_start()
        if controller.diyless is not None:
            await _async_start_diyless(controller)
        if controller.learning is not None:
            await _async_start_learning(controller)
    except Exception:
        # Nothing of a half setup keeps listening: after a reload two controllers would run
        await _async_stop(controller)
        with guard("Removing the entities of a failed setup"):
            await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        raise
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    entry.async_on_unload(_reload_on_unit_change(hass, entry))
    # After the listener: writing a gain counts on it to skip the reload
    if controller.learning is None:
        with guard("Putting back a PID value that was on trial"):
            await _async_put_back_probe(hass, entry, controller)
    await async_update_panel(hass)
    return True


@callback
def _reload_on_unit_change(hass: HomeAssistant, entry: CMTConfigEntry) -> CALLBACK_TYPE:
    """Reload when Home Assistant's temperature unit changes, so switching to °F stops the system at once."""
    unit = hass.config.units.temperature_unit

    @callback
    def _changed(_event: Event) -> None:
        if hass.config.units.temperature_unit != unit:
            hass.config_entries.async_schedule_reload(entry.entry_id)

    return hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, _changed)


async def _async_load_schedules(hass: HomeAssistant, entry: CMTConfigEntry, controller: HeatingController) -> None:
    """Load the schedule data and make it the only home of the preset temperatures.

    Eco and Warm handed over by the room form (Add room, Edit room) or left by
    a room from before schedules, and the schedule chosen in Add room, move into the schedule file and are
    then removed from the room. This runs before the update listener is added,
    so removing them doesn't reload.
    A problem here stops scheduling, never the
    heating: the values then stay with the room until the file can be used.
    """
    with guard("Loading the valve exercise"):
        await controller.exercise.async_load()
    store = ScheduleStore(hass, entry.entry_id)
    controller.schedules = store
    await store.async_load(
        {
            room_id: (room.config.get(CONF_ECO_TEMP), room.config.get(CONF_WARM_TEMP))
            for room_id, room in controller.rooms.items()
        },
        (DEFAULT_ECO_TEMP, DEFAULT_WARM_TEMP),
    )
    if store.blocked is not None:
        return
    data = store.data
    if data is None:
        return
    handed_over = (CONF_ECO_TEMP, CONF_WARM_TEMP, CONF_INITIAL_SCHEDULE)
    schedules_added = False
    for room_id, room in controller.rooms.items():
        room.preset_temps = store.temperatures(room_id)
        choice = room.config.get(CONF_INITIAL_SCHEDULE)
        if choice and room_id not in data["rooms"]:
            if choice == SCHEDULING_OFF_CHOICE:
                data["rooms"][room_id] = {"scheduling": SCHEDULING_OFF, "week": None}
            elif choice == DEFAULT_WEEK_CHOICE:
                data["rooms"][room_id] = {"scheduling": SCHEDULING_ON, "week": default_week()}
            elif choice in data["temperatures"].get(room_id, {}):
                data["rooms"][room_id] = {"scheduling": SCHEDULING_ON, "week": one_block_week(choice)}
            schedules_added = True
        if any(key in room.config for key in handed_over):
            room.config = {k: v for k, v in room.config.items() if k not in handed_over}
            hass.config_entries.async_update_subentry(entry, entry.subentries[room_id], data=room.config)
    if schedules_added:
        await store.async_save()


async def _async_start_diyless(controller: HeatingController) -> None:
    """Subscribe to the DIYLess telemetry; like the learning features, never in the way of the heating."""
    try:
        await controller.diyless.async_start()
    except Exception:
        _LOGGER.exception("DIYLess boiler telemetry failed to start; the heating runs without it")
        controller.diyless.async_stop()


async def _async_start_learning(controller: HeatingController) -> None:
    """Start the learning features; a failure there must never stop the heating."""
    runner = controller.learning
    if runner is None:
        return
    try:
        await runner.async_start()
    except Exception:
        _LOGGER.exception("Learning features failed to start; the heating runs without them")
        try:
            await runner.async_stop()
        except Exception:
            _LOGGER.debug("Stopping the learning features after a failed start failed too", exc_info=True)


async def _async_put_back_probe(hass: HomeAssistant, entry: CMTConfigEntry, controller: HeatingController) -> None:
    """With the learning features off, a PID value that was only on trial still goes back (#566)."""
    state = hass.config.path(DOMAIN, entry.entry_id, "state.json")
    if not await hass.async_add_executor_job(os.path.exists, state):
        return
    from .learning.runner import LearningRunner

    runner = LearningRunner(hass, controller)
    entry.async_on_unload(runner.async_stop)
    await runner.async_start_put_back()


async def async_unload_entry(hass: HomeAssistant, entry: CMTConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await _async_stop(entry.runtime_data)
        if entry.disabled_by is not None:  # not on a reload: that would forget an ignored repair
            _delete_repairs(hass, entry.entry_id)
        await async_update_panel(hass)  # disabling the system takes its menu item along
    return unloaded


async def _async_stop(controller: HeatingController) -> None:
    """Stop the optional parts and the controller; a failure in one never skips the next."""
    if controller.diyless is not None:
        with guard("Stopping the DIYLess telemetry"):
            controller.diyless.async_stop()
    if controller.learning is not None:
        with guard("Stopping the learning features"):
            await controller.learning.async_stop()
    await controller.async_stop()
    if controller.schedules is not None:
        with guard("Saving the schedules"):
            await controller.schedules.async_flush()


async def _async_reload(hass: HomeAssistant, entry: CMTConfigEntry) -> None:
    """Options changed or a room was added, edited or removed."""
    controller = entry.runtime_data
    if controller.skip_reloads > 0:
        # A gain written by the PID advice: the running system already uses it
        controller.skip_reloads -= 1
        return
    await hass.config_entries.async_reload(entry.entry_id)


def _repair_ids(entry_id: str) -> tuple[str, ...]:
    """Every repair one heating system can raise; a new repair belongs in this list."""
    return (
        *issue_ids(entry_id),
        remote_issue_id(entry_id),
        *source_issue_ids(entry_id),
        valves_issue_id(entry_id),
        trv_issue_id(entry_id),
        *missing_issue_ids(entry_id),
    )


def _delete_repairs(hass: HomeAssistant, entry_id: str) -> None:
    """A system that is removed or disabled has nothing left to repair (#575)."""
    for issue_id in _repair_ids(entry_id):
        ir.async_delete_issue(hass, DOMAIN, issue_id)


async def async_remove_entry(hass: HomeAssistant, entry: CMTConfigEntry) -> None:
    """Turn off its switches, remove its schedules, and the card's dashboard resource with the last system."""
    await async_release_left_switches(hass, entry.entry_id)
    await ScheduleStore(hass, entry.entry_id).async_remove()
    await ValveExercise(hass, entry.entry_id).async_remove()
    await RoomStore(hass, entry.entry_id).async_remove()
    await async_remove_shadow(hass, entry.entry_id)
    _delete_repairs(hass, entry.entry_id)
    await async_update_panel(hass)
    if not any(e.entry_id != entry.entry_id for e in hass.config_entries.async_entries(DOMAIN)):
        await async_remove_frontend(hass)


def _export_handler(hass: HomeAssistant) -> Callable[[ServiceCall], Coroutine[Any, Any, ServiceResponse]]:
    async def _export(call: ServiceCall) -> ServiceResponse:
        from .learning.export import async_export_and_notify

        entry = _system(hass, call)
        runner = entry.runtime_data.learning
        if runner is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_learning")
        result = await async_export_and_notify(runner, call.data["days"], dict(call.data))
        return result if call.return_response else None

    return _export
