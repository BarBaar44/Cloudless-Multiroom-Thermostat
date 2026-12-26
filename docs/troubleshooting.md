# Troubleshooting

Common problems, roughly in the order people run into them. Not listed? See [Finding the cause](#finding-the-cause) and [open an issue](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues).

## The card

**"Custom element doesn't exist: heating-control-card".** Reload the browser once after installing or updating. On a dashboard in YAML mode, add the resource yourself: [Cloudless Thermostat Card](card.md#how-it-gets-on-your-dashboard).

**The log warns about two copies of the card.** The separately installed Cloudless Thermostat Card is still there. Remove it in the Marketplace and its entry under **Settings > Dashboards > ⋮ > Resources**.

**"Thermostat offline" in the header.** The boiler or flame entity of the card is unavailable. Check the thermostat in ESPHome, or point the card's boiler options at your own entities: [card settings](card.md#settings).

## Rooms

**Why is a room at this temperature?** Its **Why this target** sensor (`sensor.<room>_why_this_target`, under the room's device, Diagnostic) names the rule that set it: the schedule, a change by hand, away, a window, sun assist, frost guard and so on. Its attributes have the details. See [Reference](reference.md#per-room).

**A room is below target but the boiler doesn't run.** Look at the room's `role` on the card or in its attributes:

- `paused`: a window, a manual pause or away holds it off. `paused_reason` says which.
- `waiting`: **Drives the heat source** is off for this room. It only heats along when another room drives the heat source. See [Rooms](rooms.md#drives-the-heat-source).
- `calls_for_heat` with an on/off switch: the room is less than the hysteresis (0.3 °C by default) below its target.
- `winner`, but the boiler still doesn't heat: the heat source gets the target but decides itself. With a thermostat that regulates on its own sensor or an OpenTherm Gateway, the spot where that thermostat hangs is warm enough. See [How it works](how-it-works.md#which-heat-source-gives-full-multi-room-control).

**Rooms stay paused for away while someone is home.** Check the presence entity: `home`, `on` or a `zone.home` count above 0 means home. A person in another zone counts as away. See [Away](away.md).

**A room reaches its target, but the TRV keeps the radiator cold or hot.** The TRV regulates on its own sensor on the radiator. Add its **TRV external temperature input** to the room, so it gets the room temperature: [Rooms](rooms.md#trv-external-temperature-inputs). Already added? Check that the TRV is set to use it: on a Sonoff TRVZB its temperature sensor select must be on `remote_temperature`. Add that select to the room too, and the integration keeps it there: [TRV external sensor selects](rooms.md#trv-external-sensor-selects).

**A room sensor, TRV or the heat source went unavailable.** The log says so once, at info level, when it goes (`Living temperature sensor sensor.living_temp is unavailable`) and once when it is back (`... is available again`). Meanwhile the room climate stays available: you can still change its target and preset, its current temperature shows as unknown (**No reading** on the cards), and nothing is sent to an unavailable TRV or heat source.

**A TRV was switched off.** On the device or by another automation: a TRV that is off ignores every setpoint. The integration puts it back to heat by itself. If something keeps switching it off, find that automation.

**The winner's TRV shows a target 1 °C higher than the room.** That is the overshoot buffer, on purpose: [The overshoot buffer](how-it-works.md#the-overshoot-buffer).

## The boiler

**The boiler keeps heating while every room is warm, or stops while a room is cold.** The heat source regulates on its own sensor instead of the **Winning room temperature**. With `thermostat.yaml`, check that the PID's sensor points at the integration's Winning room temperature sensor: [Hardware](hardware.md#esphome-opentherm-thermostat-thermostatyaml).

**The boiler stops with a fault and comes back when the thermostat is disconnected.** Something the thermostat sends upsets the boiler. See [Boiler notes](boiler-notes.md).

## What's missing

Instead of asking for every optional sensor up front, the integration raises a repair (**Settings > System > Repairs**) once something it would use is missing or has gone quiet, and says what that costs ([#311](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/311)). Nothing is changed by itself.

| Repair | When | What it costs | Fix |
|---|---|---|---|
| No outdoor temperature | Learning features on, no **Outdoor temperature** set | Gas per degree-day and the night model don't run; warm-ups aren't sorted by weather; comfort times and the heating curve can't follow the weather | Pick the sensor in the repair. It is stored in the learning settings |
| No burner flame sensor | Learning features on, no **Burner flame** set (and no DIYLess telemetry giving one) | Short cycling can't be seen in the warm-ups; the day's gas can't be split into hot water and heating | Pick the sensor in the repair |
| Heating can't work right (error) | Something needed to heat is gone, unavailable for 30 minutes, or quiet: the heat source, the central heating switch, with Flow from the integration the flow setpoint and its mode switch, and each room temperature sensor (also when `unknown`) | The boiler can't be started or stopped as the rooms ask; a room heats on an old temperature | Check the device's power, battery and connection, or pick another entity in the settings or **Edit room**. Goes away once it works |
| Sensors or TRVs not working (warning) | The same for the rest: TRVs, their external temperature inputs and sensor selects, window sensors (Windows feature on), floor heating pumps and their return sensors, presence (Presence feature on), and the heat source's room temperature input and mode | A TRV may not get its target or stay on the room temperature; a window can't pause its room; a floor heating pump can't run; presence can't switch to away | The same |
| Boiler keeps switching on and off | Learning features on, and three times within 24 hours the boiler stopped within 10 minutes while no other room could take its extra heat | Some gas and boiler wear; the rooms still get warm | Let more rooms take part, or let small rooms warm up together with a bigger one: see [Excess heat](rooms.md#may-take-excess-heat). It goes away after a day without it |

Unavailable counts after 30 minutes, so a restart or a short drop raises nothing. Room temperature sensors and TRVs report on their own all the time, so they also count when they haven't reported for 6 hours; other entities only report on a change, so for them only gone or unavailable counts. The checks run every 15 minutes and at start.

## Learning features

**A feature shows nothing.** Each feature starts once the entities it needs are set: [Which fields each feature needs](learning.md#which-fields-each-feature-needs). Gas per degree-day also needs long-term statistics on the gas meter and the outdoor temperature.

**No night prediction, and the log says "No hourly forecast from …".** The weather entity has no hourly forecast. Pick one that has: [Weather forecast](learning.md#weather-forecast).

## Download diagnostics

**Settings → Devices & services → Cloudless Multiroom Thermostat → ⋮ → Download diagnostics** saves one file with the heating system's settings, every room's state (target, role, pause, schedule state, change by hand), the winner, the schedule file and the size of each learning file. Attach it to an [issue](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues): it answers most questions at once. It holds entity ids, room names and temperatures, nothing secret; the learning records themselves are not in it.

## Finding the cause

1. **Look at the attributes.** The room climate's `role`, `paused_reason` and `effective_target`, and the Winning room sensor's attributes, show what the integration decided and why. [Reference](reference.md) lists them all.
2. **Turn on debug logging.** On the integration page, **⋮ > Enable debug logging**, reproduce the problem, then **Disable debug logging** to download the log. Or in `configuration.yaml`:

   ```yaml
   logger:
     logs:
       custom_components.cloudless_multiroom_thermostat: debug
   ```

3. **Try it in the simulated house.** [`dev/`](../dev/README.md) runs the integration against a simulated house, without touching your heating.

When you open an issue, add the version, the heat source type, what you expected, what happened, and the debug log.
