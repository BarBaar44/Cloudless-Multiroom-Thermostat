# Cloudless Thermostat Card

Formerly called Heating Control Card. The card type stays `custom:heating-control-card`, so existing dashboards keep working.

**In one sentence:** a dashboard card that shows every room and what the boiler is doing, and lets you set rooms to Heat or Off and change their targets.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card.png" alt="Cloudless Thermostat Card" width="412"></p>

For the whole system on one screen, see the [Cloudless Overview Card](overview-card.md).

## When you want it

On any dashboard where you want to see or change the heating. It ships with the integration: no separate install.

## How to turn it on

Reload the browser once after installing or updating the integration, then add a card of type `custom:heating-control-card` to a dashboard. It finds the rooms by itself. The card also has a visual editor in the dashboard UI.

### How it gets on your dashboard

The integration serves the card at `/cloudless_multiroom_thermostat/heating-control-card.js` and adds it to your dashboard resources when Home Assistant starts, with the integration version in the URL so your browser loads the new card after an update. Reload the browser once after installing or updating.

**Dashboards in YAML mode** (`resource_mode: yaml`) can't be changed by an integration. Add the resource yourself; the log shows the exact URL:

```yaml
lovelace:
  resources:
    - url: /cloudless_multiroom_thermostat/heating-control-card.js
      type: module
```


**Had the separate Cloudless Thermostat Card installed?** Remove it in the Marketplace, and remove its entry under **Settings > Dashboards > ⋮ > Resources** if it is still there. Your dashboards keep working: the card type stays `custom:heating-control-card`. The log warns while both copies are installed.

When you remove the last heating system, the integration removes its resource again.

## Settings

```yaml
type: custom:heating-control-card
```

That shows every room, sorted by name. To pick and order rooms, or rename one:

```yaml
type: custom:heating-control-card
thermostats:
  - climate.living_room
  - climate.office
  - entity: climate.room_tim
    name: Tim
```

With a list, the header still speaks for the whole house: a card that shows only the living room says the boiler is heating for the bedroom when the bedroom wins.

All options are optional:

| Option | Default |
|---|---|
| `title` | `Heating` |
| `thermostats` | every room of the integration, sorted by name. A list of entities, or objects with `entity`, `name`, `step`, `on_mode` |
| `show_off` | `true`. With `false`, rooms that are off are hidden |
| `boiler` | `binary_sensor.main_thermostat_central_heating_active` |
| `hot_water` | `binary_sensor.main_thermostat_domestic_hot_water_active` |
| `flame` | `binary_sensor.diyless_thermostat_flame_on` |
| `modulation` | `sensor.thermostat_relative_modulation_level`, shown while the burner fires |
| `ch_enabled` | `switch.main_thermostat_central_heating_enabled` |
| `fault` | `binary_sensor.main_thermostat_fault_indication` |
| `pressure` | `sensor.thermostat_water_pressure_in_ch_circuit` |
| `water_flow` | none. A sensor in L/min, e.g. `sensor.watermeterkit_water_meter_kit_current_usage` |
| `flow_temp` | The flow water temperature in the [Boiler view](#boiler). Left out: the **Flow water temperature** on the learning page, else `sensor.thermostat_water_temperature` |
| `return_temp` | The return water temperature in the Boiler view. Left out: the **Return water temperature** on the learning page, else `sensor.thermostat_return_water_temperature` |
| `flow_setpoint` | The flow asked for, in the Boiler view. Left out: the flow setpoint of Flow from the integration, else the **Requested flow temperature** on the learning page, else `number.thermostat_central_heating_flow_setpoint` |
| `history_hours` | `24`. The period the Boiler view opens with; `0` hides the Boiler view |
| `pressure_min` | `1.4` (bar) |
| `pressure_max` | `2.7` (bar) |
| `step` | each room's `target_temp_step`, else `0.5` |
| `on_mode` | `heat` |
| `colors` | see below |

The boiler entity defaults are the names of an ESPHome OpenTherm thermostat ([`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml)); point them at your own. Set any entity option to `null` to switch that part off. The card also has a visual editor in the dashboard UI.

The YAML setup from before the integration (`climate.virtual_thermostat_*`, `sensor.delta_temperature`, `heating_area`, a room's `paused` entity, the 0.2 `climate:` key) is no longer supported. The card ignores those keys and logs a warning in the browser console.

### Colors

Each key takes any CSS color (`"#ff9800"`, `orange`, `var(--orange-color)`) or `[r, g, b]`. Leave a key out to keep its default. The visual editor has them under **Colors**.

```yaml
type: custom:heating-control-card
colors:
  hot_water: "#ffb300"
  pumping: teal
```

| Key | Used for | Default |
|---|---|---|
| `heating` | flame icon, header text and winning row while the burner fires | `#ff5722` |
| `hot_water` | shower head during a hot water run | `var(--amber-color)` |
| `pumping` | pump icon | `var(--disabled-color)` |
| `idle` | icon when the boiler is idle | `var(--disabled-color)` |
| `offline` | icon when the thermostat is offline | `var(--disabled-color)` |
| `fault` | fault banner, border and header | `var(--error-color)` |
| `warning` | pressure icon and warning line | `var(--error-color)` |
| `room` | Heat buttons, Heating along, Paused, pending targets | `var(--state-climate-heat-color)` |
| `water` | water flow text and line | `var(--light-blue-color)` |
| `accent` | primary buttons, selection and focus in the card and its dialogs | `#ff8100` |
| `override` | changes by hand that expire, on rows and the today strip | `#ffb26b` |

Preset colours (Eco, Warm and your own) are not set here but per preset with the `set_presets` action (the card's presets dialog), so every card and the whole house view show the same colour for a preset. Without one, Eco is teal, Warm orange and Off grey.

## What you see on the card

It shows every room with its temperature, target, Heat/Off and [role](rooms.md#what-you-see-on-the-card), highlights the room the boiler heats for, and shows the boiler state: heating, pumping or hot water, modulation, faults and pressure warnings.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-examples.png" alt="Cloudless Thermostat Card in six states: hot water, cold tap, idle, heating, all rooms, boiler fault" width="720"></p>

With several rooms every room shows its role, and the room the boiler heats for is highlighted. In the middle the boiler runs for hot water while the Master Bedroom calls for heat; on the right nobody is home and the Master Bedroom is paused for an open window:

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-roles.png" alt="Three Cloudless Thermostat Cards: heating with rooms heating along, hot water with a room calling for heat, and everybody away with a window open" width="900"></p>

The house button at the top right opens the [overview card](overview-card.md) full screen. It is there while **Cloudless** is in Home Assistant's left-hand menu. It turns into a blinking yellow exclamation mark when a room gets more heat from the boiler than it can take: tap it and [choose where that heat goes](rooms.md#excess-heat).

### Schedules

Each room gets a schedule line and a thin strip for today in its presets' colours, with a now marker. See [Schedules](schedules.md).

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-schedules.png" alt="Rooms view: five rooms with their schedule lines, the Master Bedroom driving the boiler and three rooms heating along, the Office off until Eco at 00:00" width="412"></p>

| The line says | Means |
|---|---|
| Eco · Warm at 16:00 | Follows its schedule: Eco now, Warm from 16:00 |
| Manual 20.5° until 17:00 | A change by hand, hatched on the strip; *stays when away* when kept |
| Sun assist · Warm waits, checks 08:00 | [Sun assist](sun-assist.md) holds while the sun warms the room |
| Sleep → Off (not used here) | A preset this room doesn't use means Off |
| Scheduling off · you control it | The room is yours, as before v2 |
| Warms up when another room heats the boiler | Scheduling off for a room that only heats along: it never starts the boiler itself |
| Warms to 18° · too much heat for Office | The Office alone can't take the boiler's smallest flame, so this room takes the rest, up to the maximum you chose ([excess heat](rooms.md#excess-heat)) |
| Warms up without a maximum · too much heat for Office | The same, with **No maximum** chosen |
| Too small for the boiler · choose rooms for the extra heat | The boiler keeps switching on and off for this room. Tap the yellow exclamation mark to [choose where the heat goes](rooms.md#excess-heat) |
| Too small for the boiler · the chosen rooms can't take it all | You chose rooms, but the boiler still switches on and off: choose more, or let them get warmer |
| Still warm · took excess heat until 08:20 | Why the room is above its target, up to three hours afterwards |
| Until 23:00, then Off | Scheduling off with a change by hand: when it ends and what comes back ([Changes by hand](schedules.md#changes-by-hand)) |
| Suspended · holds 15° | Schedules are suspended for the house |
| No schedule · holds 15° | The row is hatched, targets are locked, and it offers **Make schedule** (starts with Warm from 07:00 to 22:00 and Eco the rest of the day, every day) and **Scheduling off** |

**Changing a target.** − and + step the target; hold them to keep going. A room that is off shows where + starts (its room temperature, or what its schedule says), and a target above the room temperature turns it on. Tap the target to type a value and choose how long it lasts.

**Today.** Every room on one timeline for today, with changes by hand hatched and a now marker, and **Coming up**: the changes still to come today (rooms that switch at the same time to the same preset share a line). Tap a room to edit its schedule on today, or to make one.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-today.png" alt="Today view: every room on one timeline with a now marker, and the changes coming up" width="412"> <img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-week.png" alt="Week view: the Attic's week in Sleep, Warm and Eco, with Presets, Copy to room and Turn off schedule" width="412"></p>

**Presets.** **Presets** in the Week view or the editor opens a grid of rooms by presets. Tap a temperature to change it (or to set *not used* for a preset you added: Off in that room), tap a preset to rename it, pick its colour or remove it (Eco and Warm stay), and **+ Add preset** (up to 10). **Save** sends everything at once.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-presets.png" alt="Presets dialog: every room by Eco, Warm and Sleep, the Office with Sleep not used, and + Add preset" width="412"></p>

**Week and editing.** With schedules, the card adds the **Today** and **Week** views next to **Rooms** (Week: one room, seven day lanes, its presets with their temperatures). Tap a day, or a room's schedule line, to edit:

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-schedule-editor.png" alt="Schedule editor on a wide screen: the Living Room's week in Sleep, Warm and Eco, with the selected block's times, presets and Warm by in the side panel" width="824"></p>

- The room dropdown at the top switches to another room's schedule: every room, also rooms the card doesn't list, with scheduling off or without a schedule. Such a room shows that it has no schedule, without a grid: **Make schedule** starts from the default week; with scheduling off, **Use its last week** brings back the week it had (or start from the default week). **Save** turns its schedule on. With unsaved changes the editor asks first (**Save and switch**, **Discard** or **Stay**).
- On a wide screen (900 px or more, a tablet or a desktop) the editor shows the whole week. Every switch point has a white grip: drag it to change its time (15 minute steps, the time shows while you drag); dragged onto the next switch point, the block in between goes, so a block can run to 00:00 or 24:00. Drag a block to move it whole. Tap a block to select it, tap it again to split it there. The side panel steps the selected block's start and end with − and +. Pick a preset there to change the block. **Split block** cuts the selected block in two at its middle, the second half in another preset: the way to start on a day that is one block. Drag a preset from the palette or the side panel onto a day to drop an hour of it there, centred where you let go (the time shows while you drag). To paint, tap a preset in the palette, then drag over a day (or down over more days for the same range on each); a tap adds an hour of it. One stroke per tap on the preset. Drag a day's name onto the days below or above it to copy it there; **Copy day to…** copies the selected day to other days (tap a day again to undo its copy); **Remove block** gives its time to the block before it.
- On a phone the editor shows one day as a list of switch points, each with a time (15 minute steps) and a preset, plus **Add switch point**, and **Also use for** to save the same day for other days.
- **Undo** and **Redo** (Ctrl+Z, Ctrl+Y) step back and forward through your changes until you save; a whole drag is one step.
- **Save** sends the whole week. A day has at most 12 switch points; the editor says which day has too many.
- **Copy to room…** in the Week view gives other rooms this week. It warns first when a room doesn't use one of its presets (there it means Off), and changes by hand in those rooms end.
- **Turn off schedule** gives the room back to you (scheduling off); **Turn schedule on** returns to the week it had.

**Changing a target.** The − and + buttons change it until the next schedule change. Tap the target itself for **Keep this until**: next schedule change, 1 hour, 3 hours or until I change it, and **Keep when everyone is away**; **Back to schedule** ends a change by hand.

**Header pills.** **Schedule** suspends every room's schedule (the pill then reads **Suspended**; tap to resume). **Guest mode** appears when the [Guest mode](away.md#guest-mode) feature is on: start it until you turn it off or until a set time.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-suspended.png" alt="Schedules suspended: the Suspended pill in the header and every room Suspended, holds 15°, while the boiler runs for hot water" width="412"></p>

A refused change (a room without a schedule, for example) shows its reason at the bottom of the screen.

**Rooms the card doesn't list.** A card with a `thermostats` list still counts every room in the header: tap **N rooms without a schedule** for a list of all of them, each with **Make schedule** and **Scheduling off**.

The card writes only to the room climates, the single source of truth per room. Everything downstream (TRVs, the overshoot buffer for the winner, the boiler setpoint) is the integration's job, exactly as with any other change to a room. The rooms tell the card which one is the winner, each room's role and why a room is paused, so no extra sensor is needed.

### Learning

With the [learning features](learning.md) on, the card gets a **Learning** view (next to **Rooms**, also without schedules):

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-learning.png" alt="Learning view: what it does now, progress of gas per degree-day, the night model and the PID advice, the warm-ups of the last 14 days and what it learned" width="412"></p>

- **Now:** the warm-up in progress (room, from and to, since when), the PID advice with the automatic check in progress, and the night model's start for the morning with how far off last night was.
- **Progress:** gas per degree-day, the night model and the PID advice, each *learning* or *proven*, with what is still needed ([When a feature is proven](learning.md#when-a-feature-is-proven)). A full bar that still isn't *proven* is amber and says why, for example the night model has its 30 nights but its average error is above 0.3 °C.
- **Warm-ups, last 14 days:** the last 12, newest first: warm-up or top-up, from and to in how many minutes and the overshoot, or why one isn't used for the advice (*schedule changed*, *target changed by hand*, *long hot water run* and so on). It comes from `get_learning_history` and refreshes when a warm-up ends.
- **Graphs:** minutes to target against outdoor temperature (dashed line: what the model expects per band; the caption names the most common reason warm-ups weren't used), overshoot per warm-up (a colour per room when there are several, a line at 0), the night model's error per night by date (above 0 means the night ended warmer than predicted) and the heating curve with its fitted line on top. Tap a dot or bar for its details. **Zoom in:** drag across a graph to zoom to that stretch, or ctrl + scroll over it (on a phone, drag sideways). A short press still opens a dot's details. The warm-up and heating curve graphs zoom on the outdoor temperature (at least 2°), the overshoot and night graphs on a range of warm-ups or nights (at least 5). A bar shows the window with buttons to move colder or warmer (older or newer), zoom out and show the whole range. The window stays when the graphs refresh.
- **What it learned:** the heat-up model, hold profile, heating curve and boiler minimum power, the hold profile as a small table per room (the coast after a top-up per time of day, how many top-ups, how closely it was predicted), the rest one line each.

Tap a line to open its sensor. All of it is read only: the learning settings stay in the integration's options.

### Boiler

When the boiler entities exist, the card gets a **Boiler** view: what the boiler did over the last 24 hours (or 6 hours, 3 days, 7 days: tap a period), and for which rooms. It reads Home Assistant's own history (the recorder), so it works back as far as the recorder keeps.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-boiler.png" alt="Boiler view, 24 h: burner time and starts with a short cycling hint, which room drove the boiler, flow and modulation over the day" width="412"></p>

- **The numbers on top:** burner time and number of starts, with the average burn. Six starts or more at under 10 minutes a burn is marked as **short cycling**. **Condensing** is the share of heating time with the return below 55 °C (hot water runs left out): the lower your water, the more the boiler condenses and the less gas it uses. **Flow above return** is the average spread while heating. **Drove the boiler** and **Heated along** say per room how long it was the room that made the boiler run, or got heat while another room did.
- **The chart:** flow, return and the flow asked for (dashed), demand (central heating active) shaded, the flame in a strip under the lines (amber for hot water), and the 55 °C condensing line.
- **Floor pump:** with [floor heating](rooms.md#floor-heating-pump) (a room's pump switch), a blue bar above the flame, in the same strip, shows when any room's pump was on. Without one, or when no pump ran in the period, it is left out.
- **Modulation** below it, and a lane per room: drives the boiler, calls for heat, heats along. This comes from the rooms' own role, the same one the Rooms view shows.
- **Zoom in:** drag across the chart to zoom to that stretch, or ctrl + scroll over it. The numbers on top then count only what you see, so you can zoom into one evening or one burn. Arrows move earlier or later, the magnifier zooms out, the last button shows the whole period again. Zooming uses the history already loaded: for more than 7 days, pick a longer `history_hours`.
<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-boiler-zoom.png" alt="Boiler view zoomed in on 11:05 to 15:25, with back, forward, zoom and reset buttons" width="412"></p>

- **The legend is a switch:** tap an item to hide it, tap again to show it. Tap the chart (without dragging) or a room lane to open its entity.

Missing entities just leave their part out: without a flame entity, central heating active counts as burning.

## Language

The card follows the language of your Home Assistant profile: English and Dutch. Another language shows English. A title you set in the card settings and the names of your presets stay as you typed them; the default title "Heating" becomes "Verwarming" in Dutch. The texts are translated in Weblate; to add a language, see [Translating](translating.md#card).

## Common questions

**The card shows "Custom element doesn't exist".** Reload the browser. On a dashboard in YAML mode, add the resource yourself, see [How it gets on your dashboard](#how-it-gets-on-your-dashboard).

**The header says "Thermostat offline".** The boiler or flame entity is unavailable: check the thermostat in ESPHome.

**The boiler state never changes.** The boiler entity defaults are the names of an ESPHome OpenTherm thermostat built from [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml). Point the boiler options at your own entities, or set them to `null`.

**The Boiler view says "No burner history in the recorder".** The boiler and flame entities have no history: check that the recorder keeps them (an `exclude` in `recorder:` drops them), or point `boiler` and `flame` at your own entities.

**Can I show one room but keep the header for the whole house?** Yes: list that room under `thermostats`. The header still says which room the boiler heats for.

## Development

The card's sources are ES modules in [`frontend/src/`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/tree/main/frontend/src/), one per part of the card (rows, boiler view, learning view, schedule editor, dialogs, settings editor). `cd frontend && npm install && npm run build` bundles them with esbuild into the one file the integration serves, [`custom_components/cloudless_multiroom_thermostat/www/heating-control-card.js`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/custom_components/cloudless_multiroom_thermostat/www/heating-control-card.js); commit that file with the sources, CI checks that it matches. The tests run in jsdom against the built file: `npm test`.
