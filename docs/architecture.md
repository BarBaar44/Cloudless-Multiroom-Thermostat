# Architecture

What each part of the integration does and why it is shaped that way. For contributors; [How it works](how-it-works.md) explains the same ideas for users.

All paths are under `custom_components/cloudless_multiroom_thermostat/` unless they say otherwise.

## Design rules

What every change should hold to. A new feature says in its issue which rules it touches, and how. Where a rule is not fully true today, the gap is listed; a change must not make it wider.

| Rule | Checked by | Gap today |
|---|---|---|
| 1. **Optional parts never stop the heating**: learning, boiler telemetry, card, menu item. | `test_learning.py`, `test_diyless.py`, `test_frontend.py`, `test_panel.py` | |
| 2. **When in doubt, stay warm.** An unknown never stops the heating. The exception: a room with no temperature at all is shut down. | `test_valves.py` (a valve that cannot say counts as open), `test_integration.py` (unknown presence counts as home), `test_survival.py` (a failed room sensor) | |
| 3. **Without Home Assistant, the boiler does not run on unchecked.** | `test_thermostat_yaml.py` (runs the fail safe's own code, not ESPHome) | Only `thermostat.yaml` has one. A relay, stock DIYLess and the OpenTherm Gateway do what their own firmware does. |
| 4. **The card shows and changes; the integration stores, checks and decides.** | `overview-card.test.js` (the card has no valve rule of its own) | No general check for new features. |
| 5. **Nothing new touches your boiler until you switch it on**, and you can try it first. | `test_flow.py`, `test_exercise.py`, `test_learning.py` (off by default), `test_shadow.py` (shadow mode writes nothing), `test_autotune.py` (a change that does not help is reverted) | No general check for new features. Stopping heat into closed valves is on by default, as a protection. |
| 6. **Work it out before asking**: find it, calculate it or learn it. Ask only what cannot be worked out, show what was chosen, and let the user correct it. | not checked | Setup still asks for things that could be found. |
| 7. **Your data stays home and survives updates.** Nothing is sent, and what cannot be read is never overwritten. | `test_export.py`, `test_schedule_store.py`, `test_store.py`, `test_privacy.py` (nothing is sent; reads the source, so it catches the usual ways, not every one) | |
| 8. **Everything on screen can say why.** | `test_decision.py` (every reason for a room's target) | Only room targets have a full "why". |

## Overview

```mermaid
flowchart LR
  sensors["Room sensors, windows,<br>presence, TRV reports"] --> controller
  scheduler["Scheduler<br>(week, overrides, sun, comfort)"] -->|room target| controller
  card["Card"] -->|"room climates,<br>integration actions"| scheduler
  controller["Controller<br>(winner, recompute)"] --> trvs["TRVs and room pumps"]
  controller --> source["Heat source<br>(relay, climate, OTGW)"]
  controller --> flow["Flow from the integration<br>(PID per room)"] --> source
  controller --> learning["Learning<br>(observes)"]
  learning -.->|only when opted in| source
```

A **recompute** is the heart of it. Any input that changes asks for one (debounced): the controller picks the room that drives the boiler, then brings every TRV, pump and the heat source in line. It works from the current state of everything, not from the event that triggered it, so a repeated event is harmless, and a write that got lost is put right by a later recompute (a heartbeat runs one regularly).

## Core

**`__init__.py`** sets up one controller per config entry, loads the schedules, starts the optional parts and registers the actions. Schedules load before the entities are created. Optional parts start last and may fail without taking the heating with them. A settings change reloads the whole entry; PID gains written by the advice are the exception.

**`controller.py`** owns the rooms, picks the winner and drives the heat source: starting, stopping and the recompute are here. Everything it does with one kind of device is in a part of its own, in `control/`. Its writes and those of its parts pass through one method (`_call`), and those of `flow.py` through another; there shadow mode records them instead of sending them. A room is held off with the off temperature, never with the TRV's off mode, because a TRV that is off ignores every setpoint. The one exception is a room with no temperature at all: its TRVs are switched off so they cannot reopen by themselves.

### The controller's parts (`control/`)

Split by device so a change to, say, the pumps can be read and reviewed on its own. The controller creates each part once and calls it during a recompute. A part reads shared state from the controller (rooms, winner, settings), keeps its own timers and never decides which room drives the boiler.

| Module | What it does |
|---|---|
| `room` | one room: its settings and what is known about it now |
| `inputs` | listens to room sensors, windows, TRVs, presence and devices; notices a failed room sensor |
| `external` | sends the room temperature to TRVs that take one, and keeps their sensor select right |
| `trvs` | what each TRV gets, what its report means, and the repair when it does not confirm |
| `valves` | stops the heat request when every valve is closed, and runs the weekly exercise |
| `pumps` | room pumps, with their overrun |
| `switches` | turns switches on and off, and off when the system stops for good |
| `excess` | which rooms take excess heat, and how long a small room waits |
| `remote_temp` | sends the winning room temperature to a climate heat source |
| `boiler` | the boiler entities and minimum output the integration knows |

The rules themselves stay outside `control/`, without Home Assistant where possible: `logic.py`, `valves.py`, `exercise.py`, `trv_check.py`.

**`logic.py`** holds the decisions that need no Home Assistant: winner selection, on/off hysteresis, pumps, TRV targets, excess heat. Kept pure so they can be tested on their own. One winner, because a boiler has one flow temperature; other rooms heat along through their own valves.

**`decision.py`** answers "why does this room have this target". It is derived from the same state as the target, in the same order, and stores nothing, so there is no saved answer to go out of date. It does repeat the order of the rules, so a change to those rules must be made here too.

**`climate.py`** is the room climate: the single source of truth for what a room wants, restored after a restart. `room_store.py` also keeps it by room id, for when the entity id changed or the restore data expired. It stays available when its sensor is gone. After 5 minutes without a reading the controller runs the room on its TRVs' temperature (survival mode, holding Eco), and shuts it down when there is none. Learning only ever sees the room sensor.

**`sensor.py`, `binary_sensor.py`, `switch.py`, `button.py`, `event.py`, `entity.py`** expose the controller's state as entities. They hold no logic of their own. Learning results are events and sensors, so users build their own notifications.

## Scheduling

**`schedule.py`** is the data model (presets, weeks, overrides) as pure functions on plain dicts. Everything is keyed on the room id, never the name, so renaming a room loses nothing.

**`schedule_store.py`** keeps that data in a Home Assistant store and not in the config entry, because editing a schedule must never reload the system.

**`scheduler.py`** applies it. It only sets a room's target and preset; away, windows and pauses still act on top, in the controller. If the schedule file cannot be used, rooms hold the temperature without schedule.

**`sun.py`** lets a sunny morning replace a warm-up. It decides once; an unreadable forecast means heating as scheduled, and it asks again twice.

**`comfort.py`** starts a "warm by" switch point early, using the room's learned warm-up. Without a model it can trust it uses a fixed lead time and says so.

## Heat source

The controller writes the heat source directly; there is no adapter class per type. A relay is switched with hysteresis. A climate entity or OpenTherm Gateway gets the winner's target.

**`flow.py`** (Flow from the integration) runs a PID per room whose output is a water temperature, and sends the highest request. It exists so ESPHome, stock DIYLess and the OpenTherm Gateway all work without your own automation, with one scale for the gains. The request is repeated every minute so a thermostat with a timeout keeps receiving it. When the system unloads it is set to 0 and control is handed back.

**`diyless.py`** reads boiler telemetry from a DIYLess thermostat over MQTT.

**`thermostat.yaml`** (repository root) is the ESPHome boiler thermostat. Its fail safe lives in the firmware, because it has to work when Home Assistant does not: after 5 minutes without a flow setpoint the flow is 0, and after 5 minutes without an API connection the room temperature becomes unknown, which stops the PID. Stock DIYLess and the OpenTherm Gateway have whatever their own firmware does.

## Valves and TRVs

**`valves.py`** stops the heat request when every valve has been closed for a while, so the boiler never fires into a closed circuit. A TRV that cannot say counts as open: an unknown never stops the heating. It is the only place that decides whether a valve is closed; the card shows what each room climate reports (`valves`).

**`exercise.py`** moves valves and pumps about once a week against limescale. It changes only what the TRV gets, not the room's target, so the boiler does not fire for it.

**`trv_check.py`** sorts TRV reports into confirmed, late, clamped, changed by a person, or not confirmed. Battery TRVs answer late and twice; without this a stale report would look like someone turning the knob.

## Setup and help

**`config_flow.py`** creates the system, its settings pages and the rooms (subentries). **`features.py`** makes everything beyond heat source, rooms and schedules a switch; off means no settings page, no entities, no card section, while the values are kept.

**`discovery.py`** suggests values for those forms, only when exactly one entity fits, and the user still confirms. **`const.py`** holds keys and defaults, **`util.py`** small helpers.

**`missing.py`** and **`repairs.py`** report what is missing or silent once it matters, instead of demanding every optional sensor up front.

**`shadow.py`** and **`shadow_core.py`** run the full logic next to your current heating, record what would have been written and compare, so you can judge the integration before it touches anything.

**`diagnostics.py`** is the settings and live state in one download. The presence and people-at-home entities and whether someone is home are redacted, and of the learning files only the sizes are in it.

## Learning (`learning/`)

The rule: it observes. It changes the heating only through features you opt into (applying PID advice, the heating curve, early stop, comfort times, excess heat), and a failure in it must never block heating.

Files named `*_core.py`, plus `autotune.py`, `curve_apply.py`, `progress.py` and `records.py`, are pure Python. **`runner.py`** and `runner_*.py` connect them to Home Assistant: sampling, files, events. The split lets the maths be tested on its own, without Home Assistant.

| Module | What it learns or does | Why, or the constraint |
|---|---|---|
| `tuner_core` | judges each warm-up, gives PID advice | learns from daily heating, no calibration run |
| `autotune` | applies the advice | one value at a time, reverts what did not help |
| `heatup_core` | how fast each room warms up | predicts each warm-up before adding it, so the model has to prove itself |
| `hold_core` | how far a room coasts after the flame stops | PID gains cannot reach overshoot that happens after the burn |
| `curve_core`, `curve_apply` | the water temperature the house needs per outdoor band | your own value for a band wins |
| `night_core` | night cooldown and the morning prediction | observe only |
| `gas_core` | heating gas per degree-day, hot water split off | raw gas use mostly shows the weather |
| `readiness_core` | is each room warm with 35 to 45 °C water | a heat pump question, answered from the curve data |
| `progress` | how far each feature is from proven | thresholds match [Learning features](learning.md) |
| `export` | anonymized copy of the data | nothing is ever sent; the user shares it or not |

## Card and menu item

The card's sources are in `frontend/src/` (repository root), bundled into one file in `www/`. **`frontend.py`** serves it and registers it as a dashboard resource, so it needs no separate install; **`panel.py`** adds the full screen menu item. Neither may block the heating.

The card holds no heating logic. It changes rooms through their climate entities and the integration's actions, so automations can do the same. One exception: an admin can edit the boiler thermostat's PID numbers from the overview.

## Data on disk

| Data | Where | Version | If it cannot be read |
|---|---|---|---|
| Settings and rooms | the config entry | 1.2, migrated on load | a newer major version is refused |
| Schedules, presets, overrides | `.storage/cloudless_multiroom_thermostat.schedule.<entry>` | 1; backup before each migration | left untouched, scheduling stops, rooms hold the temperature without schedule |
| Each room's on/off, target, preset and pause; a bypass TRVZB's valve position from before | `.storage/cloudless_multiroom_thermostat.<entry>.rooms`, read when Home Assistant's restore data has nothing | 1 | left untouched |
| Valve exercise, shadow report | their own stores in `.storage/` | see `exercise.py`, `shadow.py` | |
| Learning records | `cloudless_multiroom_thermostat/<entry>/*.jsonl` | per record: warm-ups 3 (4 with flow control), heating curve 2, others 1 | a broken line is skipped on its own, with a warning in the log |
| Learning state | `*.json` in the same folder | | wrong content: moved aside as `.corrupt-<time>`, the feature starts over. A read error: left where it is, tried again later |
| Minute samples | `samples/<month>/*.json.gz` in the same folder | | that warm-up has no samples |

Learning records are only appended (a one-time recalculation after an update replaces a file atomically), and state is written to a temporary file first, so a crash loses at most the line being written. Warm-ups of different schema versions are never compared, because they were measured differently.

## Keeping this page right

Move or add a module, or change a reason given here, and update this page in the same pull request.
