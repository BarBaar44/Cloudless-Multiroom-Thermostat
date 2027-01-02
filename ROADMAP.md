# Roadmap

Where Cloudless Multiroom Thermostat is going, and in what order. Plans can change: everything beyond the next version is a direction, not a date. The issues linked below hold the details and the discussion.

## The horizon

**An autonomous thermostat in every room that keeps the house comfortable at the lowest cost, local first and under your control.**

You say when a room must be warm and how warm. Each room learns how fast it heats and cools, the integration decides when to start, how hot the water needs to be, which rooms heat together and, later, whether gas or electricity is cheaper right now. It shows what that saved. No cloud, no tuning by hand.

Comfort comes first. Saving money never means a cold room at a time you asked for it to be warm; it means heating less, later, cooler and at the cheaper moment around that.

## Principles

- **Local first.** The integration itself runs in Home Assistant and never needs a vendor account or an internet connection. Local control is the setup it is designed, tested and documented for. Devices that can only be reached through a vendor cloud are supported where Home Assistant can control them, but the integration says plainly what depends on that cloud and what happens when it is gone: heating falls back to a safe state, and features that need fast or frequent control may be limited.
- **Nobody can take it away.** The integration has no account, no subscription and no feature that a company can move behind a paywall, change or switch off from a distance. The code is open, your learning data stays in files in your own Home Assistant, and a release you run keeps working the way it did the day you installed it. A heating system is part of the house; it should outlive any company's business model. That is why local control is recommended for every device it talks to.
- **You own the controller.** The integration is built for a thermostat you run yourself: an OpenTherm controller such as DIYLess or an ESPHome build of [`thermostat.yaml`](thermostat.yaml). The room thermostat on the wall goes; the boiler (and later the heat pump) gets its setpoint from a controller you can read, change and flash. This is what makes per room control, learning and price optimization possible, and it is the setup the docs and the test environment are written for first.
- **For people who like to tinker.** Settings are explained in plain words, but the audience builds its own hardware, reads logs and wants to know why the heating does what it does. Every decision is visible in a sensor or attribute.
- **Easy to start.** A heat source, your rooms and a schedule: that is all you need on day one. Everything else is a switch on one Features page, and a feature that is off really disappears: no settings, no entities, nothing on the card. Every feature has its own docs page in plain words.
- **Measured before trusted.** Features start observe only, prove themselves against exit criteria, and only then act, with guardrails and a way back. See [How a feature gets in](#how-a-feature-gets-in).
- **Safe for the hardware.** Nothing is written to a boiler or heat pump that is known to break it, and a lost connection to Home Assistant always ends in heating off, never in heating on.

## Where the savings come from

In order of how much they are expected to matter, starting with a gas boiler:

1. **Heating fewer hours:** start as late as possible and stop early enough to coast, instead of fixed switch times with margin.
2. **Cooler water:** a lower flow temperature costs less for the same heat. A boiler condenses better (return below about 55 °C), a heat pump gets a much higher COP. This is the lever that grows most when a heat pump arrives.
3. **Fewer starts:** a boiler or heat pump that short-cycles on a small load wastes energy and wears out faster.
4. **The cheaper source and moment:** with a hybrid, choose gas or electricity hour by hour; with any heat pump, heat ahead when electricity is cheap and let the house coast. With gas alone this lever is small (the dynamic gas price changes once a day, at 06:00).

## v1: feature complete

v1.8.0 is the last feature release of v1. The integration does what the v1 scope set out to do: rooms, winner selection, TRV sync, windows, presence, presets, the Heating Control Card inside the integration, and learning features that observe and can apply PID advice.

### v1.8.x: small updates, and the PID advice judged right

Done. Fixes and upkeep, plus one thing that has to be right before v2: how the PID advice is judged ([#132](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/132)). Milestone [v1.8.x](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/1).

- Fixes from daily use and issue reports.
- Keep up with Home Assistant: deprecations, new minimum versions, the pinned test version.
- **A rescale is no PID change** ([#133](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/133)): gains are compared in real units (°C of flow per °C of error), and the report names the change it judges, counts warm-ups and says how many are still needed.
- **Probing** ([#134](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/134)): with Apply PID advice automatically on, values that get no advice are tested one step up and down, so values that are already right can be confirmed instead of waiting for a problem. The only new behaviour in v1.8.x, and only with that option on.
- **Keep the minute samples** ([#136](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/136), step 1 of [#135](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/135)): every episode's time series is kept, the data a model of how each room heats up needs. Started now because Home Assistant keeps raw history for about 10 days.
- **Judge the weather we get** (#132): a feature is confirmed in the outdoor bands that actually occur, instead of waiting for 2 fixed bands. The house adjusts to the situation it is in; it never waits for weather that matches the model.

### v1.9.x: preparing v2

Done. Everything v2 needs to know, measured without changing how the house heats. Each item is observe only unless it says otherwise. Milestones [v1.9.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/2), [v1.9.1](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/4) and [v1.9.2](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/7).

- **Learning per room** ([#101](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/101)): warm-up episodes and PID advice for every room, not only the room to follow. Shows whether rooms really need their own PID values before v2 builds it.
- **A heat-up model per room** ([#152](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/152), step 2 of [#135](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/135)): from the kept samples, fit how each room heats up (delay, speed, and how much a degree of flow does) against outdoor temperature, predict every warm-up and report how far off it was. Observe only: the model has to predict well before any gains are calculated from it. Replaces trial and error with a model; probing becomes the check on it.
- **Cooling per room** ([#102](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/102)): the night model learns each room's cooling rate, not only the followed room's. Needed to know how early each room has to start, and later how long the house can coast on cheap heat.
- **Low-load detection** ([#103](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/103)): burn and off times per warm-up, an estimate of the boiler's minimum output, and `low_load` warm-ups kept out of the `oscillating` advice so automatic PID changes don't act on them.
- **Data for the heating curve** ([#104](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/104)): prove the flow really stays at the flow limit, and collect warm-ups at one fixed limit across cold and mild mornings.
- **Return water and condensing** ([#105](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/105)): record the share of each warm-up with return water below about 55 °C, so a lower flow can be judged on gas, not only on comfort.
- **Long-term statistics everywhere** ([#106](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/106)): the numbers worth following over a season get a sensor of their own with a state class and a unit, so trends are kept from now on (statistics start the day this ships).
- **The night model judged on the weather it gets** ([#139](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/139)): confirmed in the outdoor bands that occur, like the PID advice.
- **Boiler identity** ([#107](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/107)): read the OpenTherm manufacturer code where the firmware exposes it, and check which adapters can (ESPHome, DIYLess, OTGW). Groundwork for the boiler profile.
- **Thermostat requirements** ([#146](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/146)): one page with everything the integration needs from the thermostat, and how to add it to your own ESPHome config.
- **DIYLess on par with `thermostat.yaml`** ([#108](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/108)): check which DIYLess firmware features (flow setpoint, flow limit, room temperature as process value, fail safe) match what the ESPHome config does, document the gaps, and test both in the simulated house.
- **Cost per warm-up** ([#109](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/109)): the gas prices already on the learning features page feed a cost per warm-up and per day in the records, so v2 starts with a cost history.
- **Docs you can read** ([#110](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/110)): the README shrinks to what it is, why, install and running in 10 minutes. Everything else moves to one page per feature in `docs/`, all with the same layout (in one sentence, when you want it, how to turn it on, settings, what you see on the card, common questions), plus getting started, hardware, upgrading, troubleshooting and a reference of every entity and service.
- **Hold profile** ([#163](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/163)): how far a warm room keeps rising after a daytime reheat (the coast), per time of day and outdoor band, predicted and checked. Groundwork for stopping reheats early ([#164](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/164)).
- **Heating curve learned** ([#167](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/167)): from the reheats that keep a warm room on target, the steady flow the house needs per outdoor band, predicted and checked, and a suggested flow limit per band. The values the heating curve in v2.2.0 starts from ([#75](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/75)).
- **Deprecation notices** ([#111](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/111)): the log and README announce what v2 removes (the 21:00 report, the report sensor, the evening notification option, `experimental_report`).

## v2: the house runs itself

A major version: presets become a list, schedules get their own storage, the card writes more than room climates, and (in v2.1) the evening report gives way to live data. Upgrades from v1.9 keep rooms, presets and learning history.

### v2.0: schedules, presets, sun assist

Released 2026-11-27, and in the Marketplace catalog. Milestone [v2.0.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/3).

- **Schedules in the integration** ([#112](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/112), [#114](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/114)): a week schedule per room with switch points at 15 minutes that set a preset; copy days and weeks; schedule off per room, suspend all at once. Replaces schedule automations.
- **Features page** ([#120](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/120)): one options page with a switch per feature (away, windows, sun assist, guest mode, learning features). Off means gone.
- **Every room gets a schedule** ([#115](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/115)): Add room ends with a schedule step (one block for the whole day, or scheduling off), so a new room is ready straight away. As a safety net, a room without one holds 15 °C and the card says so clearly, with two choices: make a schedule (one block is enough) or turn scheduling off and control the room yourself. Upgrading from v1 is a behaviour change, and the release notes say so first.
- **Your own presets** ([#113](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/113)): Eco and Warm plus your own (Sleep, for example), a temperature per room or "not used".
- **Manual changes that expire** ([#116](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/116)): until the next switch point, 1 hour, 3 hours, or until you go back to the schedule. Dropped when everyone leaves, unless you tick "keep when away".
- **Guest mode** ([#117](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/117)): "someone is home" for visitors Home Assistant doesn't track, so the whole house keeps its schedule.
- **Sun assist in the integration** ([#118](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/118)): rooms that get sun hold a lower temperature on a sunny, mild morning (a window you set, 05:00 to 12:00 by default) and warm up only if the room is still cold at the check (or an optional light sensor reads dark).
- **Heating Control Card** ([#121](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/121)): schedule line and today strip per room, a whole house timeline, a week view, and editors for schedules, presets and overrides.

### v2.0.x: a scheduler that is easy to use

Small updates on v2.0 before v2.1, mostly the schedule editor: more drag and drop, fewer taps. v2.0.1 to v2.0.9 are done, milestones [v2.0.3](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/8?closed=1) and [v2.0.4](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/10?closed=1).

- **Easier to start** (v2.0.1, v2.0.2): a new schedule starts with Eco, Warm from 07:00 to 22:00, Eco; switch rooms inside the editor with a room dropdown; tap a room in the Today view to open its schedule; tap a copied day again to undo; rooms that only heat along are labelled so.
- **Drag to edit** (v2.0.3, [#191](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/191), [#192](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/192)): grips on every switch point, drag a whole block, tap twice to split, and paint a preset by dragging, also down over more days.
- **Copy by dragging** (v2.0.3, [#193](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/193)): drag a day's name onto other days.
- **Undo and redo** (v2.0.3, [#194](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/194)) in the editor.
- **A switch point to Off asks for no heat** (v2.0.3, [#196](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/196)): the CH switch goes off and a night can start, without an automation that switches rooms off; below the off temperature a room still heats (frost protection).
- **Drag a preset onto the week** (v2.0.4, [#199](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/199)): from the palette or side panel onto a day; a room without a schedule shows none, with Make schedule or Use its last week.
- **PID advice only where it fits** (v2.0.4, [#201](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/201)): no advice and no automatic writes without a firmware PID on the ESPHome scale.
- **Presets: type or hold** (v2.0.5, [#208](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/208)): type a preset temperature, or hold − or + to keep going.
- **Changes by hand end by themselves** (v2.0.6, [#214](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/214)): with scheduling off a change lasts the room's own time, then the room goes back to how it was; a target above the room temperature turns a room on; type a target or hold − or + on every room.
- **Switching on asks for a little heat** (v2.0.7, [#216](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/pull/216)): with scheduling off a room switched on starts one step above the room temperature; the change by hand line fits on a phone.
- **Maintenance** (v2.0.8): code quality under the hood (complexity limits, typed records, clean comments), the learning features no longer called experimental, and small card fixes.
- **EMS boilers through EMS-ESP, beta** (v2.0.9, [#255](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/255)): the EMS room thermostat regulates on the Winning room temperature; plus diagnostics to download, one heating system per heat source, and Bronze on Home Assistant's quality scale.

### v2.1.0: safer valves, clearer decisions, in Dutch

Released 2026-12-09. Milestone [v2.1.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/5), built in this order: Dutch first so every later change brings its Dutch text, then the decision sensor every later rule reports through, then the TRV work that builds on the command checks.

- **In Dutch** ([#236](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/236)): the integration's setup, options, entities, services and messages in Dutch, with a test that keeps every English text matched.
- **Why this temperature** ([#219](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/219)): a sensor per room that says which rule set its target (schedule, override, away, window, sun assist, frost guard) and what was added on top, shown as one line in the card.
- **TRV commands checked** ([#220](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/220)): late or double reports from sleepy TRVs and values limited by the TRV itself are no longer resent over and over; a failed command is resent once, then reported; turning the knob on a TRV counts as a manual change on the room.
- **No heat request into closed valves** ([#186](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/186)): when every TRV in the rooms that drive the heat source is closed, the heat request stops.
- **Always open bypass room** ([#188](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/188)): an option that keeps one radiator fully open, for houses where every radiator has a TRV and there is no bypass.
- **Exercise the valves** ([#217](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/217)): an option, off by default, that fully opens each TRV for a couple of minutes about once a week, one room at a time, at a moment the integration picks when nothing is heating. Keeps valves from sticking with limescale; the boiler never fires for it. Many TRVs can do this themselves, and the docs explain how.
- **DIYLess telemetry set up automatically** ([#258](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/258)): with a DIYLess on its stock firmware, one switch reads the boiler data over MQTT instead of 80 lines of YAML.

### v2.2.0: warm when you need it, a controller per room

Released 2026-12-11 (planned as v2.1.1, released as a minor for its size). The step from "switch on at" to "be warm at", and from one controller for the house to one per room. Built on the per room cooling, warm-up and heating curve data from v1.9. Built in this order: comfort times, the heating curve, the PID per room, then the rest. Milestone [v2.2.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/11).

- **Comfort times** ([#155](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/155)): a switch point to a warmer preset means "be at this temperature by then". The room starts as late as its learned warm-up time allows, given the outdoor temperature and how far it cooled. Off by default per room until the room has enough warm-ups; the plain switch time stays the fallback.
- **Show it:** the card and the room attributes show the planned start and why ("starts 06:20, needs 40 min at 3 °C outside").
- **Heating curve from Home Assistant** ([#75](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/75)): the flow limit follows the outdoor temperature in fixed steps, starting from the values learned in v1.9 ([#167](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/167)), never changed during a warm-up. With a PID per room it is the upper bound for every room's flow request. Moved from v2.3.
- **PID per room** ([#82](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/82)): each room calculates the flow it needs, the heat source gets the highest request, and each room starts from its own learned PID advice ([#101](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/101)), checked by probing. Calculating the values from the heat-up model follows in v2.3. Works out of the box with ESPHome `thermostat.yaml` (flow setpoint mode), DIYLess with its stock firmware (manual mode) and the OpenTherm Gateway (control setpoint override), ([#202](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/202) to [#204](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/204)). Only `thermostat.yaml` has a fail safe when Home Assistant stops; for the other two that is up to their firmware (a known, documented limit). One PID scale for every thermostat, so the learning works on all three. Existing installs keep the firmware PID until they switch. This is also the base for v3: the integration knows each room's demand, not only who wins. Moved from v2.3.
- **PID advice on the PID per room** ([#297](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/297)): the PID advice, probing and applying it automatically, on each room's own PID values once the integration sets the flow.
- **Live learning data** ([#119](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/119)): sensors per feature that update when their value changes, an `event` entity for automatic changes and other events, and history on request for the card. The 21:00 report goes, and the card gets a learning view. The night model takes its morning from the schedule ([#304](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/304)).
- **Export learning data** ([#238](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/238)): a local file to look at and share yourself; nothing is ever sent anywhere.

### v2.2.1: easier to set up

Released 2026-12-11. Milestone [v2.2.1](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/14). Fewer questions on day one, without taking any away.

- **Fewer fields, more filled in** ([#308](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/308)): expert fields in closed sections, a new room's sensor and TRVs suggested from the area with its name, the learning page filled from the heat source's own device.
- **Home Assistant quality scale Silver** ([#314](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/314)): unavailable devices logged once when they go and when they are back, and every module tested above 95 %.

### v2.2.2: the boiler view and one-click export

Released 2026-12-13. A small release between milestones.

- **Boiler view in the card** ([#317](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/317)): burner time and starts with short cycling marked, condensing share, flow/return spread and which room drove the boiler, with zoom and pan.
- **One-click learning data export**: a button that writes the anonymized file and links a download and a prefilled issue; nothing is sent ([guide](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/share-learning-data/)).

### v2.3: floor heating and an easier start

Released 2026-12-13. Milestone [v2.3.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/6).

- **Floor heating pump per room** ([#324](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/324)): an optional pump switch per room that runs while the room asks for heat, and an opt-in weekly run in the valve exercise slot so it doesn't seize.
- **Learning on from the start, observing only** ([#309](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/309)): new systems start with the learning features on; everything that writes (applying PID advice, the heating curve) stays off.
- **Heat source found for you** ([#310](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/310)): setup offers the OTGW, DIYLess, EMS-ESP or `thermostat.yaml` it finds, always confirmed by you.
- **Two card fixes:** the room that sets the flow is shown driving the boiler ([#342](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/342)), and the Boiler view takes its flow, return and flow setpoint entities from the integration ([#343](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/343)).

### v2.3.1: fixes

Released 2026-12-14. Milestone [v2.3.1](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/16).

- **Settings forms open with what is stored** ([#351](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/351)): the Flow, Advanced and Pump sections no longer open empty.
- **Learning with Flow from the integration** ([#353](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/353), [#354](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/354)): records the flow request the integration sends, and the PID advice only judges warm-ups of the PID in use.

### v2.3.2: a steadier hold

Released 2026-12-15. Milestone [v2.3.2](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/17).

- **A floor for the flow request** ([#355](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/355)): with Flow from the integration, a request below the return temperature is sent as 0 and a room below target starts at that floor, so the hold no longer swings between nothing and the limit.
- **Two small fixes:** the card shows the main reason a warm-up wasn't used ([#371](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/371)), and the room's window fields have labels again ([#373](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/373)).

### v2.4: try it first

Released 2026-12-19. Try the integration next to your current heating before it controls anything. From v2.4 on, a feature release holds at most five issues, so releases stay small and come often; user requests can still move things between them (see [how releases are planned](CONTRIBUTING.md#how-releases-are-planned)). Milestone [v2.4.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/12).

- **Shadow mode** ([#282](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/282)): install the integration next to your current heating and let it run without writing anything. The card shows what it would have done against what your heating did (start and stop times, missed comfort, heating into closed valves), with estimates clearly labelled as such. Opt-in; when you are convinced, one switch hands it control.
- **Learn before it controls:** in shadow mode, warm-ups are learned from when the existing thermostat starts heating, so a house that switches to control starts with learned warm-up times and PID values instead of defaults.
- **Shadow mode as the guided start** ([#312](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/312)): setup ends with control now or shadow first; from shadow, a switch to control with the learned values, so nobody is asked for PID gains.
- **What's missing** ([#311](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/311)): repairs that say what a missing or silent sensor costs, instead of asking for everything up front. Moved from v2.3 to keep that release small.
- **Stop early: daytime reheats and before a cooler preset** ([#164](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/164)): end a top-up at target minus the coast predicted by the hold profile, so a warm room lands on target instead of above it. Opt-in, with the same guardrails as applying the PID advice. The same prediction stops heating before a switch point to a cooler preset when the room will coast to the end within a set margin (moved from v2.2.0, and from v2.3 to keep that release small).
- **Home Assistant quality scale Gold** ([#363](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/363)): translated error messages, icons in `icons.json`, and a reconfigure flow for the heat source.
- **v2.4.1, 2026-12-20:** warm-ups and top-ups fitted before the #353 fix are fitted again with the flow water temperature ([#396](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/396))

### v2.5: heat pump ready, fewer boiler starts

Released 2026-12-22. Milestone [v2.5.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/13).

- **Heat pump readiness** ([#288](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/288)): find out if your house is heat pump ready, without changing anything. Per room, the lowest flow temperature that still kept it warm and which radiators are too small for low temperature heating, from your own data. Works in shadow mode too.
- **Excess heat to opt-in rooms** ([#344](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/344)): when a small room drives the boiler alone and it short cycles, rooms marked **May take excess heat** (off by default) open up to take the heat the boiler can't modulate down. Takes over the buffer rooms of [#80](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/80). Moved from v2.3 to keep that release small.
- **Card in your language** ([#332](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/332)) and a **graph-first Learning tab** ([#331](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/331)): progress, warm-up times against outdoor temperature, overshoot over time with PID changes marked.
- **Under the hood: the card is built from modules** ([#374](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/374)): one source file per part, same single file and address, nothing changes for you. Planned as v2.4.2, shipped with v2.5.0.
- **HACS zip release** ([#441](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/441)): each release ships as a zip file, so GitHub counts HACS downloads.
- **Add rooms from Home Assistant areas** ([#362](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/362)): pick an area and get a room with its sensor, TRVs and their inputs filled in; *Drives the heat source* is always your choice.
- **v2.5.1, 2026-12-22:** the heating curve and heat pump check no longer read far too low ([#465](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/465)), clearer Learning graphs ([#462](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/462)), and fixes for a false PID marker ([#455](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/455)), the learning data download link ([#457](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/457)) and a stopped scheduler restarting ([#461](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/461))
- **v2.5.2, 2026-12-23:** the Learning graphs zoom like the Boiler graph ([#464](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/464)), and learning samples record whether central heating was running ([#466](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/466))
- **v2.5.3, 2026-12-25:** TRVs count as quiet after 24 hours instead of 6, so healthy ones are no longer reported as not working, and each repair about a sensor or device names one cause ([#483](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/483))

### v2.6: initial house card

The whole heating system on one screen. Released 2026-12-28. Milestone [v2.6.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/18).

- **Rooms list their devices** ([#410](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/410)): each room reports its TRVs, sensor, windows and floor pump, so the card can show them.
- **System overview card** ([#411](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/411)): one full-screen card with the boiler, every room and each room's devices, and a detail window that explains what the room is doing and why.
- **A house or tiles** ([#479](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/479)): show the overview as a house with its floors, or as tiles.
- **In the menu** ([#475](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/475)): the overview in Home Assistant's left-hand menu, with a switch to turn it off.
- **Overview pipes** ([#412](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/412)): pipes coloured by water temperature, with moving stripes where water flows.
- **Floor pump in the Boiler graph** ([#443](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/443)): pump on/off shown in the Boiler graph bar. Fits the overview card.
- **v2.6.1, 2026-12-28:** the room temperature goes to each TRV at most once every 5 minutes ([#525](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/525)), the room that sets the water temperature keeps its valves open at target ([#544](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/544)), and the card shows the integration's closed-valve rule instead of its own ([#530](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/530))
- **v2.6.2, 2026-12-29:** fixes from the code review: late and missed TRV targets ([#548](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/548), [#549](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/549)), the heat source's limits ([#550](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/550)), the heating curve in a frost ([#563](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/563)), and learning records written twice or lost ([#567](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/567), part of [#565](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/565))
- **v2.6.3, 2026-12-29:** more fixes from the code review: a pump shared by several rooms ([#551](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/551)), switches left on after the system stops ([#552](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/552)), the closed-valve protection ([#553](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/553)), shadow mode with an OpenTherm Gateway ([#554](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/554)) and repeating the room temperature to the thermostat ([#555](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/555))

### v2.7: quality check

Released 2026-12-30. Milestone [v2.7.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/36).

- **Code review and audit** ([#493](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/493)): the whole code base, followed by the fixes picked from it. The urgent fixes came earlier, as v2.6.2, and the first batch as v2.6.3.
- **Dead room sensor** ([#529](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/529)): the room runs on the TRV temperature and the house card warns.
- **A smaller controller** ([#375](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/375)): `controller.py` split into parts per kind of device.
- **Home Assistant quality scale Platinum** ([#489](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/489)): strict typing, self-assessed.
- **v2.7.1, 2026-12-31:** Russian ([#608](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/608)), and more fixes from the code review: a weather forecast that never answers ([#556](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/556)), renamed rooms ([#557](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/557)), errors in optional parts ([#558](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/558)), a heat source that is off or not in flow mode ([#559](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/559)) and a smaller history ([#560](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/560))
- **v2.7.2, 2026-12-31:** more fixes, mostly from the code review: presence data in exports ([#564](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/564)), rooms taking turns as the winner ([#561](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/561)), damaged learning files ([#565](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/565)), automatic PID changes left unchecked ([#566](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/566)), early stop holding back a reheat ([#617](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/617)) and small control slips ([#562](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/562))
- **v2.7.3, 2027-01-01:** more fixes from the code review: Fahrenheit readings refused or converted ([#580](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/580)), odd data in the schedule file ([#568](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/568)), emptied settings ([#572](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/572)), wrong heat source or radiator valve choices ([#573](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/573)) and small learning leftovers ([#569](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/569))

### v2.8: expanding the house card

From here on, each feature release has one theme. Milestone [v2.8.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/27).

- **Edit a room on the card** ([#413](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/413), [#414](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/414)): admins change a room's sensors and settings in a popup.
- **When it will be warm** ([#416](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/416)): the time a room is expected to reach its target.
- **Excess heat** ([#509](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/509)): the integration learns which rooms make the boiler short cycle, and you choose where the extra heat goes.
- **A clear next step after setup** ([#524](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/524)): the last setup screen links to the house card.

### v2.9: settings in the card

Settings move from Home Assistant's menus to the house card, and fewer are asked. Milestone [v2.9.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/37).

- **System and features** ([#408](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/408), [#518](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/518)): the boiler, away and sun assist are set up in a window on the card, admins only. A feature is on when it has what it needs.
- **Fewer settings** ([#407](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/407)): what fits everyone or is measured is no longer a setting, and what only experts need sits under "More".
- **Found, not asked** ([#404](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/404), [#409](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/409)): a TRV's temperature input, comfort times, weather and gas meter.

### v2.10: setup in the card

Milestone [v2.10.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/39).

- **Two pages, then the card** ([#519](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/519), [#520](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/520)): Home Assistant asks for the heat source; the card guides you through the rest, up to Start heating.
- **Rooms from your areas** ([#438](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/438)): tick your Home Assistant areas and confirm once.
- **Your own room order** ([#478](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/478)): drag the rooms into place; the same on every screen.
- **Short menus** ([#521](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/521)): Home Assistant's menus keep only what you need when the card can't be used.

### v2.11: heat pump readiness

Milestone [v2.11.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/21).

- **Room table** ([#435](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/435)): the readiness verdict per room in the card.
- **Design temperature** ([#436](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/436)): an estimate for cold weather the house has not seen yet.
- **Export for an installer** ([#437](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/437)): the report as a page to show.

### v2.12: efficiency

Milestone [v2.12.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/26).

- **Stop warm-ups early** ([#459](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/459)): by the predicted coast, so a room lands on target.
- **Forecast and solar gain** ([#284](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/284)): start later, or aim lower, when the forecast says warmth or sun is coming, from what each room learned it gains. Generalises sun assist, and takes over its fixed morning window: the forecast and each room's learned sun gain say which hours count, so no window by sunrise or solar noon is needed.
- **Gas per room** ([#285](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/285)): the day's gas split over the rooms by their heat demand. An estimate: gas meters only give a daily total.
- **Monthly heating report** ([#290](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/290)): gas per degree-day for the month against earlier months and last year, with what changed in between.

### v2.13: guided unlocks

Features that act on the heating are suggested once enough is learned, and confirmed in the card. Milestone [v2.13.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/22).

- **The guided steps** ([#398](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/398), [#399](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/399), [#400](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/400), [#401](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/401)): stop top-ups early, warm by comfort times, the heating curve and applying PID advice.
- **What's next** ([#402](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/402)): the card shows which unlock is ready, how far the others are, and switches them on.

### v2.14: learning page

Milestone [v2.14.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/25).

- **Learning settings in the card** ([#406](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/406), [#405](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/405)): what was found on the boiler, and Kp/Ki/Kd hidden when they are not used.
- **Flow from the integration** ([#403](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/403)): as a guided unlock.

### v2.15: radiators and upkeep

Milestone [v2.15.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/38).

- **Sensors per heater** ([#415](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/415)): water temperatures and fan speed.
- **Maintenance alerts** ([#289](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/289)): a falling boiler pressure trend, TRV batteries running low, and an optional bleed reminder.
- **Export and import settings** ([#291](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/291)): a full backup of settings and learned values to bring back into Home Assistant. Shares its export code with the scrubbed learning data export ([#238](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/238)).
- **Home Assistant's colours** ([#496](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/496)): pick a standard colour or your own.
- **Ready for Home Assistant 2027** ([#505](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/505)): the card's device field and renamed entity IDs.

### v2.16: 3D house

Milestone [v2.16.0](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestone/32).

- **3D view** ([#480](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/480)): the house with depth, next to the flat view.
- **Room types** ([#486](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/486)): bedroom, bathroom, kitchen and so on.

## v3: hybrid heat pump, local and controllable

In the Netherlands a heat pump next to the boiler is set to become the norm when a boiler is replaced (planned from 2029, not law yet). The boiler stays, so this is where most users of this integration are heading. v3 makes the integration the local brain of a hybrid system.

- **Local control first.** Heat pumps that Home Assistant can read and control locally (OpenTherm, Modbus, a local API, or an ESPHome or similar module on the unit's own bus) get the full feature set and are what v3 is built and tested on. Units controlled through a vendor cloud are supported too, with an honest note on what that costs: slower or rate limited control, and less optimization when the cloud is slow or down. The docs list known working units and how they connect, from user reports.
- **A heat source with a cost model.** Each source knows what a kWh of heat costs right now: gas price over boiler efficiency, electricity price over the heat pump's COP at the current outdoor and flow temperature. The COP is learned from measured power and heat where meters exist, a default curve otherwise.
- **Choose the source hour by hour:** heat pump, boiler or both, by cost, within what the heat pump can deliver at that outdoor temperature. The boiler takes over below the heat pump's limit and for hot water.
- **Heat ahead on cheap electricity:** with hourly prices and solar surplus, warm the house a little above target while power is cheap and let it coast, within a comfort band you set per room. Built on the per room cooling model.
- **Heat pump friendly control:** long runs at a low flow instead of short bursts; minimum run and off times respected; valves of rooms with demand kept open.
- **Safe defaults:** the same quirks list as the boiler profile, extended to heat pumps; anything unknown starts in observe only.
- **Works next to the official requirements:** the heat pump has to meet the smart heat pump standard (NTA 8171) on its own. The integration never replaces that; it is the local layer on top that you control.

## v4: all-electric

For houses without gas, and the house this integration ends up in once the boiler goes.

- **Room balancing instead of a winner:** with a heat pump as the only source, rooms with demand are kept open at the lowest flow that meets every room, instead of one room driving and the rest closed. The balance itself is set on the lockshields; smart TRVs only open and close ([#209](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/209)). Steering the flow per room continuously needs valves or actuators that can modulate.
- **Cooling:** the same rooms, schedules and comfort band in summer for heat pumps that cool.
- **Hot water by price:** heat the tank when electricity is cheapest, with a minimum temperature and the legionella cycle kept.
- **Home energy coordination:** take part in a local energy plan with a home battery, solar and an EV charger (through Home Assistant's own energy data), without a vendor cloud.

## Later, not planned yet

- **PID values from the heat-up model** ([#135](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/135), steps 3 and 4): each room's PID values are calculated from its own heat-up model for today's weather and tomorrow's forecast, set before a warm-up, and checked by probing.
- **Hot water keep-warm schedule** ([#287](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/287)): optional and off by default; keep-warm off at night and when nobody is home, through the OpenTherm hot water enable, never the hot water setpoint.
- **Dynamic prices for electric heating** ([#286](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/286)): optional, only for an electric heat source: heat ahead in the cheapest hours within a comfort band. Groundwork for v3.
- **Price aware starts:** when a comfort time can be met from either side of the 06:00 gas price change, start on the cheaper side, within the comfort margin.
- **Lining up rooms:** schedules and comfort times of rooms that heat in the same hour are nudged together, so the boiler runs with more load and fewer starts.
- **Savings you can check:** a cost and energy sensor per day and per room against a baseline (degree-day corrected), so every feature above shows what it saved, or that it didn't.
- **Lowest flow that still meets comfort:** with comfort times known, the flow limit is lowered on mornings with time to spare, and judged on gas per degree-day, not only on comfort.
- **Boiler profile and known quirks:** pick the boiler make and model at setup (a suggestion from the boiler's own OpenTherm code where it can be read, always confirmed by you); anything the integration would write to the boiler is checked against a list of known problems (first entry: never write the hot water temperature on an Atag E325EC). Unknown boilers have boiler writes off by default. It arrives with the first thing the integration writes to the boiler.
- **Balancing assistant for fanless radiators** ([#187](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/187)): a radiator with an inlet and an outlet sensor shows its ΔT and tells you when it is steady, so you can set the lockshield once, step by step. No valve writes: a TRV can't throttle the flow in a useful way ([#209](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/209)). Waits for the inlet and outlet sensors on the first test radiator; with it, the TRVZB Adaptive Mode test ([#211](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/211)).
- **EMS-ESP flow setpoint** ([#292](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/292)): PID per room through `selflowtemp`; waits for a real EMS-ESP user, like [#278](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/278).
- **EMS boilers through EMS-ESP, out of beta** ([#278](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/278)): beta since v2.0.9 ([#255](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/255)); leaves beta once a real EMS-ESP user has run it and reported back.
- **Duty cycle for low load** in `thermostat.yaml` (burn at a fixed flow, then hold off longer than the anti-cycle time).
- **Electric heaters per room** as a heat source of their own, for rooms a heat pump can't reach well.
- **Learned occupancy:** suggest schedule changes from presence history; never applied without a confirm.
- **Top-up PID values:** only if the records show top-up overshoot changes with Kp and Ki (an open question from v1.6).

## How a feature gets in

1. Observe only, with records and an exit criterion written down in [the learning features page](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/learning/).
2. Shown on the card or in a sensor, so it can be checked in daily use.
3. Acts only when switched on, one change at a time, with a check that keeps it or reverts it.
4. Off by default until it has met its exit criterion in more than one house.

Ideas and data from your own house are welcome in the [issues](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues), especially which boilers, heat pumps and OpenTherm controllers you run and how they can be controlled locally.
