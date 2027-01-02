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

**A room reaches its target, but the TRV keeps the radiator cold or hot.** The TRV regulates on its own sensor on the radiator. Add its **TRV external temperature input** to the room, so it gets the room temperature: [Rooms](rooms.md#trv-external-temperature-inputs). Already added? Check that the TRV is set to use it: on a Sonoff TRVZB its temperature sensor select must be on `remote_temperature`. In ZHA it is the **External temperature sensor** switch, which must be on. Add that select or switch to the room too, and the integration keeps it there: [TRV external sensor selects and switches](rooms.md#trv-external-sensor-selects-and-switches).

**A room sensor, TRV or the heat source went unavailable.** The log says so once, at info level, when it goes (`Living temperature sensor sensor.living_temp is unavailable`) and once when it is back (`... is available again`). Meanwhile the room climate stays available: you can still change its target and preset, and nothing is sent to an unavailable TRV or heat source. A room sensor gone for more than 5 minutes puts the room in [survival mode](rooms.md#when-the-room-sensor-fails).

**A TRV was switched off.** On the device or by another automation: a TRV that is off ignores every setpoint. The integration puts it back to heat by itself. If something keeps switching it off, find that automation.

**The winner's TRV shows a target 1 °C higher than the room.** That is the overshoot buffer, on purpose: [The overshoot buffer](how-it-works.md#the-overshoot-buffer).

## The boiler

**The boiler keeps heating while every room is warm, or stops while a room is cold.** The heat source regulates on its own sensor instead of the **Winning room temperature**. With `thermostat.yaml`, check that the PID's sensor points at the integration's Winning room temperature sensor: [Hardware](hardware.md#esphome-opentherm-thermostat-thermostatyaml).

**The boiler stops with a fault and comes back when the thermostat is disconnected.** Something the thermostat sends upsets the boiler. See [Boiler notes](boiler-notes.md).

## The thermostat is off

With the thermostat off, the rooms ask for heat and the boiler gets none. A repair says so ([#559](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/559)):

- **Thermostat is off** (a thermostat as heat source, without Flow from the integration): it is not switched on for you, because off may be on purpose, for example in summer. Set it to heat.
- **Thermostat is not in flow setpoint mode** (`thermostat.yaml` with Flow from the integration): somebody switched **Flow setpoint mode** off, so the flow temperature sent is ignored. Turn it on. After the thermostat was away (restart, power cut, not reachable at start) the integration turns it on again itself.

Neither shows in shadow mode. Each goes away once the thermostat or switch is on.

## What's missing

Instead of asking for every optional sensor up front, the integration raises a repair (**Settings > System > Repairs**) once something it would use is missing or has gone quiet, and says what that costs ([#311](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/311)). Nothing is changed by itself.

| Repair | When | What it costs | Fix |
|---|---|---|---|
| No outdoor temperature | Learning features on, no **Outdoor temperature** set | Gas per degree-day and the night model don't run; warm-ups aren't sorted by weather; comfort times and the heating curve can't follow the weather | Pick the sensor in the repair. It is stored in the learning settings |
| No burner flame sensor | Learning features on, no **Burner flame** set (and no DIYLess telemetry giving one) | Short cycling can't be seen in the warm-ups; the day's gas can't be split into hot water and heating | Pick the sensor in the repair |
| Entities not found | Something the heating uses was renamed or removed | The same as for an unavailable device (next row) | Pick the new entity in the settings or **Edit room** |
| Devices unavailable | Unavailable for 30 minutes (a room temperature sensor also when `unknown`): the heat source, its switches and flow setpoint, room sensors, TRVs and their inputs, window sensors, floor heating pumps and their return sensors, presence | The boiler or a pump can't be switched, a room heats on an old temperature, a TRV may miss its target, or a window or presence change goes unnoticed | Check power, battery and connection. Goes away once it works |
| Room temperature sensors quiet | No report for 6 hours | The room heats on an old temperature | The same |
| TRVs quiet | No report for 24 hours | The TRV may not get its target | The same |

Each cause has its own repair. It is an error when something needed to heat is in it (the heat source, its switches and flow setpoint, a room temperature sensor), else a warning. Unavailable counts after 30 minutes, so a restart or a short drop raises nothing. Quiet only counts for room temperature sensors and TRVs; other entities only report on a change. TRVs get 24 hours because Home Assistant may only notice a report when a value changes (as with Zigbee2MQTT), and a TRV in a steady room can stay the same for hours. The checks run every 15 minutes and at start.

## Learning features

**A feature shows nothing.** Each feature starts once the entities it needs are set: [Which fields each feature needs](learning.md#which-fields-each-feature-needs). Gas per degree-day also needs long-term statistics on the gas meter and the outdoor temperature.

**No night prediction, and the log says "No hourly forecast from …".** The weather entity has no hourly forecast. Pick one that has: [Weather forecast](learning.md#weather-forecast).

## Download diagnostics

**Settings → Devices & services → Cloudless Multiroom Thermostat → ⋮ → Download diagnostics** saves one file with the heating system's settings, every room's state (target, role, pause, schedule state, change by hand), the winner, the schedule file and the size of each learning file. Attach it to an [issue](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues): it answers most questions at once. It holds no passwords, but it does hold entity ids, room names, temperatures and your week schedules, so look through it before you attach it to a public issue. The names of your presence and people-at-home entities and whether someone is home are hidden (`**REDACTED**`). Room targets, the week schedules and guest mode are in it, and those can still suggest when you are usually home or away. The learning records themselves are not in it.

## Finding the cause

1. **Look at the attributes.** The room climate's `role`, `paused_reason` and `effective_target`, and the Winning room sensor's attributes, show what the integration decided and why. [Reference](reference.md) lists them all.
2. **Turn on debug logging.** On the integration page, **⋮ > Enable debug logging**, reproduce the problem, then **Disable debug logging** to download the log. Or in `configuration.yaml`:

   ```yaml
   logger:
     logs:
       custom_components.cloudless_multiroom_thermostat: debug
   ```

3. **Try it in the simulated house.** [`dev/`](test-setup.md) runs the integration against a simulated house, without touching your heating.

When you open an issue, add the version, the heat source type, what you expected, what happened, and the debug log.
