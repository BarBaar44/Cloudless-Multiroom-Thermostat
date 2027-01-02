"""Constants for Cloudless Multiroom Thermostat."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "cloudless_multiroom_thermostat"

SUBENTRY_ROOM: Final = "room"

# System (config entry) keys
# Control (the default) or Shadow: run next to the current heating and write nothing (#282)
CONF_MODE: Final = "mode"
MODE_CONTROL: Final = "control"
MODE_SHADOW: Final = "shadow"
MODES: Final = [MODE_CONTROL, MODE_SHADOW]
# Set up with "Start in shadow mode" (#312): the forms don't ask for PID gains
CONF_GUIDED_START: Final = "guided_start"
CONF_HEAT_SOURCE_TYPE: Final = "heat_source_type"
CONF_HEAT_SOURCE_ENTITY: Final = "heat_source_entity"
CONF_CH_SWITCH: Final = "ch_switch"
CONF_OFF_TEMP: Final = "off_temperature"
CONF_HYSTERESIS: Final = "hysteresis"
CONF_PRESENCE: Final = "presence_entity"
CONF_AWAY_MODE: Final = "away_mode"
CONF_SKIP_UNCHANGED: Final = "skip_unchanged_writes"
CONF_HEARTBEAT_MIN: Final = "external_temp_heartbeat"
# No heat request into closed valves (#186)
CONF_VALVE_GUARD: Final = "closed_valve_guard"
CONF_VALVE_DELAY_MIN: Final = "closed_valve_delay"
DEFAULT_VALVE_GUARD: Final = True
DEFAULT_VALVE_DELAY_MIN: Final = 5
# Exercise the TRV valves weekly without firing the boiler (#217)
CONF_VALVE_EXERCISE: Final = "valve_exercise"
CONF_SIDEBAR: Final = "sidebar"  # the overview in Home Assistant's left-hand menu
CONF_NO_SCHEDULE_TEMP: Final = "temperature_without_schedule"
# Climate heat source only (beta, #255): a number on the thermostat that takes the
# room temperature it regulates on (EMS-ESP remotetemp), and the select that puts
# the thermostat on that remote temperature (EMS-ESP control)
# Setup offers the heat sources it recognises (#310); "other" keeps the form as before
CONF_HEAT_SOURCE_FOUND: Final = "heat_source_found"
FOUND_OTHER: Final = "other"
CONF_SOURCE_ROOM_TEMP: Final = "heat_source_room_temperature"
CONF_SOURCE_CONTROL: Final = "heat_source_control"

# Flow from the integration: a PID per room sends a flow setpoint (#82, #202 to #204)
CONF_FLOW_CONTROL: Final = "flow_from_integration"
CONF_FLOW_SETPOINT: Final = "flow_setpoint_entity"  # number (thermostat.yaml) or climate (DIYLess manual)
CONF_FLOW_MODE_SWITCH: Final = "flow_mode_switch"  # thermostat.yaml: flow setpoint mode on/off
CONF_FLOW_MAX: Final = "flow_max_temperature"  # used when no Boiler maximum flow temperature entity
CONF_FLOW_KP: Final = "flow_kp"
CONF_FLOW_KI: Final = "flow_ki"
CONF_FLOW_KD: Final = "flow_kd"
# #355: a request below the floor doesn't make the boiler fire, so it is sent as 0
CONF_FLOW_FLOOR_RETURN: Final = "flow_floor_return"  # floor at the return water temperature
CONF_FLOW_MIN: Final = "flow_min_temperature"  # fixed floor, 0: none
DEFAULT_FLOW_FLOOR_RETURN: Final = True
DEFAULT_FLOW_MIN: Final = 0.0
DEFAULT_FLOW_MAX: Final = 55.0
DEFAULT_FLOW_KP: Final = 70.0  # thermostat.yaml 1.75 at its 40 degC limit
DEFAULT_FLOW_KI: Final = 0.3  # 0.0075 x 40
DEFAULT_FLOW_KD: Final = 0.0

HEAT_SOURCE_SWITCH: Final = "switch"
HEAT_SOURCE_CLIMATE: Final = "climate"
HEAT_SOURCE_OTGW: Final = "otgw"
HEAT_SOURCE_TYPES: Final = [HEAT_SOURCE_SWITCH, HEAT_SOURCE_CLIMATE, HEAT_SOURCE_OTGW]

AWAY_OFF: Final = "off"
AWAY_ECO: Final = "eco"
AWAY_MODES: Final = [AWAY_OFF, AWAY_ECO]

# Room (subentry) keys
CONF_ROOM_NAME: Final = "name"
CONF_TEMP_SENSOR: Final = "temperature_sensor"
CONF_TRVS: Final = "trvs"
CONF_EXT_TEMP: Final = "external_temperature_inputs"
CONF_EXT_SELECT: Final = "external_sensor_selects"  # TRV "use external sensor" selects and switches (ZHA)
# A target set on the TRV itself (knob, its own app) counts as a change by hand on the room (#220)
CONF_TRV_BY_HAND: Final = "trv_changes_by_hand"
DEFAULT_TRV_BY_HAND: Final = True
# Always open (bypass, #188): the room's TRVs are held fully open, the room never drives
CONF_BYPASS: Final = "bypass"
# Floor heating (#324): a pump switch that runs while the room asks for heat, and its weekly run
CONF_PUMP: Final = "pump_switch"
CONF_PUMP_RUN: Final = "pump_weekly_run"
# Minutes the pump keeps circulating after the room stops asking for heat; 0: off
CONF_PUMP_OVERRUN: Final = "pump_overrun_minutes"
# The floor loop's return temperature: the overrun ends once it is this close to the room
CONF_PUMP_RETURN: Final = "pump_return_sensor"
PUMP_RETURN_MARGIN: Final = 2.0  # °C above the room temperature: heat left worth spreading
PUMP_RETURN_MAX_MIN: Final = 60  # with a return sensor and no overrun minutes: the most it runs
CONF_WINDOWS: Final = "window_sensors"
CONF_WINDOW_OPEN_DELAY: Final = "window_open_delay"
CONF_WINDOW_CLOSE_DELAY: Final = "window_close_delay"
CONF_BUFFER: Final = "overshoot_buffer"
CONF_DRIVES_SOURCE: Final = "drives_heat_source"
CONF_MIN_TEMP: Final = "min_temp"
CONF_MAX_TEMP: Final = "max_temp"
CONF_STEP: Final = "target_temp_step"
# How long a change by hand lasts on a room with scheduling off; 0: until changed again
CONF_MANUAL_HOURS: Final = "manual_change_hours"
CONF_ECO_TEMP: Final = "eco_temperature"
CONF_WARM_TEMP: Final = "warm_temperature"
# Handed over by Add room and moved into the schedule file on load:
# DEFAULT_WEEK_CHOICE, SCHEDULING_OFF_CHOICE, or (older rooms)
# a preset id for one block all day
CONF_INITIAL_SCHEDULE: Final = "initial_schedule"
DEFAULT_WEEK_CHOICE: Final = "default_week"
SCHEDULING_OFF_CHOICE: Final = "scheduling_off"

# Defaults
DEFAULT_OFF_TEMP: Final = 10.0
DEFAULT_HYSTERESIS: Final = 0.3
DEFAULT_AWAY_MODE: Final = AWAY_OFF
DEFAULT_SKIP_UNCHANGED: Final = True
DEFAULT_HEARTBEAT_MIN: Final = 60
DEFAULT_WINDOW_OPEN_DELAY: Final = 120
DEFAULT_WINDOW_CLOSE_DELAY: Final = 60
DEFAULT_BUFFER: Final = 1.0
DEFAULT_DRIVES_SOURCE: Final = True
DEFAULT_MIN_TEMP: Final = 5.0
DEFAULT_MAX_TEMP: Final = 25.0
DEFAULT_STEP: Final = 0.5
DEFAULT_MANUAL_HOURS: Final = 3.0
CONF_TAKES_EXCESS: Final = "takes_excess_heat"  # opt-in: opens along when a small room alone would short cycle (#344)
CONF_EMITTER_KW: Final = "emitter_power"  # kW the room's radiators give at the usual flow temperature
CONF_COMFORT_FALLBACK: Final = "comfort_fallback_minutes"  # early start of a comfort time without a model
DEFAULT_COMFORT_FALLBACK: Final = 60
DEFAULT_ECO_TEMP: Final = 15.0
DEFAULT_WARM_TEMP: Final = 19.0
DEFAULT_NO_SCHEDULE_TEMP: Final = 15.0
DEFAULT_INITIAL_SCHEDULE: Final = "default_week"

# Schedule state of a room, attribute schedule_state
SCHEDULE_ACTIVE: Final = "active"
SCHEDULE_NONE: Final = "none"  # no schedule: holds the temperature without schedule
SCHEDULE_OFF: Final = "off"  # scheduling off: the room is the user's
SCHEDULE_SUSPENDED: Final = "suspended"
SCHEDULE_BLOCKED: Final = "blocked"  # the schedule file can't be used

# Learning features (options)
CONF_LEARNING: Final = "learning"
CONF_LEARN_ROOM: Final = "learn_room"  # subentry id of the room the night model follows
CONF_LEARN_COMFORT_WEEKDAY: Final = "learn_comfort_weekday"
CONF_LEARN_COMFORT_WEEKEND: Final = "learn_comfort_weekend"
CONF_LEARN_OUTDOOR: Final = "learn_outdoor"
CONF_LEARN_WEATHER: Final = "learn_weather"
CONF_LEARN_GAS: Final = "learn_gas"
CONF_LEARN_FLAME: Final = "learn_flame"
CONF_LEARN_DHW: Final = "learn_dhw"
CONF_LEARN_CH_ACTIVE: Final = "learn_ch_active"
CONF_LEARN_DHW_RATE: Final = "learn_dhw_rate"  # m³ of gas per burner minute on hot water
CONF_LEARN_WATER: Final = "learn_water"
CONF_LEARN_RETURN: Final = "learn_return"
CONF_LEARN_MAX_CH: Final = "learn_max_ch"  # boiler maximum CH (flow) setpoint, read only
CONF_LEARN_MIN_POWER: Final = "learn_min_power"  # kW, boiler minimum burner power; measured when empty
CONF_LEARN_MEMBER_ID: Final = "learn_member_id"  # boiler OpenTherm member ID (ID 3), read only
CONF_LEARN_MAX_CAPACITY: Final = "learn_max_capacity"  # boiler maximum capacity in kW (ID 15), read only
CONF_LEARN_MIN_MODULATION: Final = "learn_min_modulation"  # boiler minimum modulation in % (ID 15), read only
CONF_LEARN_FLOW_REQUEST: Final = "learn_flow_request"  # flow temperature the thermostat asks for
CONF_LEARN_DHW_SETPOINT: Final = "learn_dhw_setpoint"  # boiler hot water setpoint, read only
CONF_LEARN_PEOPLE: Final = "learn_people"
CONF_LEARN_KP: Final = "learn_kp"
CONF_LEARN_KI: Final = "learn_ki"
CONF_LEARN_KD: Final = "learn_kd"
CONF_LEARN_INTEGRAL: Final = "learn_integral"
CONF_LEARN_DIYLESS: Final = "learn_diyless"  # read boiler telemetry from a DIYLess on stock firmware
CONF_LEARN_AUTO_APPLY: Final = "learn_auto_apply"  # write the PID advice to the Kp/Ki numbers
CONF_LEARN_EARLY_STOP: Final = "learn_early_stop"  # stop top-ups early by the predicted coast (#164)
CONF_LEARN_CURVE: Final = "learn_curve"  # the flow limit follows the outdoor temperature per band (#75)
CURVE_BANDS: Final = ("below_0", "0_8", "8_15", "above_15")  # the learning's outdoor bands


def curve_key(band: str) -> str:
    """The option with your flow limit for an outdoor band (empty: the learned one)."""
    return f"learn_curve_{band}"


CONF_LEARN_GAS_BEFORE6: Final = "learn_gas_price_before6"
CONF_LEARN_GAS_AFTER6: Final = "learn_gas_price_after6"
EXP_ENTITY_KEYS: Final = (
    CONF_LEARN_OUTDOOR,
    CONF_LEARN_WEATHER,
    CONF_LEARN_GAS,
    CONF_LEARN_FLAME,
    CONF_LEARN_DHW,
    CONF_LEARN_CH_ACTIVE,
    CONF_LEARN_WATER,
    CONF_LEARN_RETURN,
    CONF_LEARN_MAX_CH,
    CONF_LEARN_FLOW_REQUEST,
    CONF_LEARN_MEMBER_ID,
    CONF_LEARN_MAX_CAPACITY,
    CONF_LEARN_MIN_MODULATION,
    CONF_LEARN_DHW_SETPOINT,
    CONF_LEARN_PEOPLE,
    CONF_LEARN_KP,
    CONF_LEARN_KI,
    CONF_LEARN_KD,
    CONF_LEARN_INTEGRAL,
    CONF_LEARN_GAS_BEFORE6,
    CONF_LEARN_GAS_AFTER6,
)
DEFAULT_COMFORT_WEEKDAY: Final = "07:30:00"
DEFAULT_COMFORT_WEEKEND: Final = "08:00:00"
DEFAULT_DHW_RATE: Final = 0.019  # until measured; measured on one boiler, about 11 kW on hot water
EXP_SUMMARY_HOUR: Final = 21  # fixed: the night model measures the evening drop from 21:00
SERVICE_GET_LEARNING_HISTORY: Final = "get_learning_history"
SERVICE_EXPORT_LEARNING_DATA: Final = "export_learning_data"
DOCS_LEARNING_URL: Final = "https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/docs/learning.md"
DOCS_SHADOW_URL: Final = "https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/docs/shadow-mode.md"

# Presets
PRESET_ECO: Final = "eco"
PRESET_WARM: Final = "warm"

# Why a room is held off although its own mode is heat
PAUSE_WINDOW: Final = "window"
PAUSE_AWAY: Final = "away"
PAUSE_MANUAL: Final = "manual"

# Services
SERVICE_PAUSE_ROOM: Final = "pause_room"
SERVICE_RESUME_ROOM: Final = "resume_room"
SERVICE_SET_ALL_OFF: Final = "set_all_off"
SERVICE_SET_SCHEDULE: Final = "set_schedule"
SERVICE_RESUME_SCHEDULE: Final = "resume_schedule"
SERVICE_SET_OVERRIDE: Final = "set_override"
SERVICE_SET_GUEST_MODE: Final = "set_guest_mode"
SERVICE_SET_PRESETS: Final = "set_presets"
UNTIL_NEXT_CHANGE: Final = "next_change"
UNTIL_PERMANENT: Final = "permanent"  # until I change it: Back to schedule ends it
SERVICE_SUSPEND_SCHEDULES: Final = "suspend_schedules"
SERVICE_RESUME_SCHEDULES: Final = "resume_schedules"

# Remote room temperature on the heat source: at most one write a minute, and
# the value that hands the thermostat back to its own sensor (EMS-ESP: outside 0 to 100)
REMOTE_TEMP_MIN_INTERVAL_S: Final = 60
REMOTE_TEMP_RELEASE: Final = -1
SENSOR_LOST_AFTER_S: Final = 300  # a room sensor without a reading this long has failed (#529)

# Seconds an issued write counts as "in flight" before it may be resent
WRITE_GRACE_S: Final = 120
EXT_TEMP_MIN_INTERVAL_S: Final = 300  # between changed values to one TRV input (#525)
# Debounce for recomputing after a burst of state changes
RECOMPUTE_COOLDOWN_S: Final = 1.0

WINNER_OFF: Final = "Off"


def signal_update(entry_id: str) -> str:
    """Dispatcher signal fired after every recompute."""
    return f"{DOMAIN}_{entry_id}_update"
