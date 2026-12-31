"""Room climate entities."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from typing import Any

import probatio as vol
from homeassistant.components.climate import ClimateEntity
from homeassistant.components.climate.const import (
    PRESET_NONE,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_platform
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import CMTConfigEntry
from .const import (
    CONF_MAX_TEMP,
    CONF_MIN_TEMP,
    CONF_STEP,
    CONF_TRVS,
    DEFAULT_MAX_TEMP,
    DEFAULT_MIN_TEMP,
    DEFAULT_STEP,
    PRESET_WARM,
    SCHEDULE_ACTIVE,
    SERVICE_PAUSE_ROOM,
    SERVICE_RESUME_ROOM,
    SERVICE_RESUME_SCHEDULE,
    SERVICE_SET_OVERRIDE,
    SERVICE_SET_SCHEDULE,
    SUBENTRY_ROOM,
    UNTIL_NEXT_CHANGE,
    UNTIL_PERMANENT,
    signal_update,
)
from .control.room import Room
from .controller import HeatingController
from .decision import room_decision
from .entity import room_device_info
from .features import FEATURE_WINDOWS
from .room_store import RoomState
from .schedule import PRESET_OFF, SCHEDULING_OFF, SCHEDULING_ON
from .valves import valve_reading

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
    # Not for the recorder (#560): large, static or changing every minute, and every change of
    # temperature would store them all again. The card reads `role` from the history: keep it.
    _unrecorded_attributes = frozenset(
        {
            "devices",
            "valves",
            "decision",
            "flow",
            "schedule",
            "presets",
            "next_change",
            "sun_assist",
            "comfort",
            "manual_change_hours",
        }
    )

    def __init__(self, controller: HeatingController, room: Room) -> None:
        self._controller = controller
        self._room = room
        self._restored = False
        self._attr_unique_id = f"{room.room_id}_climate"
        self._attr_device_info = room_device_info(controller, room)
        cfg = room.config
        self._attr_min_temp = float(cfg.get(CONF_MIN_TEMP, DEFAULT_MIN_TEMP))
        self._attr_max_temp = float(cfg.get(CONF_MAX_TEMP, DEFAULT_MAX_TEMP))
        self._attr_target_temperature_step = float(cfg.get(CONF_STEP, DEFAULT_STEP))
        self._attr_precision = 0.1

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # A rename of the entity id adds this same entity again: the running room
        # already has its state, and nothing is saved under the new name (#557)
        if not self._restored:
            await self._async_restore()
            self._restored = True
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal_update(self._controller.entry.entry_id), self._refresh)
        )
        self._remember()
        self._controller.request_recompute()

    async def _async_restore(self) -> None:
        """Home Assistant's restore data, else the room store: that one outlives a rename and 7 days."""
        room = self._room
        saved: Mapping[str, Any] | None = self._controller.room_states.get(room.room_id)
        if (last := await self.async_get_last_state()) is not None:
            saved = {
                "on": last.state == HVACMode.HEAT,
                "preset": last.attributes.get(ATTR_PRESET),
                "target": last.attributes.get(ATTR_TEMPERATURE),
                "paused": bool(last.attributes.get(ATTR_MANUAL_PAUSE, False)),
            }
        if saved is None:
            room.target = room.warm_temp
            room.preset = PRESET_WARM
            return
        scheduler = self._controller.scheduler
        room.hvac_on = saved["on"]
        room.preset = saved["preset"] if saved["preset"] in scheduler.preset_ids() else None
        # A preset takes its temperature from the presets, which an edit
        # may have changed; a manual target stays within min and max.
        # A room with a schedule gets both from the scheduler afterwards.
        if room.preset is not None:
            room.target = scheduler.preset_temp(room, room.preset)
        elif saved["target"] is not None:
            room.target = min(max(float(saved["target"]), self.min_temp), self.max_temp)
        room.manual_pause = saved["paused"]

    @callback
    def _refresh(self) -> None:
        self._remember()
        self.async_write_ha_state()

    @callback
    def _remember(self) -> None:
        room = self._room
        state = RoomState(on=room.hvac_on, target=room.target, preset=room.preset, paused=room.manual_pause)
        self._controller.room_states.set(room.room_id, state)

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
        if role in ("winner", "passenger") and self._controller.source_running():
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
            # The room sensor failed (#529): trv (Eco on the valve's temperature), off (shut down) or open (bypass)
            "sensor_lost": room.sensor_lost,
            "is_winner": ctl.driving_room_id == room.room_id,
            "drives_heat_source": room.drives,
            # The room's devices for the card (#410, #443)
            "devices": room.devices(ctl.feature(FEATURE_WINDOWS)),
            # Each TRV's valve as the integration reads it; the card only shows it (#530)
            "valves": {trv: self._valve(trv) for trv in room.config.get(CONF_TRVS) or []},
            "bypass": room.bypass,
            "external_sensor_ignored": bool(ctl.external.ignored(room)),
            # Shadow mode (#282): the target is what it would set; the current heating controls the room
            "shadow": ctl.shadow is not None,
            # Why this target: the rule that won and what was added on top (#219)
            "decision": room_decision(ctl, room).as_dict(),
            **ctl.scheduler.attributes(room),
            # Flow from the integration (#82): this room's PID and its flow request
            **({"flow": flow} if (flow := ctl.flow.attributes(room)) is not None else {}),
        }

    def _valve(self, entity_id: str) -> dict[str, Any]:
        state = self.hass.states.get(entity_id)
        position, is_open = valve_reading(dict(state.attributes) if state else {})
        return {"position": position, "open": is_open}

    # -------------------------------------------------------------- commands
    async def async_set_temperature(self, **kwargs: Any) -> None:
        temperature = kwargs.get(ATTR_TEMPERATURE)
        hvac_mode = kwargs.get("hvac_mode")
        if hvac_mode is not None:
            await self._controller.scheduler.async_request_hvac(self._room, hvac_mode == HVACMode.HEAT)
        if temperature is not None:
            value = min(max(float(temperature), self.min_temp), self.max_temp)
            # A target sent along with "off" is kept for later: it doesn't turn the room back on
            await self._controller.scheduler.async_request_target(self._room, value, turn_on=hvac_mode != HVACMode.OFF)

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

    async def async_resume_schedule(self) -> None:
        await self._controller.scheduler.async_resume(self._room)
