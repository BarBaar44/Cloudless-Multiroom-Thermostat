# Schedules

**In one sentence:** every room follows its own week schedule of presets, run by the integration itself, so the heating keeps to it with no dashboard or automation open.

## When you want it

Always: every room has a schedule, or you turn scheduling off for a room you control yourself. A room with neither holds the **Temperature without schedule** (15 °C) until you choose.

## How to turn it on

- **New rooms:** the last step of **Add room** asks how the room starts: Warm from 07:00 to 22:00 and Eco the rest of the day, every day, or scheduling off.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-week.png" alt="The Week view of the Cloudless Thermostat Card: one room's week in Sleep, Warm and Eco" width="412"></p>

## Settings

| Setting | Where | Default | What it does |
|---|---|---|---|
| Temperature without schedule | Heating system settings | 15 °C | Held by a room without a schedule, and by every room with a schedule while schedules are suspended |

A schedule is a week, Monday first. Each day has up to 12 switch points on 15 minute steps; each sets a preset (Eco, Warm, or Off) and holds until the next one, also over midnight and over days without points.

## How a room behaves

| The room | What it does |
|---|---|
| Has a schedule | Follows it. A target or preset set by hand lasts until the next schedule change (the next switch point to another preset; with one preset all day, until midnight) |
| Has no schedule | Holds the Temperature without schedule. Setting a target or preset is refused with "has no schedule: make one or turn scheduling off" |
| Scheduling off | Yours: presets, targets and your own automations work as before v2, nothing expires |
| Schedules suspended | Rooms with a schedule hold the Temperature without schedule; rooms with scheduling off are not affected. A change by hand starts that one room's schedule again, with the change on top, until schedules are resumed |

## Presets

Eco and Warm are built in; add your own (Sleep, for example), up to 10 in all. Each room has its own temperature per preset, or *not used*: a switch point to a preset the room doesn't use means **Off** for that room. Eco and Warm always have a temperature (the room form edits the same two values). A preset still used in a schedule can't be removed. Each preset can have a colour, used for it everywhere on the card. The card's presets dialog uses the `set_presets` action:

```yaml
action: cloudless_multiroom_thermostat.set_presets
data:
  presets:
    - {id: eco, name: Eco}
    - {id: warm, name: Warm, color: "#ff5722"}
    - {name: Sleep, color: "#5c6bc0"}   # new: gets the id sleep
  temperatures:
    climate.living_room: {sleep: 16.5}
    climate.office: {sleep: null}       # not used here
```

## Heating along

A room's schedule sets what it wants, not whether the boiler runs for it. With **Drives the heat source** off, such as a hallway, a room never starts the boiler: it reaches its scheduled temperature only while another room is heating, and waits otherwise. The card marks its schedule **Heats along only**. See [Drives the heat source](rooms.md#drives-the-heat-source) and [Rooms that only heat along](how-it-works.md#rooms-that-only-heat-along).

## Comfort times: warm by

A switch point can say **at** (the preset starts at that time, the default) or **by** (the room is at the preset's temperature by that time). In the card's schedule editor, tick **Warm by** on the selected block, or **by** next to a switch point on a phone. A `by` switch point to a warmer preset starts that preset early:

- **Learned:** with the [learning features](learning.md#heat-up-model-per-room) on and at least 5 warm-ups of the room fitted in today's outdoor band, the room's heat-up model works out how long the room needs from its temperature now, with the flow limit as the flow it gets, plus 10 minutes. The room starts as late as that allows, at most 4 hours early. The start is worked out again every 15 minutes, as the room keeps cooling meanwhile.
- **Not learned yet:** the room starts **Comfort time: start without a model** early (Edit room, 60 minutes by default) and says so.

Once the early start began it keeps going until the switch point, also after a restart. A change by hand wins as usual. A `by` switch point to a cooler preset or to Off simply starts at its time.

The card shows the difference: *Eco · Warm by 07:00 · starts 06:15*, or *(not learned yet)* when the fallback time is used, and *Warm by 07:00 · warming up since 06:15* once it started. The room's `comfort` attribute has the same (`starts`, `minutes_early`, `learned`, `why`), and the room's decision is `comfort_time` while it warms up early.

## Changes by hand

A change by hand on a room with a schedule lasts until the next schedule change, unless you choose otherwise with the `set_override` action (the card's *Keep this until* dialog uses it):

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/change-by-hand.gif" alt="Tapping a room's target on the card: set 18.5° kept when everyone is away, the room shows Manual 18.5°, then Back to schedule" width="480"></p>

| Keep this until | Ends |
|---|---|
| Next schedule change (default) | At the next switch point to another preset |
| For a time (1 or 3 hours in the card, up to 7 days) | After that time |
| Until I change it | Only with Back to schedule: the schedule is skipped for this room until then |

**Rooms with scheduling off** have no next schedule change, so a change by hand there lasts for the room's **Change by hand lasts** (Edit room, 3 hours by default). Then the room goes back to how it was before the change: off when it was off, or the target or preset it had. That covers switching on or off, a target and a preset, from the card, Home Assistant or an automation. A change that brings the room back to where it was ends it, a next change starts the time again, and `set_override` can pick another time (`next_change` means the room's own time there) or `permanent`. Set **Change by hand lasts** to 0 to keep changes until you change them again. Changes by hand on these rooms don't end when everyone leaves; away works on top as before.

**A target above the room temperature turns an off room on,** with or without a schedule, so you never need to switch heating on first. With scheduling off, a room switched on without a target starts one step above its room temperature.

**When everyone leaves, changes by hand end,** straight away, also "until I change it". Coming home gives what the schedule says. Tick **Keep when everyone is away** for a change that must stay, for example for a visitor Home Assistant doesn't track: it then ranks above away for that room. An open window and a pause still win.

**Off is off:** a room switched off stays off whatever its schedule says. Switch it back to heat and it does what the schedule says at that moment. A switch point to **Off** is different: the room stays on heat and holds the off temperature until the next point, but asks for no heat, just like a room that is switched off. When no room that drives the heat source is left heating, the central heating switch goes off and a [night](learning.md#night-cooldown-model) can start. The same goes for Off chosen by hand and for a preset the room marks *not used*. Frost protection stays: a room at Off that drops below the off temperature heats again, up to the off temperature. A target set by hand during an Off block heats the room again until the next switch point, so a schedule needs no automation that switches rooms off and on.

Away, windows and pauses work on top of the schedule, as before. The schedule keeps running underneath, so coming home or closing a window gives what the schedule says now.

## Common questions

**Why does my room say it has no schedule?** For example because the schedule file could not be read (**Settings > Repairs** then says why). Make a schedule with **Make schedule** in the [Cloudless Thermostat Card](card.md#schedules) or the `set_schedule` action, or turn scheduling off for the room. Repairs and the card's **N rooms without a schedule** note list the rooms without one.

**My automation stopped changing a room.** It sets a target on a room without a schedule; the automation trace shows the error. Give the room a schedule (the automation's change then lasts until the next schedule change) or turn scheduling off for it.

**What happens on daylight saving days?** Switch points are in local time. A point in the hour that is skipped in spring happens at the jump; a point in the hour that repeats in autumn happens once.

## Actions

| Action | Target | Fields |
|---|---|---|
| `cloudless_multiroom_thermostat.set_schedule` | a room climate | `week`: seven lists of `{time, preset}`, Monday first. `scheduling`: `on` (default) or `off`. Without `week`, turning on uses the schedule the room already had |
| `cloudless_multiroom_thermostat.set_override` | a room climate | A change by hand: `temperature` or `preset`; `until` (`next_change`, default, or `permanent`) or `duration`; `keep_when_away` (default off). With scheduling off, `next_change` is the room's Change by hand lasts and `keep_when_away` doesn't apply |
| `cloudless_multiroom_thermostat.resume_schedule` | a room climate | Ends a change by hand: back to the schedule, or with scheduling off back to how the room was |
| `cloudless_multiroom_thermostat.set_presets` | optional heating system | `presets`: the whole list (`id`, `name`, `color`; no id is new); `temperatures`: per room climate `{preset: value or null}`. See [Presets](#presets) |
| `cloudless_multiroom_thermostat.suspend_schedules` | optional heating system | Every room with a schedule holds the Temperature without schedule; a change by hand starts that room's schedule again |
| `cloudless_multiroom_thermostat.resume_schedules` | optional heating system | Rooms follow their schedules again |

Example, Warm from 07:00 to 22:00 every day:

```yaml
action: cloudless_multiroom_thermostat.set_schedule
target:
  entity_id: climate.living_room
data:
  week:
    - [{time: "07:00", preset: warm}, {time: "22:00", preset: eco}]
    - [{time: "07:00", preset: warm}, {time: "22:00", preset: eco}]
    - [{time: "07:00", preset: warm}, {time: "22:00", preset: eco}]
    - [{time: "07:00", preset: warm}, {time: "22:00", preset: eco}]
    - [{time: "07:00", preset: warm}, {time: "22:00", preset: eco}]
    - [{time: "07:00", preset: warm}, {time: "22:00", preset: eco}]
    - [{time: "07:00", preset: warm}, {time: "22:00", preset: eco}]
```

## Technical detail

Room climate attributes: `schedule_state` (`active`, `none`, `off`, `suspended`, `blocked`), `next_change` (`at`, local time, and `preset`), `override` (`target`, `preset`, `until` or none for until I change it, `keep_when_away`), `override_until`, `presets` (the system's presets in order, each with `id`, `name`, `color` and this room's `temperature`, none for not used). Schedules, preset temperatures and overrides are kept in `.storage/cloudless_multiroom_thermostat.schedule.<entry_id>`, versioned: a copy `<file>.v<N>.bak` is made before every migration, and a file written by a newer version, or one that can't be read or migrated, is never overwritten. A single override, guest mode end or sun assist record that makes no sense is dropped, and the rest of the file is used. With a blocked file (`blocked`) every room holds the Temperature without schedule, and Repairs says why.
