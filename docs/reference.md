# Reference

Every entity, attribute and service the integration creates. Entity ids follow the names you gave: `<system>` is the heating system's name, `<room>` a room's name. You can rename any entity in Home Assistant; the integration finds them by their unique id.

## Per room

Each room is a device with these entities.

| Entity | What it is |
|---|---|
| `switch.<system>_someone_is_home_guest_mode` | Guest mode: on, the house counts as occupied whatever presence says. Attribute `until`. See [Away](away.md#guest-mode) |
| `climate.<room>` | The room's virtual thermostat: Heat/Off, target, presets **Eco** and **Warm** (a target set by hand shows as **Manual**). Mode, preset and target survive a restart, a new entity id, and being disabled for a while |
| `binary_sensor.<room>_paused` | On while the room is set to heat but held off |
| `binary_sensor.<room>_window` | Only with window sensors: open or closed after the open and close delays, as the heating sees it |
| `sensor.<room>_why_this_target` | Diagnostic. Why the room has its target: the rule that won, as one of the reasons below |

**Attributes of `climate.<room>`:**

| Attribute | Meaning |
|---|---|
| `role` | `winner`, `passenger`, `calls_for_heat`, `waiting`, `reached`, `paused` or `off`. See [Rooms](rooms.md#what-you-see-on-the-card) |
| `paused_reason` | `window`, `manual` or `away` while paused, otherwise empty |
| `manual_pause` | `true` after `pause_room`, until `resume_room` |
| `window_open` | `true` while a window counts as open |
| `effective_target` | The target actually sent to the TRVs and the heat source: the room's target, its eco temperature when away lowers rooms, or the off temperature while off or paused. The TRVs of the winner, and of the room that sets the flow, get this plus the overshoot buffer |
| `is_winner` | `true` while this room drives the heat source |
| `drives_heat_source` | The room's **Drives the heat source** setting (always `false` for a bypass room). See [Rooms](rooms.md#drives-the-heat-source) |
| `bypass` | `true` for a room set to **Always open (bypass)**. See [Rooms](rooms.md#always-open-bypass) |
| `sensor_lost` | The room temperature sensor failed: `trv` (holds Eco on the valve's temperature), `off` (no temperature at all, shut down) or `open` (bypass room). None while it works ([what happens](rooms.md#when-the-room-sensor-fails)) |
| `devices` | The room's own devices as entity ids: `trvs` (list), `sensor` (temperature sensor), `windows` (list, empty without window sensors or with the Windows feature off) and `pump` (the [floor heating pump](rooms.md#floor-heating-pump), or none) |
| `valves` | Each radiator valve as the integration reads it, by entity id: `position` (how far it is open in %, or none) and `open` (`false`: it says it isn't heating, or is open 10 % or less; none: it doesn't say, which counts as open). See [Closed valves](how-it-works.md#closed-valves) |
| `external_sensor_ignored` | `true` while a TRV external sensor select is not on its remote option (or switch is off) and the room sensor works. See [Rooms](rooms.md#trv-external-sensor-selects-and-switches) |
| `schedule_state` | `active` (follows its schedule), `none` (no schedule: holds the Temperature without schedule), `off` (scheduling off), `suspended`, `blocked` (schedule file can't be used). See [Schedules](schedules.md) |
| `next_change` | Next schedule change: `at` (local time), `preset` and `mode` (`at`, or `by` for a comfort time), or none |
| `override` | The change by hand in force: `target`, `preset`, `until` (local time, none for until I change it) and `keep_when_away`, or none |
| `override_until` | When a change by hand ends (local time), or none |
| `presets` | The system's presets in order: `id`, `name`, `color`, and this room's `temperature` (none: not used) |
| `sun_assist` | While the preset waits for the sun: `status` (`pending`, `holding`), `hold`, `check_at` (local time), or none. See [Sun assist](sun-assist.md) |
| `shadow` | `true` in [shadow mode](shadow-mode.md): the target is what it would set; nothing is sent |
| `comfort` | When the next schedule change is a *warm by* to a warmer preset: `at`, `preset`, `starts` (local times), `minutes_early`, `learned` (from the heat-up model), `why` (`learning_off`, `no_room_temperature`, `no_outdoor_or_flow_limit`, `not_learned_yet`, `too_slow`, or none) and `started`; otherwise none. See [Comfort times](schedules.md#comfort-times-warm-by) |

The room's `hvac_action` is heating while it is the winner or a passenger and the heat source runs, idle otherwise, and off while it is off or paused.

**Attribute of `binary_sensor.<room>_paused`:** `reason`, the same values as `paused_reason`.

**`sensor.<room>_why_this_target`** (also the `decision` attribute of `climate.<room>`, with `reason` in it). The state is the rule that set the target, the first that applies in this order:

| Reason | The target comes from |
|---|---|
| `bypass` | Always open (bypass): its TRVs get their highest target, whatever the room does |
| `off` | The room is switched off: the off temperature |
| `window` | A window or door is open: the off temperature |
| `paused` | Paused with `pause_room`: the off temperature |
| `away` | Everybody is away and rooms go off: the off temperature |
| `preset_off` | Its preset means Off (Off, or a preset this room doesn't use): the off temperature, no heat asked |
| `frost_guard` | Its preset means Off, but the room is below the off temperature: it heats to the off temperature |
| `away_eco` | Everybody is away and rooms are lowered: its eco temperature |
| `override` | A change by hand on a room with a schedule |
| `sun_assist` | The preset waits for the sun: the hold temperature |
| `comfort_time` | A *warm by* switch point started its warmer preset early: that preset's temperature |
| `schedule` | The schedule's switch point |
| `manual` | Scheduling off, a change by hand that ends by itself |
| `scheduling_off` | Scheduling off: the target or preset you set |
| `no_schedule` | No schedule yet: the Temperature without schedule |
| `suspended` | Schedules are suspended: the Temperature without schedule |
| `schedules_blocked` | The schedule file can't be used: the Temperature without schedule |

Attributes: `target` (what goes to the TRVs and the heat source, as `effective_target`), `preset`, `params` (what the rule needs to explain itself: the preset, `until` and `keep_when_away` of a change by hand, `next_change` and `next_preset` of the schedule, `then` of a change by hand with scheduling off, `eco_temperature`, `off_temperature`, `temperature`, or sun assist's `status`, `hold` and `check_at`) and `adjustments`, what applies on top: `shadow` (shadow mode: what it would do, nothing is sent), `winner` (drives the heat source), `overshoot_buffer` (its TRVs get the buffer: the winner, or the room that sets the flow), `heats_along` (**Drives the heat source** off), `takes_excess_heat` (its valves open for the boiler's excess heat, #344), `waits_for_excess_heat` (a small room held back instead of firing the boiler), `early_stop` (a top-up stopped early by its predicted coast: the heat source gets a lower target), `valves_closed` (every valve closed, the heat request is stopped), `valve_exercise` (its valves are open for the weekly valve exercise), `pump_run` (its floor heating runs for the weekly run), `guest_mode` (nobody home, guest mode keeps the schedule) and `kept_when_away` (a change by hand that stays when everyone leaves).

## System entities

The heating system is a device with these entities.

| Entity | What it is |
|---|---|
| `sensor.<system>_winning_room` | The name of the room that drives the heat source, or `Off` |
| `sensor.<system>_winning_room_temperature` | That room's temperature. The process value for a firmware PID such as [`thermostat.yaml`](hardware.md#esphome-opentherm-thermostat-thermostatyaml) |
| `sensor.<system>_shadow_report` | Only in [shadow mode](shadow-mode.md): the day of the trial. Attributes: `started`, `heating_from` (`flame`, `ch_active`, `heat_source` or none), `week` (the last 7 days: `house` and per room), `days` (each of the last 7 days, with `compared`: minutes the integration would have started (`first`) and stopped (`last`) later, negative is earlier), `flags`, `would` (the last writes it would have made), `today` (per room and `_house`, 96 quarters of an hour: minutes it would heat, minutes heated) and `readiness` (before Control: `ready`, `missing` (`no_heating_sensor`, `learning_off`), `rooms` still learning with their `warm_ups`, `needed`) and `estimates` (`true` once gas per degree-day is proven; then `week.house.estimate` has `m3_per_hour` and `difference_m3`) |
| `sensor.<system>_delta_temperature_legacy` | Disabled by default. The winner as one JSON state (`area`, `target`, `curr`, `delta`) for dashboards that expect that format |

**Attributes of `sensor.<system>_winning_room`:**

| Attribute | Meaning |
|---|---|
| `area` | The winning room's area, or its name when it has none |
| `target` | The target sent to the heat source |
| `current` | The winning room's temperature |
| `delta` | Target minus temperature |
| `present` | `false` while everybody is away (see [Away](away.md)) |
| `valves_closed` | `true` while every TRV is closed and the heat request is stopped (see [Closed valves](how-it-works.md#closed-valves)) |
| `boiler_entities` | The boiler entities the integration knows from its settings, for the card's Boiler view and the [overview card](overview-card.md) when their own options are not set: `flow_temp`, `return_temp`, `flow_setpoint`, `boiler` (central heating active), `hot_water`, `flame`, `flow_limit`, `outdoor`, and the boiler PID's `kp`, `ki` and `kd` |
| `heat_source` | The heat source's `type` (`climate`, `switch` or `otgw`) and `entity`, for the overview card |

**Learning features** add sensors to the heating system when they are switched on: gas per degree-day, night prediction, last warm-up overshoot, PID advice, warm-up, learning progress, heat-up model, hold profile, heating curve learned and boiler minimum power, plus the learning events entity (see [Live sensors and events](learning.md#live-sensors-and-events)) and the **Export learning data** button `button.<system>_export_learning_data` (see [Share your learning data](share-learning-data.md)). Their states and attributes are in [Learning features](learning.md#where-each-feature-stands). They also add diagnostic sensors with long-term statistics for the numbers worth following over a season (see [Long-term statistics](learning.md#long-term-statistics)).

**DIYLess boiler telemetry**, when switched on, adds `binary_sensor.<system>_boiler_flame`, `_boiler_hot_water`, `_boiler_central_heating`, `_boiler_fault` and `sensor.<system>_boiler_flow_temperature`, `_boiler_requested_flow_temperature`, `_boiler_modulation`, `_boiler_water_pressure`, read from the thermostat over MQTT (see [Thermostat](thermostat.md#boiler-telemetry-from-the-stock-firmware)).

More attributes:

| Sensor | Attribute | Meaning |
|---|---|---|
| PID advice | `per_room` | Advice per room with enough warm-ups, observe only. See [Advice per room](learning.md#advice-per-room) |
| Night prediction | `cooling_per_room` | Cooling time constant per room. See [Cooling per room](learning.md#cooling-per-room) |
| Last warm-up overshoot | `return_avg`, `condensing_pct`, `gas_used`, `cost` | Per warm-up: average return, [condensing share](learning.md#condensing-share), gas and [cost](learning.md#cost-per-warm-up-and-per-day) |
| PID advice | `check` | The automatic check or probe in progress (since v2.2.0) |
| Night prediction | `last_error`, `last_night` | How far off the last night's prediction was (since v2.2.0) |

## What goes into the history

Home Assistant's history (the recorder) keeps every state, but not all the attributes: the large ones would be stored again at every change of temperature. They are all there on the live entity, only not in its history:

- `climate.<room>`: not `devices`, `valves`, `decision`, `flow`, `schedule`, `presets`, `next_change`, `sun_assist`, `comfort` or `manual_change_hours`. Temperatures, preset, `role` and the other flags are kept.
- `sensor.<room>_why_this_target`: the reason is kept, not `params` and `adjustments`.
- `sensor.<system>_winner`: not `boiler_entities` and `heat_source`.
- The learning sensors and the shadow report: their values are kept, their large attributes are not. To follow a number over time, use its [own sensor](learning.md#long-term-statistics).

## Services

| Service | Fields | What it does |
|---|---|---|
| `cloudless_multiroom_thermostat.pause_room` | target: room climate entities | Hold a room off until resumed, keeping its mode and target |
| `cloudless_multiroom_thermostat.resume_room` | target: room climate entities | End a manual pause |
| `cloudless_multiroom_thermostat.set_all_off` | `config_entry_id` (optional) | Set every room to Off, or only the rooms of that heating system |
| `cloudless_multiroom_thermostat.set_schedule` | room climate; `week`, `scheduling` | Save a room's week schedule, or turn scheduling on or off. See [Schedules](schedules.md#actions) |
| `cloudless_multiroom_thermostat.set_override` | room climate; `temperature` or `preset`, `until` or `duration`, `keep_when_away` | A change by hand on a room (with scheduling off: for the room's own time). See [Schedules](schedules.md#changes-by-hand) |
| `cloudless_multiroom_thermostat.resume_schedule` | room climate | End a change by hand: back to the schedule |
| `cloudless_multiroom_thermostat.set_presets` | `presets`, `temperatures`, `config_entry_id` (needed with more than one system) | The preset list and each room's temperature per preset. See [Presets](schedules.md#presets) |
| `cloudless_multiroom_thermostat.set_guest_mode` | `on` (default true), `until` or `duration`, `config_entry_id` (optional) | Someone is home: presence is ignored until switched off or the end. See [Away](away.md#guest-mode) |
| `cloudless_multiroom_thermostat.suspend_schedules` | `config_entry_id` (optional) | Rooms with a schedule hold the Temperature without schedule |
| `cloudless_multiroom_thermostat.resume_schedules` | `config_entry_id` (optional) | Rooms follow their schedules again |
| `cloudless_multiroom_thermostat.export_learning_data` | `days` (default 14), `house_type`, `build_year`, `radiators`, `boiler` (all optional), `config_entry_id` (needed with more than one system) | Write the learning data, scrubbed, to a local file to share if you choose, and show a notification with a download link and a prefilled issue link. Also returns `issue_url`. See [Share your learning data](share-learning-data.md) |
| `cloudless_multiroom_thermostat.get_learning_history` | `kind`, `days` (default 14), `config_entry_id` (needed with more than one system) | Returns the records of one learning file. See [Live sensors and events](learning.md#live-sensors-and-events) |

The room climates also take the standard climate services: `climate.set_hvac_mode` (`heat`, `off`), `climate.set_temperature` and `climate.set_preset_mode` (`eco`, `warm`).

## Card

The integration serves the [Cloudless Thermostat Card](card.md) at `/cloudless_multiroom_thermostat/heating-control-card.js` and adds it to the dashboard resources at startup. Card type: `custom:heating-control-card`.

## Files

Learning features data: `config/cloudless_multiroom_thermostat/<entry id>/`: warm-ups (`episodes.jsonl`, with the minute samples of each next to it), nights (`nights.jsonl`), gas days, heat-up model (`heatup.jsonl`), hold profile (`hold.jsonl`), heating curve (`curve.jsonl`) and state files. See [Data and privacy](learning.md#data-and-privacy).
