

<p align="center">
  <a href="https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/releases"><img src="https://img.shields.io/github/v/release/BarBaar44/Cloudless-Multiroom-Thermostat?style=for-the-badge&label=release" alt="Release"></a>
  <img src="https://img.shields.io/badge/Marketplace-listed-orange?style=for-the-badge" alt="In the Marketplace">
  <img src="https://img.shields.io/badge/Home%20Assistant-2026.11%2B-41BDF5?style=for-the-badge" alt="Home Assistant 2026.11+">
  <a href="custom_components/cloudless_multiroom_thermostat/quality_scale.yaml"><img src="https://img.shields.io/badge/quality%20scale-platinum%20-E5E4E2?style=for-the-badge&logo=homeassistant&logoColor=white" alt="Home Assistant integration quality scale: Platinum"></a>
  <a href="https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/actions/workflows/tests.yaml"><img src="https://img.shields.io/github/actions/workflow/status/BarBaar44/Cloudless-Multiroom-Thermostat/tests.yaml?branch=main&style=for-the-badge&label=tests" alt="Tests"></a>
  <a href="https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/actions/workflows/validate.yaml"><img src="https://img.shields.io/github/actions/workflow/status/BarBaar44/Cloudless-Multiroom-Thermostat/validate.yaml?branch=main&style=for-the-badge&label=validate" alt="Validate"></a>
  <a href="https://community.home-assistant.io/t/cloudless-multiroom-thermostat/1032363"><img src="https://img.shields.io/badge/community-forum-41BDF5?style=for-the-badge&logo=homeassistant&logoColor=white" alt="Community forum thread"></a>
</p>

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/custom_components/cloudless_multiroom_thermostat/brand/icon@2x.png" alt="Cloudless Multiroom Thermostat logo" width="160"></p>

# Cloudless Multiroom Thermostat

<h2 align="center">📖 <a href="https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/">Read the documentation website</a></h2>

<p align="center">Install, set up and every feature, with a menu and search.</p>

A Home Assistant integration for multi-room central heating without a cloud. Any number of rooms, each with its own temperature sensor and radiator valves, share one heat source: the room that needs heat most drives the boiler, and every other room heats along through its own valves. Everything is set up from the UI and runs locally.

Other integrations put a smart controller on the boiler. This one puts a [virtual thermostat in every room](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/how-it-works/) and lets the boiler serve them. The one requirement is an OpenTherm controller you run yourself, such as a DIYLess or a generic OpenTherm module with an ESP32: a few euros, two wires to the boiler, and ESPHome. In return each room gets its own control, the integration learns from how your house actually heats instead of a calibration run, and it is built for houses that heat several rooms independently.

- **No cloud:** Home Assistant, your TRVs and your boiler thermostat, nothing else.
- **Any number of rooms**, each with its own target, presets and window sensors.
- **A week schedule per room**, run by the integration itself: presets of your own, changes by hand that expire, suspend for the whole house and a guest mode.
- **Sun assist:** rooms that get sun wait for it on a sunny, mild morning.
- **One heat source**, as an on/off relay, an OpenTherm thermostat (ESPHome, DIYLess), an OpenTherm Gateway or EMS-ESP. Full multi-room control needs a relay, an OpenTherm controller without its own room sensor, or a thermostat that takes a flow setpoint (stock DIYLess, the OpenTherm Gateway), see [Which thermostat](#which-thermostat) and [Hardware](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/hardware/).
- **Presence aware:** rooms go off or to eco when everybody is away, and come back when someone is home.
- **Open window detection** per room.
- **Its own cards**, included: your house with everything in it, and a compact card for your dashboard.

## The house card: your whole heating in one picture

The **Cloudless Overview Card** is the center of the integration: the place to see what your heating does and why, and more and more the place to set it up. It draws your house from the floors and areas in Home Assistant, and it is in the menu as **Cloudless Thermostat** right after you update, with nothing to set up.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/overview-card-house.png" alt="The overview as a house: the boiler and the Attic under the roof, three rooms on the first floor and the Living Room on the ground floor, with warm water flowing through the pipes to every radiator" width="820"></p>

- **See what happens:** which room drives the boiler, which rooms heat along, every temperature and target, radiator valves and windows.
- **Follow the water:** flame, pump, modulation, flow and return, with pipes that move where water flows.
- **Ask why:** tap a room and it explains, step by step and in plain words, why it is heating or not.
- **Change things right there:** tap a temperature to set it and for how long, open the room's schedule, or tune the boiler's PID. For the other room settings it takes you to the right page.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/overview-card-room.png" alt="Room window of the Living Room: its target, how far it is short, what it asks for and the water in and out, with the same in words, its devices and its settings" width="620"></p>

**We are continuously working on the card: more options in the card itself, and less configuring through menus.** The [roadmap](ROADMAP.md) shows what is coming, and [the overview card page](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/overview-card/) explains everything it does today.

## The room card

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-schedules.png" alt="Cloudless Thermostat Card: every room with its schedule line, the Master Bedroom driving the boiler and the other rooms heating along" width="412"> <img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-week.png" alt="Cloudless Thermostat Card Week view: the Attic's week in Sleep, Warm and Eco" width="412"></p>

The **Cloudless Thermostat Card** shows every room with its temperature, target, Heat/Off, role and schedule, highlights the room the boiler heats for, and shows the boiler state: heating, pumping or hot water, modulation, faults and pressure warnings. Its Today and Week views and the schedule editor (drag on a tablet, a list on a phone) are where you make the schedules. It comes with the integration, no separate install: [docs/card.md](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/card/).

The **Boiler view** shows what your boiler really did: which room made it fire and for how long, burner starts with a hint when it short cycles, and flow, return and modulation over the day, so you can see whether it condenses.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/card-boiler.png" alt="Boiler view on a real house, 24 h: burner time and 35 starts with a short cycling hint, the Living Room drove the boiler, flow and modulation over the day" width="320"> <img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/change-by-hand.gif" alt="Tap a room's target on the card, pick how long it holds, and the room shows the change by hand" width="320"></p>

## Which thermostat

What you get depends on the thermostat that drives your boiler. [Thermostat requirements](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/thermostat/) has the details per capability, and what to add to your own ESPHome config.

Every thermostat that takes a flow setpoint gets full multi-room control. With **Flow from the integration** (a system setting, off by default) every room calculates the flow temperature it needs with a PID of its own, the heat source gets the highest request, and the PID advice tunes those values per room ([Thermostat requirements](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/thermostat/#flow-from-the-integration-a-pid-per-room)).

| Thermostat | Multi-room control | Learning features | PID advice |
|---|---|---|---|
| ESPHome with [`thermostat.yaml`](thermostat.yaml) (DIYLess or any ESP32 OpenTherm adapter) | Full, with its own PID or with Flow from the integration | All | Yes, optionally applied automatically |
| DIYLess with its stock firmware | Full, with Flow from the integration (manual mode, [#203](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/203)) | Gas, night model, boiler telemetry over MQTT with one switch | Yes, with Flow from the integration |
| OpenTherm Gateway | Full, with Flow from the integration (control setpoint override, [#204](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/204)); otherwise its room thermostat decides | Gas, night model, boiler telemetry | Yes, with Flow from the integration |
| EMS-ESP (Nefit, Bosch, Buderus, Junkers) with its EMS room thermostat | Full (beta), with the room temperature input | Gas, night model, boiler telemetry | Not yet: ready ([#292](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/292)), waiting for an EMS-ESP user to test it. [Setup and fail safe](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/thermostat/#ems-esp-nefit-bosch-buderus-junkers); feedback in [#278](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/278) |
| On/off relay | Full (the integration switches) | Gas, night model | No (no PID) |
| Smart room thermostat with its own sensor | Target only | Gas, night model | No: it only takes a room target and keeps its own PID |

**When Home Assistant stops.** With a flow setpoint, Home Assistant is the controller. `thermostat.yaml` turns the boiler off 5 minutes after losing Home Assistant; what stock DIYLess and the OpenTherm Gateway do is up to their firmware. [PID values by thermostat](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/thermostat/#pid-values-by-thermostat) explains the starting values and the known limits.

## Running in 10 minutes

You need Home Assistant 2026.11 or newer, a temperature sensor in every room and a heat source Home Assistant can control. TRVs are optional. Any temperature sensor and any TRV that Home Assistant controls work; Sonoff and Shelly TRVs are simply the ones it is tested with. [What you need](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/getting-started/#what-you-need) explains the choices.

1. **Install.** Search for **Cloudless Multiroom Thermostat** in the Marketplace, install it and restart Home Assistant. Search doesn't find it? Use the button below, or [add the repository by hand](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/getting-started/#install).

   [![Open your Home Assistant instance and open this repository.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=BarBaar44&repository=Cloudless-Multiroom-Thermostat&category=integration)

2. **Add the heating system.** **Settings > Devices & services > Add integration > Cloudless Multiroom Thermostat**, or this button. Pick the heat source type and its entity; the other settings can keep their defaults.

   [![Open your Home Assistant instance and start setting up Cloudless Multiroom Thermostat.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=cloudless_multiroom_thermostat)

3. **Add your rooms.** On the integration page, **Add room** for every room: a name and temperatures, its temperature sensor and TRVs, then how it starts (Warm 07:00 to 22:00 and Eco the rest of the day, or scheduling off).
4. **Add the card.** Reload the browser once, then add a card of type `custom:heating-control-card` to a dashboard. It finds the rooms by itself. Tap a room's schedule line to shape its week.

Set a room to Heat and give it a target above its temperature: it becomes the winner and the heat source gets its target. [Getting started](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/getting-started/) walks through every step and what to check.

## Documentation

Easier to read, with a menu and search: **[the documentation website](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/)**. It shows the latest stable release.

| Page | What it covers |
|---|---|
| [Getting started](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/getting-started/) | What you need, install, the heating system settings, your first room |
| [How it works](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/how-it-works/) | A virtual thermostat in every room, the winner and the two tiers |
| [Rooms](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/rooms/) | Room settings, presets, rooms that only heat along, roles |
| [Schedules](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/schedules/) | Week schedules per room, presets, changes by hand, scheduling off |
| [Sun assist](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/sun-assist/) | Rooms that get sun wait for the sun on a sunny morning |
| [Away](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/away/) | What happens when everybody leaves |
| [Windows](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/windows/) | Open window detection per room |
| [Cloudless Thermostat Card](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/card/) | The dashboard card and its options |
| [Cloudless Overview Card](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/overview-card/) | The whole system on one screen, and why each room is heating |
| [Learning features](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/learning/) | Optional features that learn how your house heats |
| [Share your learning data](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/share-learning-data/) | Send anonymized data when something needs improving, step by step |
| [Hardware](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/hardware/) | Heat sources, DIYLess, `thermostat.yaml`, TRVs and sensors |
| [Thermostat requirements](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/thermostat/) | What the thermostat must offer, and how to add it to your own ESPHome config |
| [Boiler notes](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/boiler-notes/) | Known problems with specific boilers |
| [Upgrading](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/upgrading/) | Updates, release notes, what to do after one |
| [Troubleshooting](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/troubleshooting/) | Common problems and how to find the cause |
| [Reference](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/reference/) | Every entity, attribute and service |
| [Architecture](docs/architecture.md) | For contributors: the design rules, what each part does and why |
| [Translating](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/translating/) | Weblate, the Dutch glossary and the translation checks |

[CHANGELOG.md](CHANGELOG.md) lists what changed per release; [ROADMAP.md](ROADMAP.md) where it is going.

## Translations

The integration speaks English, Dutch and Russian (machine translated, [improvements welcome](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/608)). Translations are done on [Hosted Weblate](https://hosted.weblate.org/engage/cloudless-multiroom-thermostat/), which keeps them in step with the code and checks them against a glossary; new languages are welcome there. See [Translating](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/translating/).

<a href="https://hosted.weblate.org/engage/cloudless-multiroom-thermostat/"><img src="https://hosted.weblate.org/widget/cloudless-multiroom-thermostat/multi-auto.svg" alt="Translation status"></a>

## Why this exists

I have been using Home Assistant for several years. One of the main reasons is automating my house with little or no cloud dependency. Over the years, some cloud dependencies still crept in quietly: Home Connect, SmartThings and Tado. Then Tado, and later SmartThings, announced changes to their business model that make users pay for connectivity.

When Tado did, more than a year ago, I started building a local heating system I had full control over. The hardware turned out to be the easy part. On the Home Assistant forum I found [a post by Dujith](https://community.home-assistant.io/t/opentherm-multi-room-brainstorming-ideas/337784) with a Home Assistant template holding a basic version of what is now one of the core principles: the two tier system. Kudos to him! I extended the template, added automations and ended up with a pretty good basic system, which heated my house for a full season before it became this integration. Having full control gave me insights and ideas, and opened the door to a much more efficient heating system.

Things really took off when I started using Claude Code for the programming, a skill I lack. That is how development works today: I design, review, monitor and make sure we are heading in the right direction. Claude Code writes the code.

## How this is built

Built in the open with an AI coding assistant, and I want to be clear about it. I design and decide; [Claude Code](https://claude.com/claude-code) writes the code, tests and docs. Every change has its own issue and a small pull request that I review, test on a VM with a simulated house (and, for heating changes, in my own house) and merge myself. Every pull request must pass the CI quality gates: at least 97 % test coverage on a real Home Assistant core, strict typing, lint and the Marketplace checks. I tag and publish every release. Commits by Claude Code are marked as such.

The full picture, who does what and how a change gets in: [How this is built](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/how-we-work/).

Where it is going next: [ROADMAP.md](ROADMAP.md).

## Development

Want to report a bug, try a beta or send a pull request? See [Contributing](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/contributing/).

- [`dev/`](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/test-setup/): a simulated house (rooms that warm up and cool down, TRVs, a thermostat with a PID like `thermostat.yaml`, a boiler that short cycles like a real one, gas meter and weather) to try everything without hardware, as a Docker container or a VM for Virtual Machine Manager, with a script that sets it all up through the real forms.
- `tests/`: tests on a real Home Assistant core (`pip install -r requirements_test.txt`, then `pytest --cov`), including `test_sim_house.py`, which runs the integration in a closed loop with the simulated house of `dev/`. CI fails below the coverage floor in `pyproject.toml` and also runs `ruff check`, `ruff format --check`, `mypy`, shellcheck, hassfest and the Marketplace validation. Weekly: mutation tests on the pure logic (`mutmut run`) and the slow sim tests (`pytest -m slow`), weeks of simulated time in which Apply PID advice automatically has to settle.
- `frontend/`: tests and checks for the card (`npm install`, then `npm test`; `npm run lint`, `npm run format:check`, `npm run typecheck` and `npm run coverage` run in CI).
- Every pull request that changes what users see or do also changes its page in [`docs/`](docs/).
- A change in what a thermostat supports updates both the [Which thermostat](#which-thermostat) table here and [Thermostat requirements](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/thermostat/).
