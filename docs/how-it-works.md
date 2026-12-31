# How it works

The ideas behind the integration. You don't need them to set it up, but they explain what you see on the card.

## A virtual thermostat in every room

A traditional setup has one physical thermostat in one room. Its built-in sensor decides when the boiler runs, so the whole house heats to what that one spot measures.

This integration turns that around. Every room gets its own **virtual thermostat** (a climate entity with its own sensor and target), and the boiler is driven by a controller that has **no room sensor of its own**: it heats for whichever room needs it most, using that room's temperature. There is no physical room thermostat in charge anymore.

That is the way forward, and it decides which heat source gives you real multi-room control.

## Which heat source gives full multi-room control

| Heat source | Who decides when the boiler runs | Multi-room |
|---|---|---|
| **On/off switch** (relay) | The integration, from the room temperatures | Full |
| **Climate entity** with an ESPHome or DIYLess PID fed the [Winning room temperature](reference.md#system-entities) (like [`thermostat.yaml`](hardware.md#esphome-opentherm-thermostat-thermostatyaml)) | The controller, on the winning room's temperature | Full |
| **Climate entity** with a **Room temperature input** that takes the Winning room temperature (EMS-ESP `remotetemp`, [beta](thermostat.md#ems-esp-nefit-bosch-buderus-junkers)) | The thermostat, on the winning room's temperature | Full (beta) |
| **Climate entity** of a thermostat with its own built-in sensor | That thermostat, on the temperature where it hangs | Target only |
| **OpenTherm Gateway** with a room thermostat connected | That room thermostat, on its own sensor | Target only |

With *target only*, the integration still runs every room's TRVs, but boiler demand follows the room where the physical thermostat hangs. If you have an OTGW or a smart room thermostat now, the recommended path is to replace the room thermostat with an OpenTherm controller (such as a DIYLess board running [`thermostat.yaml`](hardware.md#esphome-opentherm-thermostat-thermostatyaml)) and let the virtual thermostats take over.

## Two tiers

A boiler has only **one** flow temperature, while every room wants its own. Two tiers solve that without any room coordination:

**Tier 1, the heat source:** of all rooms set to heat, the one with the biggest gap between target and temperature is the **winner**. It keeps that place until another room's gap is at least 0.2 °C bigger, so two equally cold rooms don't swap back and forth. Its target goes to the heat source; with an ESPHome PID thermostat the boiler then modulates its flow temperature to bring exactly that room to its target. When no room has a real gap, the heat source gets the off temperature.

**Tier 2, the valves:** every room's TRVs get the room's target and regulate their own valve. Home Assistant never commands valve positions: as long as the water arriving is warm enough for a room's own target, its TRVs stay open and the room heats along (a **passenger**). When a room reaches its target, its TRVs close by themselves. Rooms are held off with the off temperature, never with the TRV's own off mode: a TRV that is switched off (on the device or by another automation) ignores every setpoint, so it is put back to heat. Only a room that wants more than the current winner waits, until it becomes the winner itself, which happens once its gap is the largest by at least 0.2 °C.

## The overshoot buffer

The winning room's TRVs get their target plus the buffer (default 1 °C); passengers get their exact target. Two controllers watch the winning room at once: the boiler's PID, which eases off its modulation gradually, and that room's TRV. Without headroom the TRV starts closing while the boiler is still pushing hot water, a fight that wastes heat and can trip a low-flow fault. A passenger's TRV can't get into that fight, because the boiler isn't modulating for it. The buffer moves with the winner.

With [Flow from the integration](thermostat.md), the room that sets the flow gets the buffer too, also once it is at its target. Its PID keeps asking for warm water to hold it there, so its valves must stay open to take that water.

## Rooms that only heat along

Turn off **Drives the heat source** for a room that may be heated but must never make the heat source run, such as a hallway that cools much faster than the rest of the house and would otherwise keep winning. Such a room never becomes the winner, never starts an on/off heat source and doesn't turn on the central heating enable switch. Its TRVs still get its target, so it heats along as a passenger whenever another room drives the heat source. While nothing else needs heat, its role is `waiting`. Set it on the room: [Rooms](rooms.md#drives-the-heat-source).

## One temperature per room

The room sensor's reading is also pushed to the TRVs' external temperature inputs, with a heartbeat (some TRVs, like the Sonoff TRVZB, fall back to their own sensor after 2 hours without an update). A TRV's own sensor sits on the radiator and reads warm; this way the room climate, the winner choice and the TRV all work from the same number. TRV writes are skipped when nothing changed, to save batteries, and a changed room temperature reaches each TRV at most once every 5 minutes.

## Closed valves

The heat request comes from the room temperatures, not from the valves. If every TRV is closed while a room asks for heat, the boiler fires into a closed circuit: it short cycles, the return comes back too hot, some boilers report a fault. That happens when a TRV falls back to its own sensor (a Sonoff TRVZB does after 2 hours without an external temperature) and thinks the room is warm, when a valve sticks, or in a house where every radiator has a TRV and there is no bypass.

So while heat is asked (with Flow from the integration, also by a room that is at its target and still asks for a flow), the integration watches the TRVs. A TRV counts as closed when it says it isn't heating (`hvac_action` idle or off) or reports a valve opening of 10 % or less. When every TRV has been closed for the **Closed valves delay** (5 minutes by default), the heat request stops: the heat source gets the off temperature, the central heating switch goes off. The TRVs keep their targets, and as soon as one opens the heat request is back. It also comes back once no room asks any more; with Flow from the integration a room asks until it has reached its target, so the stop holds while a room stays just below it. A repair names the TRVs meanwhile, the winning room sensor's `valves_closed` attribute is `true`, and the rooms' **Why this target** shows `valves_closed`.

It never stops on an unknown: a room without TRVs (its radiator is always open) or a TRV that doesn't report whether it heats counts as open. Turn it off in the system settings with **Stop heating into closed valves**. A house where every radiator has a TRV is better off with a bypass, or one room set to [Always open (bypass)](rooms.md#always-open-bypass), which counts as an open path.

## Exercising the valves

A radiator valve that doesn't move for a long time (all summer, or in a room that is rarely heated) can stick with limescale. With **Exercise the TRV valves** on (system settings, off by default), the integration opens each TRV fully for a few minutes about once a week, then puts its normal target back:

- one room at a time, at a moment it picks itself: between 10:00 and 17:00, no room asking for heat, and no schedule change in the next hour;
- the boiler never fires for it: the room's own target doesn't change, only what its TRVs get, so it never becomes the winner;
- as soon as any room asks for heat, the exercise stops and every TRV gets its normal target at once; that room is tried again later;
- skipped: bypass rooms (open anyway), rooms without TRVs, and TRVs that reported a valve opening of 90 % or more in the last week;
- away and open windows don't stop it: nothing heats, so nothing is lost.

A room with a [floor heating pump](rooms.md#floor-heating-pump) and **Weekly pump run** on has its pump run in the same slot, even with this option off.

The last exercise per TRV and pump survives a restart and is in **Download diagnostics**. While a room's valves are open, its **Why this target** shows `valve_exercise`, and during the weekly floor heating run `pump_run`. The card shows it on the room, so valves that open or a floor that runs in summer have a reason on screen.

Many TRVs can do this themselves, and then this can stay off: the Sonoff TRVZB exercises its valve every Monday at midnight; the Shelly BLU TRV has clog prevention; the Hive UK7004240 has a `day_of_week` and `trigger_time` for it in Zigbee2MQTT (its valve may not move while `heat_available` is false).

## Windows and presence

An open window (after its open delay) holds its room off and sets its TRVs to the off temperature; when it closes, the room returns to its own mode and target. When everybody is away, rooms go off or to eco; they return when someone is home. Window has priority over a manual pause, which has priority over away. Details: [Windows](windows.md) and [Away](away.md).
