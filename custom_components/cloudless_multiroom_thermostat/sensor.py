"""System sensors (winning room, process value, legacy delta JSON, DIYLess telemetry) and each room's decision."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfPower,
    UnitOfPressure,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import CMTConfigEntry
from .const import CONF_LEARN_CURVE, SUBENTRY_ROOM, signal_update
from .controller import HeatingController, Room
from .decision import REASONS, room_decision
from .diyless import SENSOR_FIELDS, signal_diyless, unique_id
from .entity import remove_entity, room_device_info, system_device_info

# Entities only change the integration's own state; nothing to throttle
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CMTConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    controller = entry.runtime_data
    async_add_entities(
        [
            WinnerSensor(controller),
            ProcessTemperatureSensor(controller),
            LegacyDeltaSensor(controller),
        ]
    )
    if controller.shadow is not None:
        async_add_entities([ShadowSensor(controller)])
    else:
        remove_entity(hass, "sensor", f"{controller.entry.entry_id}_shadow_report")
    for sub_id, sub in entry.subentries.items():
        # A room added while this setup was running is in the next one (the add reloads)
        if sub.subentry_type == SUBENTRY_ROOM and sub_id in controller.rooms:
            async_add_entities([DecisionSensor(controller, controller.rooms[sub_id])], config_subentry_id=sub_id)
    if controller.learning is not None:
        async_add_entities([LearningSensor(controller, desc) for desc in LEARNING_SENSORS + LEARNING_STAT_SENSORS])
    if controller.learning is not None and controller.shadow is None:
        async_add_entities([ExcessHeatSensor(controller)])
    else:
        remove_entity(hass, "sensor", f"{controller.entry.entry_id}_excess_heat")
    if controller.learning is not None and controller.settings.get(CONF_LEARN_CURVE):
        async_add_entities([LearningSensor(controller, CURVE_SENSOR)])
    else:
        remove_entity(hass, "sensor", f"{controller.entry.entry_id}_learn_{CURVE_SENSOR.key}")
    # The evening report sensor is gone since v2.2.0 (#119)
    remove_entity(hass, "sensor", f"{controller.entry.entry_id}_learn_report")
    if controller.diyless is not None:
        async_add_entities([DiylessSensor(controller, desc) for desc in DIYLESS_SENSORS])
    else:
        for key in SENSOR_FIELDS:
            remove_entity(hass, "sensor", unique_id(controller.entry.entry_id, key))


class _SystemSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, controller: HeatingController, key: str) -> None:
        self._controller = controller
        self._attr_translation_key = key
        self._attr_unique_id = f"{controller.entry.entry_id}_{key}"
        self._attr_device_info = system_device_info(controller)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal_update(self._controller.entry.entry_id), self._refresh)
        )

    @callback
    def _refresh(self) -> None:
        self.async_write_ha_state()


class WinnerSensor(_SystemSensor):
    """Room driving the heat source, or Off."""

    def __init__(self, controller: HeatingController) -> None:
        super().__init__(controller, "winner")

    @property
    def native_value(self) -> str:
        return self._controller.winner.name

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        ctl = self._controller
        winner = ctl.winner
        area = None
        if winner.room_id and winner.room_id in ctl.rooms:
            area = ctl.area_label(ctl.rooms[winner.room_id])
        return {
            "area": area,
            "target": winner.target,
            "current": winner.current,
            "delta": winner.delta,
            "present": ctl.present,
            # Every valve closed: the heat request is stopped (#186)
            "valves_closed": ctl.valve_guard.stopped,
            # What the card's Boiler view draws when its own options are not set (#343)
            "boiler_entities": ctl.boiler_entities(),
            # The overview card (#411): an on/off source shows On or Off
            "heat_source": ctl.heat_source(),
        }


class ShadowSensor(_SystemSensor):
    """Shadow mode (#282): the trial day, with the shadow report in its attributes."""

    _attr_icon = "mdi:eye-outline"
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    # The report changes every minute and is rebuilt from its own file: not for the recorder
    _unrecorded_attributes = frozenset({"week", "days", "flags", "would", "today"})

    def __init__(self, controller: HeatingController) -> None:
        super().__init__(controller, "shadow_report")

    @property
    def native_value(self) -> int | None:
        shadow = self._controller.shadow
        return shadow.trial_day() if shadow is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        shadow = self._controller.shadow
        return shadow.attributes() if shadow is not None else {}


class ExcessHeatSensor(_SystemSensor):
    """Excess heat (#509): learning, ready, or which rooms take it now and for whom."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["missing_sensors", "learning", "action_needed", "active", "ready"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, controller: HeatingController) -> None:
        super().__init__(controller, "excess_heat")

    @property
    def native_value(self) -> str:
        return self._controller.excess.state()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        ctl = self._controller
        takers = ctl.excess.takers
        return {
            "rooms": [ctl.rooms[r].name for r in takers],
            "for": ctl.excess.log[takers[0]]["for"] if takers else [],
            "alerts": ctl.excess.alerts(),
            **ctl.learning.excess_attributes(),
        }


class ProcessTemperatureSensor(_SystemSensor):
    """Current temperature of the winning room, the process value for a firmware PID."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1

    def __init__(self, controller: HeatingController) -> None:
        super().__init__(controller, "process_temperature")

    @property
    def native_value(self) -> float | None:
        return self._controller.winner.current


class LegacyDeltaSensor(_SystemSensor):
    """Same JSON state as the old Delta Temperature template, for migration only."""

    _attr_entity_registry_enabled_default = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, controller: HeatingController) -> None:
        super().__init__(controller, "legacy_delta")

    @property
    def native_value(self) -> str:
        return self._controller.legacy_json()


class DecisionSensor(SensorEntity):
    """Why a room has its target: the rule that won, as a reason key, with its parameters."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "decision"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = REASONS
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, controller: HeatingController, room: Room) -> None:
        self._controller = controller
        self._room = room
        self._attr_unique_id = f"{room.room_id}_decision"
        self._attr_device_info = room_device_info(controller, room)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal_update(self._controller.entry.entry_id), self._refresh)
        )

    @callback
    def _refresh(self) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> str:
        return room_decision(self._controller, self._room).reason

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        found = room_decision(self._controller, self._room).as_dict()
        found.pop("reason")
        return found


@dataclass(frozen=True, kw_only=True)
class LearningSensorDescription(SensorEntityDescription):
    """Learning sensor: value comes from the runner's values[key].

    With `source` set, the value is attribute `key` of values[source] instead:
    a number promoted from an attribute so it gets long-term statistics.
    """

    source: str | None = None


LEARNING_SENSORS: tuple[LearningSensorDescription, ...] = (
    LearningSensorDescription(
        key="gas_per_degree_day",
        translation_key="learn_gas_per_degree_day",
        native_unit_of_measurement="m³/°Cd",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
    ),
    LearningSensorDescription(
        key="night_prediction",
        translation_key="learn_night_prediction",
    ),
    LearningSensorDescription(
        key="last_overshoot",
        translation_key="learn_last_overshoot",
        # A difference, not a temperature: no temperature device class
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        # Long-term statistics keep the trend of every warm-up's overshoot
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
    LearningSensorDescription(
        key="recommendation",
        translation_key="learn_recommendation",
    ),
    LearningSensorDescription(
        key="warm_up",
        translation_key="learn_warm_up",
        device_class=SensorDeviceClass.ENUM,
        options=["idle", "warming_up", "watching"],
    ),
    LearningSensorDescription(
        key="learning_progress",
        translation_key="learn_progress",
    ),
    LearningSensorDescription(
        # Bands with a fitted model, over every room
        key="heat_up_model",
        translation_key="learn_heat_up_model",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LearningSensorDescription(
        # Top-ups recorded, over every room
        key="hold_profile",
        translation_key="learn_hold_profile",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LearningSensorDescription(
        # Outdoor bands with a learned steady flow
        key="heating_curve",
        translation_key="learn_heating_curve",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LearningSensorDescription(
        # The water temperature the limiting room needs (#288)
        key="heat_pump_readiness",
        translation_key="learn_heat_pump_readiness",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    LearningSensorDescription(
        key="boiler_min_power",
        translation_key="learn_boiler_min_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


# The heating curve applied (#75): only with that option on. State: the flow
# limit the curve wants for the outdoor band now; attributes say why.
CURVE_SENSOR = LearningSensorDescription(
    key="flow_limit_curve",
    translation_key="learn_flow_limit_curve",
    native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    device_class=SensorDeviceClass.TEMPERATURE,
    state_class=SensorStateClass.MEASUREMENT,
    suggested_display_precision=1,
)


def _stat(source: str, key: str, unit: str | None, precision: int) -> LearningSensorDescription:
    return LearningSensorDescription(
        key=key,
        source=source,
        translation_key=f"learn_{key}",
        native_unit_of_measurement=unit,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=precision,
        entity_category=EntityCategory.DIAGNOSTIC,
    )


# Numbers kept as attributes of the sensors above, promoted to their own
# sensors because Home Assistant keeps no long-term statistics for attributes.
# The attributes stay: the card uses them. Temperature values
# are differences, so no temperature device class.
LEARNING_STAT_SENSORS: tuple[LearningSensorDescription, ...] = (
    _stat("last_overshoot", "rise_min", UnitOfTime.MINUTES, 0),
    _stat("last_overshoot", "undershoot", UnitOfTemperature.CELSIUS, 2),
    _stat("last_overshoot", "flame_starts", None, 0),
    _stat("last_overshoot", "condensing_pct", PERCENTAGE, 0),
    _stat("night_prediction", "warmup_min", UnitOfTime.MINUTES, 0),
    _stat("night_prediction", "tau_h", UnitOfTime.HOURS, 1),
    _stat("night_prediction", "evening_drop", UnitOfTemperature.CELSIUS, 2),
    _stat("gas_per_degree_day", "per_dd_28", "m³/°Cd", 3),
    _stat("gas_per_degree_day", "hot_water_rate", "m³/min", 4),
    _stat("gas_per_degree_day", "base_per_day", UnitOfVolume.CUBIC_METERS, 3),
)


class LearningSensor(SensorEntity):
    """Observe-only output of the learning features."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    entity_description: LearningSensorDescription

    def __init__(self, controller: HeatingController, description: LearningSensorDescription) -> None:
        self._controller = controller
        self.entity_description = description
        self._attr_unique_id = f"{controller.entry.entry_id}_learn_{description.key}"
        self._attr_device_info = system_device_info(controller)

    async def async_added_to_hass(self) -> None:
        from .learning.runner import signal_learning

        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, signal_learning(self._controller.entry.entry_id), self.async_write_ha_state
            )
        )

    @property
    def _value(self) -> tuple[Any, dict[str, Any]]:
        desc = self.entity_description
        values = self._controller.learning.values
        if desc.source is None:
            return values.get(desc.key, (None, {}))
        return values.get(desc.source, (None, {}))[1].get(desc.key), {}

    @property
    def native_value(self) -> Any:
        return self._value[0]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {**self._value[1], "learning": True}


def _temp(key: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        translation_key=f"diyless_{key}",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
    )


DIYLESS_SENSORS: tuple[SensorEntityDescription, ...] = (
    _temp("flow"),
    _temp("flow_request"),
    SensorEntityDescription(
        key="modulation",
        translation_key="diyless_modulation",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="pressure",
        translation_key="diyless_pressure",
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.BAR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
)


class DiylessSensor(SensorEntity):
    """Boiler telemetry read from a DIYLess thermostat over MQTT."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, controller: HeatingController, description: SensorEntityDescription) -> None:
        self._telemetry = controller.diyless
        self.entity_description = description
        self._attr_unique_id = unique_id(controller.entry.entry_id, description.key)
        self._attr_device_info = system_device_info(controller)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, signal_diyless(self._telemetry.entry_id), self.async_write_ha_state)
        )

    @property
    def available(self) -> bool:
        return bool(self._telemetry.available)

    @property
    def native_value(self) -> Any:
        return self._telemetry.values.get(self.entity_description.key)
