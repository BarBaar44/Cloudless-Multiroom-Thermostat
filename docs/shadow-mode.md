# Shadow mode

**In one sentence:** run the integration next to your current heating for a few weeks, without it controlling anything, and see what it would have done and where your current heating heats when it doesn't need to or leaves a room cold.

## When you want it

Before you hand your heating to an integration you don't know yet. Shadow mode is the step without risk: no writes to the boiler, the thermostat, the TRVs or a floor heating pump, and a report that compares your current heating with what the integration would have done.

## How to turn it on

**Settings > Devices & services > Cloudless Multiroom Thermostat > Configure > Control or shadow**: choose **Shadow (observe only)**. **Control** is the default.

You can also choose it when you set up a new system: the last question is **Control or shadow**. A system started in shadow mode never asks for PID gains: the settings and room forms leave them out, and they start from the defaults and, later, the PID advice.

It is one choice for the whole heating system. There is no mix where the integration controls some rooms and your current thermostat the rest.

## What it does

The integration runs exactly as in Control: schedules, presets, comfort times, the winner, every TRV target, the heat request. Only the last step is different. Every write it would make is recorded instead of sent:

- no TRV targets, and a TRV that is off stays off;
- nothing to the heat source, the central heating switch, the flow setpoint or a room temperature input;
- no floor heating pump switched;
- PID advice is not applied, the heating curve doesn't change the flow limit, and the valve exercise doesn't run.

When you switch a running system to shadow mode, the relay, central heating switch and room pumps it had turned on are turned off once.

What your current heating does to the TRVs is not a change by hand: in shadow mode the room's target is only changed by its schedule, the card or the room's climate.

The learning features keep observing as usual. Gas per degree-day and the night model watch the house, not the integration, so they work the same in shadow mode.

**Warm-ups are learned from your current heating.** A warm-up starts when your current heating starts (CH active, else the thermostat's `hvac_action`, else the flame) while a room is below the integration's target, and ends when it stops. They teach the heat-up model how fast each room warms up, so comfort times work from the first day in Control. They are marked as shadow warm-ups and never count for the PID advice: they ran on your thermostat's own control, not on a PID the advice can judge.

## What you see

**On the card:** a banner *Shadow mode, day 9 of your trial: nothing is controlled*, and a **Shadow** view with the report. The rooms show the target the integration would set; their action is never *heating*, because the integration heats nothing.

**The report** sums the last 7 days. Everything in it is measured, from your room sensors and from whatever says when your heating is on (see below):

| What | Meaning |
|---|---|
| Heating on, would have asked for | Minutes your heating was on, and minutes the integration would have asked for heat |
| Burner starts | Starts of your heating, and per hour of heating |
| Into closed valves | Minutes your heating was on while every TRV said it was closed |
| With nobody home | Minutes your heating was on while everybody was away (only with Presence and away on) |
| On average it would start, stop | How much earlier or later the integration would have started and stopped heating each day, against your heating |
| Below target | Per room: minutes the room was more than the hysteresis (0.3 °C) below the integration's target |
| Over target | Per room: minutes more than 0.5 °C above the target, and the most it got above |
| Heated while off | Per room: minutes your heating was on with the room's TRV open while the room is off |
| TRV target different | Per room: minutes a TRV had another target than the integration would have set |
| Flags | Each time your heating ran 5 minutes or more into closed valves or with nobody home, with the times |
| What it would have sent | The last writes it would have made, each once |

The comparison uses your schedules as you entered them in the integration. If they differ from the schedule in your current thermostat, the start and stop times say more about the two schedules than about the heating: check in the first days that they match.

**Today** shows each room and the house per quarter of an hour: on top when the integration would heat (a room below its target), below when your heating heated it (heating on and the room's TRV open).

**Estimate** (always called one): about how much more or less gas the integration's heat request would have used, from your own m³ per hour of heating (the gas meter in the minutes your heating was on, without hot water) times the difference in hours. Rough on purpose: the minutes it would ask for heat are not the minutes a burner burns. Shown only once **Gas per degree-day** is proven on the learning features; before that, none. There is no figure in euros.

## What says your heating is on

The first of these that has a value:

1. the burner flame sensor on the learning page (or from the DIYLess telemetry);
2. the CH active sensor on the learning page;
3. the heat source: a switch that is on, or a thermostat whose `hvac_action` is *heating*.

With none of them, the report compares room temperatures only and says so.

## When it is ready for Control

While in shadow mode, Home Assistant shows a repair that says what is still missing before the integration can take over:

- Nothing says when your current heating is on (a CH active or burner flame sensor on the learning page; see below).
- The learning features are off, so no warm-ups are learned.
- A room that drives the heat source has fewer than 5 fitted warm-ups in every outdoor band, shown as "Office: 3 of 5 warm-ups learned".

The card's Shadow view lists the same under **Before Control**. Once all of it is there, the repair turns into **{system} is ready to take over**: open it, confirm, and the system switches to Control. Nothing is switched without that confirm. Read the list below first.

## Switching to Control

The same page: choose **Control**. The integration then starts writing to the TRVs and the heat source. Before you do:

- **The thermostat or OpenTherm controller the integration sends its target to:** switch off its own week program, or it sets its own target back.
- **A relay (on/off switch) next to your wall thermostat:** set the wall thermostat to its lowest temperature or remove it, so it doesn't call for heat on its own.
- **TRVs:** switch off their own schedules, and any automation that sets them.

Going back to Shadow is the same choice, and writes nothing on the way.

## Common questions

**Does shadow mode use the room climates?** Yes: they show and keep the integration's targets, and you can change them. That only changes what it would do.

**Is anything shared?** No. The report stays in Home Assistant, in `config/.storage/cloudless_multiroom_thermostat.<entry id>.shadow`, and goes when you remove the heating system.

## Technical detail

The report is the **Shadow report** sensor, `sensor.<system>_shadow_report`: its state is the day of the trial, its attributes hold the report (see [Reference](reference.md#system-entities)). It is only there in shadow mode. One sample a minute; 35 days are kept.
