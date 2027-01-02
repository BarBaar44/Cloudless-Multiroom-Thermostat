# Rooms

**In one sentence:** every room is a virtual thermostat with its own sensor, target and valves, and the room that needs heat most drives the boiler.

## When you want it

Always: rooms are the core of the integration. Add every room you want to heat, also rooms without TRVs (they only add heat demand) and rooms that should only heat along (a hallway).

## How to add one

On the integration page, **Add room**. When Home Assistant has areas that no room is named after yet, a first page lets you pick one (or leave it empty for an empty room): the name and the suggestions in step 2 then come from that area, even if you rename the room. Nothing is saved there. Three steps:

1. **Name and temperatures.** Only the name, Eco, Warm and Drives the heat source show; the rest sits under **Advanced**, closed, with defaults that suit most rooms.
2. **Sensors and valves** for that room. When Home Assistant has an area with the room's name, its temperature sensor, TRVs (only thermostats that can heat and cannot cool, so not an air conditioner) and their external temperature inputs and selects come filled in. Check them before you save: a sensor on the TRV itself is never suggested, and when an area has more than one other temperature sensor, none is.
3. **Schedule.** The room starts with Warm from 07:00 to 22:00 and Eco the rest of the day, every day, which you change on the card later. Or turn scheduling off. See [Schedules](schedules.md).

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/add-room.png" alt="Add room, step 1 of 3: name, eco and warm temperature, drives the heat source, and Advanced" width="420"></p>

The gear next to a room edits it, with the first two steps. To put a room in an area, set the area on the room's device page. The [overview card](overview-card.md#put-your-rooms-on-the-right-floor) uses it to show the room on the right floor.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/room-device.png" alt="A room's device page: its climate entity, Paused and Window sensors, Why this target under Diagnostic, Download diagnostics and the activity" width="720"></p>

## Settings

**Step 1: name and temperatures** (from Minimum target down: under **Advanced**)

| Setting | Default | What it does |
|---|---|---|
| Room name | | Also the name of the room's climate entity and device. Must be unique |
| Eco temperature | 15 °C | The target of the **Eco** preset, and the away temperature when away lowers rooms to eco |
| Warm temperature | 19 °C | The target of the **Warm** preset |
| Overshoot buffer | 1.0 °C | Added to the TRV targets only while this room drives the heat source. See [The overshoot buffer](how-it-works.md#the-overshoot-buffer) |
| Drives the heat source | on | Off for a room that may heat along but must never make the heat source run. See below |
| Minimum target | 5 °C | Lowest target you can set |
| Maximum target | 25 °C | Highest target you can set |
| Target step | 0.5 °C | Step of the target in the UI and on the card |
| Change by hand lasts | 3 h | Only with scheduling off: a change by hand ends after this time and the room goes back to how it was. 0: until you change it again. See [Changes by hand](schedules.md#changes-by-hand) |
| Comfort time: start without a model | 60 min | How early a *warm by* switch point starts until the room has learned its warm-up. See [Comfort times](schedules.md#comfort-times-warm-by) |

**Step 2: sensors and valves** (the pump fields: under **Floor heating pump**, closed unless the room has a pump)

| Setting | Default | What it does |
|---|---|---|
| Room temperature sensor | | The room's temperature. Everything in the room works from this number |
| Radiator valves (TRVs) | none | Optional. A room without TRVs only adds heat demand. A TRV can be in one room only. A boiler thermostat or a room of Cloudless itself is refused. [What a TRV needs](#what-a-room-sensor-and-a-trv-need) |
| TRV external temperature inputs | none | Optional. Number entities that receive the room temperature, for example on a Sonoff TRVZB or Shelly BLU TRV |
| TRV external sensor selects | none | Optional. Select entities that tell a TRV to use the external temperature, for example the Sonoff TRVZB temperature sensor select. See below |
| Always open (bypass) | off | Holds the room's TRVs fully open at all times. See below |
| Pump (floor heating) | none | Optional. A switch that runs this room's pump while it asks for heat. See [Floor heating pump](#floor-heating-pump) |
| Pump overrun | | Minutes the pump keeps circulating after the room stopped asking for heat; 0: no overrun. With a pump, fill in this or the return temperature, not both. See [Floor heating pump](#floor-heating-pump) |
| Pump return temperature | | Instead of the minutes: the floor loop's return temperature; the overrun stops once it is within 2 °C of the room. See [Floor heating pump](#floor-heating-pump) |
| Weekly pump run | off | Runs the pump a few minutes when it hasn't run for a week. See [Floor heating pump](#floor-heating-pump) |
| Changes on the TRV count as by hand | on | A target set on the TRV itself (its knob or its own app) becomes a change by hand on the room. Off: the TRV gets the room's target back. See below |
| Window and door sensors | none | Optional. See [Windows](windows.md) |
| Window open delay | 120 s | See [Windows](windows.md) |
| Window close delay | 60 s | See [Windows](windows.md) |

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/room-sensors.png" alt="Add room, step 2: room temperature sensor, TRVs, their external temperature inputs and selects, changes on the TRV and always open" width="420"></p>

**Step 3: schedule** (Add room only)

How the new room starts: Warm from 07:00 to 22:00 and Eco the rest of the day, every day, or **Scheduling off** for a room you control yourself. Shape the week later in the card. See [Schedules](schedules.md).

### Presets

Every room has **Eco** and **Warm**, with the temperatures above, plus any presets you add for the whole house (Sleep, for example) with a temperature per room. Setting a temperature yourself switches the preset to **Manual**; on a room with a schedule that lasts until the next schedule change. Mode, preset and target survive a restart. See [Presets](schedules.md#presets).

### Drives the heat source

Turn it off for a room that may be heated but must never make the heat source run, such as a hallway that cools much faster than the rest of the house and would otherwise keep winning. Such a room:

- never becomes the winner, never starts an on/off heat source and doesn't turn on the central heating enable switch;
- still gets its target on its TRVs, so it heats along whenever another room drives the heat source;
- shows as **waiting** while it is below target and nothing else needs heat;
- still has a schedule: it sets what the room heats to while another room heats. The card labels it **Heats along only** in the Week view and the schedule editor.

### May take excess heat

For the short cycling of a small room (#344). A room with a little radiator (a bedroom with 1 kW) can ask for heat while the rest of the house is closed. The boiler then fires at its minimum output (say 8 kW), the water gets too hot, the boiler stops on its own limit and starts again six minutes later.

Two settings in the room's **Advanced** section stop that:

- **Radiator output** (kW): what the room's radiators give at your usual flow temperature. Empty: the room is never held back and never counted.
- **May take excess heat**: off by default. On for a room that may heat along, such as a hallway.

When the room that drives the boiler has less output than the learned [Boiler minimum power](learning.md#boiler-minimum-power) (together with the other rooms that ask for heat), the integration opens the valves of rooms with **May take excess heat** that are below their warm temperature, the coldest first, until their output reaches the minimum. When the small room is warm, they go back to their own target. When no such room can help, the small room waits instead of starting the boiler: at most 30 minutes, and never when it is a degree or more below its target. Nothing changes until the boiler minimum power is known and every room that asks for heat has a radiator output.

The room's `decision` shows `takes_excess_heat` or `waits_for_excess_heat`.

### What a room sensor and a TRV need

No brand is required. The integration only talks to Home Assistant; the hardware named in these pages is what it was tested with.

**Room sensor:** a `sensor` entity with the device class temperature, in °C. Home Assistant itself must be set to Celsius: on Fahrenheit the integration can't be added, and an existing system doesn't start. For the learning features, finer steps are better: see [sensor resolution](learning.md#heat-up-model-per-room).

**TRV:** a `climate` entity with one target temperature that Home Assistant can set, in °C. Switch off the TRV's own schedule, or it changes the target behind the integration's back.

Everything else is extra. A TRV without it still works:

| If the TRV also has | You get |
|---|---|
| An external temperature input (a number entity) | It regulates on the room's temperature instead of its own sensor on the radiator. Without one it may close before the room is warm, or stay open too long |
| A select or switch to choose that input | The integration keeps it on the external temperature |
| `hvac_action` or a valve position | [Closed valves](how-it-works.md#closed-valves) can stop the boiler firing into a closed circuit. Without either, the TRV counts as open |
| Valve opening and closing degree numbers (Sonoff TRVZB) | [Always open (bypass)](#always-open-bypass) also fixes the valve open. Without them it only sets the TRV's highest target |

### TRV external temperature inputs

A TRV's own sensor sits on the radiator and reads warm. The integration sends the room sensor's reading to the TRVs' external temperature inputs, so the room, the winner choice and the TRV all work from the same number. A changed temperature is sent to each input at most once every 5 minutes, and never while the previous write is still under way, so that slow TRVs (such as a Shelly BLU TRV behind its gateway) can keep up. It resends the value every heartbeat (heating system settings, 60 minutes by default), because some TRVs, like the Sonoff TRVZB, fall back to their own sensor after 2 hours without an update.

### TRV external sensor selects and switches

Sending the room temperature only helps when the TRV is set to use it. Some TRVs have a separate setting for that: on the Sonoff TRVZB in Zigbee2MQTT it is the temperature sensor select, with `local_temperature`, `remote_temperature` and `remote_source_offline`. On `local_temperature` the TRV silently ignores every value it gets. A factory reset, re-pairing or a press on the valve can put it there. In ZHA the same TRV has a switch instead, **External temperature sensor**: off means it uses its own sensor.

Add these selects or switches to the room (the field **TRV external sensor selects or switches**) and the integration keeps them on the remote option: at startup, whenever a select changes and every heartbeat. It picks the one option that says `remote` or `external` (an option with `offline` in it is a fallback state, not a choice); a select where that isn't clear is left alone, with a warning in the log. A switch is kept on. It only does this while the room sensor works. Without it there is nothing to send, and the TRVZB falls back to its own sensor by itself.

The room's `external_sensor_ignored` attribute is `true` while one of its selects is not on the remote option (or a switch is off) and the room sensor works, so a dashboard or an automation can flag it. Shelly BLU TRVs only have the number and need neither.

### Always open (bypass)

When every radiator has a TRV, nothing guarantees water a way through while the boiler heats: if all TRVs close, it fires into a closed circuit. A bypass valve or a radiator without a TRV solves that in the pipes. **Always open (bypass)** solves it in the integration, so the room keeps its TRV:

- its TRVs get their highest target at all times, whatever the room does: off, away, a window, a pause, its schedule; turning the knob doesn't change that;
- on a Sonoff TRVZB the valve is also fixed open: the integration finds the TRV's **valve opening degree** and **valve closing degree** numbers on its device and holds them at 100 and 0 (ZHA ships these two numbers disabled: enable them on the TRV's device page first), so it stays open even when its own sensor reads warm (#209). Turning the option off (or taking the TRV out of the room) puts back what they were before. A sleeping TRV gets it when it wakes up, and a value you changed yourself in the meantime is left alone. Removing the whole heating system doesn't put them back: then set the closing degree to 100 yourself;
- the room never drives the heat source. It heats along whenever another room does;
- it counts as an open path for [closed valves](how-it-works.md#closed-valves);
- its **Why this target** says `bypass`, and the card shows *Bypass · always open*.

A good candidate is a hallway or a bathroom: a room that may always be warm. Other TRVs at their highest target can still close when their own sensor reads above it; in practice that doesn't happen at 30 °C.

### Floor heating pump

A floor heating group often has its own pump. Give the room a **Pump (floor heating)** switch (a `switch` or `input_boolean`) and the integration runs it with the room:

- on while the room asks for heat: it starts when the room is 0.3 °C below its target (with an on/off switch heat source: its **Hysteresis**), and stops at the target. The same rule as an on/off heat source, for this room alone;
- also when the room only heats along (**Drives the heat source** off);
- rooms can share one pump (one floor heating group over several rooms): give each of them the same switch. The pump runs while any of them needs it, and stops when none does;
- off when the room is off, paused, off because nobody is home, has an open window, has no temperature, or when [every valve is closed](how-it-works.md#closed-valves);
- turned off when you take the pump out of every room that uses it, disable or remove the system, or set it to shadow mode.

**After the heat stops:** with a pump, fill in one of these two, not both:

- **Pump overrun** (minutes): the pump keeps circulating this long after the room stops asking for heat, so the warm water left in a floor spreads evenly instead of standing still. **0** means no overrun.
- **Pump return temperature** (the floor loop's return, for example a DS18B20 on the return pipe): the pump keeps circulating until the return is within 2 °C of the room temperature, as the heat has then been given off, like a DBE fan stopping when its radiator has cooled. At most an hour, also while the sensor or the room temperature can't be read, so a sensor stuck warm can't keep the pump running.

A new heat demand during the overrun carries on as normal. There is no overrun after a weekly run (below). This is the room's pump, not the boiler's: the boiler's own pump overrun only runs the boiler pump.

Have floor heating, alone or with radiators? Tell us how it does in [#540](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/540).

The pump only follows the room: whether the boiler runs is still decided by the rooms that drive it. Set the switch itself to come up **off** after a power cut or restart (on a Shelly: *Default state: off*; in ESPHome: `restore_mode: ALWAYS_OFF`), so the pump is off when Home Assistant isn't running.

**Weekly pump run** (off by default, needs a pump): a pump that hasn't run for a week runs a few minutes so it doesn't seize. It uses the [valve exercise](how-it-works.md#exercising-the-valves) slot, with or without **Exercise the TRV valves** on: daytime, no heat asked, no schedule change soon, one room at a time, the boiler never fires, and any heat demand stops it. The room's TRVs open along, so the water has a way through. A week in which the pump ran for heat counts. Many modern pumps (Grundfos Alpha, Wilo Yonos) do this themselves; then leave it off.

### What the integration sends to a TRV, and what it hears back

The integration remembers what it sent to each TRV and sorts what the TRV reports:

- **The value it sent:** done.
- **The old value, a little later:** a sleepy Zigbee TRV can take minutes to report, and some Tuya TRVs report the new value and then the old one once more. That is not a change; nothing is resent.
- **Something else, right after a send:** the TRV's own minimum or maximum limited it. Accepted, with a warning in the log, and not resent while the room wants the same value.
- **Nothing within 10 minutes:** sent once more. Still nothing: a repair, *TRVs don't confirm their target*, names them. It goes once they report it. It is tried again (sent, and once more after 10 minutes) as soon as the TRV reports anything, and at the hourly heartbeat.
- **A new value while nothing was sent:** someone turned the knob or used the TRV's own app. With **Changes on the TRV count as by hand** on, that becomes a change by hand on the room, as if it came from the card: on a room with a schedule until the next switch point, with scheduling off for the room's **Change by hand lasts**. On the winner, or the room that sets the flow, the overshoot buffer is taken off first. Every TRV in the room follows. Off, or on a room whose target can't be changed (no schedule yet), the TRV gets the room's target back.

## When the room sensor fails

A room sensor that is unavailable or gives no number for 5 minutes counts as failed.

- **The radiator valve still measures:** the room goes into survival mode. It holds its **Eco** temperature, measured by the valve (the lowest of them with more than one), instead of following the schedule. A valve sits on the radiator and reads warm, so the room may end up cooler than that.
- **No temperature at all:** the room is shut down. Its valves are switched off (a valve without an off mode gets the off temperature), its floor pump stops and it asks for no heat. **It then has no frost protection.**

A room that is switched off or paused (window, away) stays off. A room set to Always open (bypass) stays open. The [overview card](overview-card.md) shows a warning and the room blinks (it stays still with "reduce motion"). Everything goes back to normal as soon as the sensor reads again. Learning ignores the room meanwhile.

A valve that was fed the room temperature is put back on its own sensor through its [sensor select or switch](#trv-external-sensor-selects-and-switches). A valve with an external temperature input but neither may keep reporting the last value it was sent.

A sensor that stops updating but keeps its last value is not seen as failed; the **Room temperature sensors quiet** repair reports that after 6 hours.

## What you see on the card

Each room shows its temperature, target, Heat/Off and its **role**:

| Role | Meaning |
|---|---|
| `winner` | This room drives the heat source |
| `passenger` | Below target and heating along while another room drives the heat source |
| `calls_for_heat` | Below target, but the heat source isn't running yet (with an on/off switch: less than the hysteresis below target) |
| `waiting` | Below target, but it doesn't drive the heat source and nothing else needs heat |
| `reached` | At or above its target |
| `paused` | Set to heat but held off by a window, a manual pause or away |
| `off` | Set to Off |

The same role is the `role` attribute of the room's climate entity. [Reference](reference.md#per-room) lists all attributes.

## Common questions

**Why does my hallway keep winning?** It cools faster than the rest of the house, so its gap is often the biggest. Turn off **Drives the heat source** for it.

**Can a room have no TRVs?** Yes. It then only adds heat demand: it can win and make the boiler run, and its radiators heat as far as their own valves allow.

**How do I hold a room off without changing its target?** The `pause_room` service holds it off until `resume_room`, keeping its mode and target. See [Reference](reference.md#services).

**Does renaming a room lose anything?** No. Rooms are matched by an internal id, also in the learning features.

**How do I schedule a room?** The integration runs a week schedule per room: make it in the card's **Week** view or with `set_schedule`. See [Schedules](schedules.md).
