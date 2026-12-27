"""Room climate entities."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import probatio as vol
from homeassistant.components.climate import (
    PRESET_NONE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import CMTConfigEntry
from .const import (
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_STEP,
    DEFAULT_MAX_TEMP,
    DEFAULT_MIN_TEMP,
    DEFAULT_STEP,
    DOMAIN,
    EXCESS_SAME,
    EXCESS_UNLIMITED,
    PRESET_WARM,
    SCHEDULE_ACTIVE,
    SERVICE_PAUSE_ROOM,
    SERVICE_RESUME_ROOM,
    SERVICE_RESUME_SCHEDULE,
    SERVICE_SET_EXCESS_ROOMS,
    SERVICE_SET_OVERRIDE,
    SERVICE_SET_SCHEDULE,
    SUBENTRY_ROOM,
    UNTIL_NEXT_CHANGE,
    UNTIL_PERMANENT,
    signal_update,
)
from .controller import HeatingController, Room
from .decision import room_decision
from .entity import room_device_info
from .excess import Limit
from .features import FEATURE_WINDOWS
from .schedule import PRESET_OFF, SCHEDULING_OFF, SCHEDULING_ON

# Entities only change the integration's own state; nothing to throttle
PARALLEL_UPDATES = 0

ATTR_PRESET = "preset_mode"
ATTR_MANUAL_PAUSE = "manual_pause"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CMTConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    controller = entry.runtime_data
    for sub_id, sub in entry.subentries.items():
        # A room added while this setup was running is in the next one (the add reloads)
        if sub.subentry_type != SUBENTRY_ROOM or sub_id not in controller.rooms:
            continue
        async_add_entities(
            [RoomClimate(controller, controller.rooms[sub_id])],
            config_subentry_id=sub_id,
        )

    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(SERVICE_PAUSE_ROOM, None, "async_pause")
    platform.async_register_entity_service(SERVICE_RESUME_ROOM, None, "async_resume")
    platform.async_register_entity_service(
        SERVICE_SET_SCHEDULE,
        {
            vol.Optional("week"): vol.All(list),
            vol.Optional("scheduling", default=SCHEDULING_ON): vol.In([SCHEDULING_ON, SCHEDULING_OFF]),
        },
        "async_set_schedule",
    )
    platform.async_register_entity_service(SERVICE_RESUME_SCHEDULE, None, "async_resume_schedule")
    platform.async_register_entity_service(
        SERVICE_SET_OVERRIDE,
        {
            vol.Exclusive("temperature", "what"): vol.Coerce(float),
            vol.Exclusive("preset", "what"): cv.string,
            vol.Exclusive("until", "how_long"): vol.In([UNTIL_NEXT_CHANGE, UNTIL_PERMANENT]),
            vol.Exclusive("duration", "how_long"): vol.All(
                cv.time_period, cv.positive_timedelta, vol.Range(max=timedelta(days=7))
            ),
            vol.Optional("keep_when_away", default=False): cv.boolean,
        },
        "async_set_override",
    )
    platform.async_register_entity_service(
        SERVICE_SET_EXCESS_ROOMS,
        {
            vol.Required("rooms"): {
                cv.entity_id: vol.Any(
                    EXCESS_SAME, EXCESS_UNLIMITED, vol.All(vol.Coerce(float), vol.Range(min=5, max=35))
                )
            },
            vol.Optional("warn", default=True): cv.boolean,
        },
        "async_set_excess_rooms",
    )


class RoomClimate(ClimateEntity, RestoreEntity):
    """The single source of truth for what one room wants."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_translation_key = "room"
    _attr_should_poll = False
    # Home Assistant 2026.11 renamed the climate temperature API to native_*
    # (the old names stop working in 2027.11). The tests still run on 2026.10,
    # which only has the old names, so both are provided: when a class has both,
    # 2026.11 uses the native one and logs no deprecation. Drop the old names
    # once the tests run on 2026.11.
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(self, controller: HeatingController, room: Room) -> None:
        self._controller = controller
        self._room = room
        self._attr_unique_id = f"{room.room_id}_climate"
        self._attr_device_info = room_device_info(controller, room)
        cfg = room.config
        self._attr_min_temp = float(cfg.get(CONF_MIN_TEMP, DEFAULT_MIN_TEMP))
        self._attr_max_temp = float(cfg.get(CONF_MAX_TEMP, DEFAULT_MAX_TEMP))
        self._attr_target_temperature_step = float(cfg.get(CONF_STEP, DEFAULT_STEP))
        self._attr_precision = 0.1

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        room = self._room
        last = await self.async_get_last_state()
        if last is not None:
            room.hvac_on = last.state == HVACMode.HEAT
            preset = last.attributes.get(ATTR_PRESET)
            scheduler = self._controller.scheduler
            room.preset = preset if preset in scheduler.preset_ids() else None
            target = last.attributes.get(ATTR_TEMPERATURE)
            # A preset takes its temperature from the presets, which an edit
            # may have changed; a manual target stays within min and max.
            # A room with a schedule gets both from the scheduler afterwards.
            if room.preset is not None:
                room.target = scheduler.preset_temp(room, room.preset)
            elif target is not None:
                room.target = min(max(float(target), self.min_temp), self.max_temp)
            room.manual_pause = bool(last.attributes.get(ATTR_MANUAL_PAUSE, False))
        else:
            room.target = room.warm_temp
            room.preset = PRESET_WARM
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal_update(self._controller.entry.entry_id), self._refresh)
        )
        self._controller.request_recompute()

    @callback
    def _refresh(self) -> None:
        self.async_write_ha_state()

    # ------------------------------------------------------------------ state
    @property
    def native_current_temperature(self) -> float | None:
        return self._room.current

    @property
    def native_target_temperature(self) -> float:
        return self._room.target

    @property
    def current_temperature(self) -> float | None:  # Home Assistant 2026.10
        return self._room.current

    @property
    def target_temperature(self) -> float:  # Home Assistant 2026.10
        return self._room.target

    @property
    def hvac_mode(self) -> HVACMode:
        return HVACMode.HEAT if self._room.hvac_on else HVACMode.OFF

    @property
    def preset_modes(self) -> list[str]:
        modes = [PRESET_NONE, *self._controller.scheduler.preset_ids()]
        if self._controller.scheduler.state(self._room) == SCHEDULE_ACTIVE:
            modes.append(PRESET_OFF)  # a switch point to Off
        return modes

    @property
    def preset_mode(self) -> str:
        return self._room.preset or PRESET_NONE

    @property
    def hvac_action(self) -> HVACAction:
        role = self._controller.role(self._room)
        if role in ("off", "paused"):
            return HVACAction.OFF
        if self._controller.shadow is not None:
            return HVACAction.IDLE  # shadow mode heats nothing (#282)
        if role in ("winner", "passenger", "takes_excess_heat") and self._controller.source_running():
            return HVACAction.HEATING
        return HVACAction.IDLE

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        ctl = self._controller
        room = self._room
        return {
            "role": ctl.role(room),
            "paused_reason": ctl.pause_reason(room),
            ATTR_MANUAL_PAUSE: room.manual_pause,
            "window_open": room.window_open,
            "effective_target": ctl.effective_target(room),
            "is_winner": ctl.driving_room_id == room.room_id,
            "drives_heat_source": room.drives,
            # The room's devices for the card (#410, #443)
            "devices": room.devices(ctl.feature(FEATURE_WINDOWS)),
            "bypass": room.bypass,
            # Excess heat (#509): the last time it took some (since, until, for whom, up to what)
            "excess_heat": ctl.excess.log.get(room.room_id),
            **self._excess_attributes(),
            "external_sensor_ignored": bool(ctl.external_sensor_ignored(room)),
            # Shadow mode (#282): the target is what it would set; the current heating controls the room
            "shadow": ctl.shadow is not None,
            # Why this target: the rule that won and what was added on top (#219)
            "decision": room_decision(ctl, room).as_dict(),
            **ctl.scheduler.attributes(room),
            # Flow from the integration (#82): this room's PID and its flow request
            **({"flow": flow} if (flow := ctl.flow.attributes(room)) is not None else {}),
        }

    def _excess_attributes(self) -> dict[str, Any]:
        """Who takes the heat this room can't, as the user chose, and what to look at (#509)."""
        ctl = self._controller
        if ctl.learning is None or ctl.learning.excess_missing():
            return {}
        choice = ctl.excess.choice(self._room.room_id)
        if choice is not None:
            registry = er.async_get(self.hass)
            ids = {r: registry.async_get_entity_id("climate", DOMAIN, f"{r}_climate") for r in choice["rooms"]}
            rooms = {ids[r]: limit for r, limit in choice["rooms"].items() if ids[r]}
            choice = {"rooms": rooms, "warn": choice["warn"]}
        return {"excess_choice": choice, "excess_alert": ctl.excess.alert(self._room.room_id)}

    # -------------------------------------------------------------- commands
    async def async_set_temperature(self, **kwargs: Any) -> None:
        temperature = kwargs.get(ATTR_TEMPERATURE)
        hvac_mode = kwargs.get("hvac_mode")
        if hvac_mode is not None:
            await self._controller.scheduler.async_request_hvac(self._room, hvac_mode == HVACMode.HEAT)
        if temperature is not None:
            value = min(max(float(temperature), self.min_temp), self.max_temp)
            await self._controller.scheduler.async_request_target(self._room, value)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        await self._controller.scheduler.async_request_hvac(self._room, hvac_mode == HVACMode.HEAT)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        await self._controller.scheduler.async_request_preset(
            self._room, None if preset_mode == PRESET_NONE else preset_mode
        )

    async def async_turn_on(self) -> None:
        await self.async_set_hvac_mode(HVACMode.HEAT)

    async def async_turn_off(self) -> None:
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_pause(self) -> None:
        self._controller.set_room_state(self._room.room_id, manual_pause=True)

    async def async_resume(self) -> None:
        self._controller.set_room_state(self._room.room_id, manual_pause=False)

    async def async_set_schedule(self, scheduling: str, week: list[Any] | None = None) -> None:
        await self._controller.scheduler.async_set_schedule(self._room, week, scheduling)

    async def async_set_override(
        self,
        keep_when_away: bool,
        temperature: float | None = None,
        preset: str | None = None,
        until: str | None = None,
        duration: timedelta | None = None,
    ) -> None:
        if temperature is not None:
            temperature = min(max(temperature, self.min_temp), self.max_temp)
        await self._controller.scheduler.async_set_override(
            self._room,
            target=temperature,
            preset=preset,
            until=duration if duration is not None else (until or UNTIL_NEXT_CHANGE),
            keep_away=keep_when_away,
        )

    async def async_set_excess_rooms(self, rooms: dict[str, Limit], warn: bool) -> None:
        """Which rooms take the heat this room can't, and up to how warm (#509)."""
        registry = er.async_get(self.hass)
        chosen: dict[str, Limit] = {}
        for entity_id, limit in rooms.items():
            reg = registry.async_get(entity_id)
            room = self._controller.rooms.get(reg.unique_id.removesuffix("_climate")) if reg else None
            if room is None or room is self._room or room.bypass:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="excess_room",
                    translation_placeholders={"entity": entity_id, "room": self._room.name},
                )
            chosen[room.room_id] = limit
        await self._controller.excess.async_choose(self._room.room_id, chosen, warn)

    async def async_resume_schedule(self) -> None:
        await self._controller.scheduler.async_resume(self._room)
