# Getting started

From nothing to a heating system with rooms on your dashboard. Every step can be changed later.

## First: control, or watch first?

Decide this before you start:

- **Control:** the integration runs your heating, writing to the heat source and your TRVs.
- **Shadow (observe only):** it runs next to your current heating, writes nothing, and reports what it would have done. Choose this if you want to see that before you hand over. See [Shadow mode](shadow-mode.md).

Setup only asks this as its **last** question, **Control or shadow**, and **Control** is preselected. You can switch later.

## What you need

### Minimum

To get it running at all:

- **Home Assistant 2026.11 or newer.**
- **A heat source Home Assistant can control.** Any of these:
  - an OpenTherm controller you run yourself (see Recommended below);
  - an **on/off relay** on the boiler: full multi-room control, but the boiler only knows on and off, so no gentle low flow heating;
  - a **smart room thermostat** or an **OpenTherm Gateway** with its room thermostat: *target only*. The boiler follows the room where that thermostat hangs, so a cold bedroom can't start it while that room is warm, and the PID advice has nothing to tune. [How it works](how-it-works.md) explains why.
- **A temperature sensor in every room.** Any temperature sensor in Home Assistant, in °C. Fahrenheit isn't supported: Home Assistant must be set to Celsius. A room without TRVs still tells the boiler it needs heat.
- **TRVs are optional.** With them, a room that doesn't need heat closes while another one heats. Any TRV that Home Assistant controls works.

[What a room sensor and a TRV need](rooms.md#what-a-room-sensor-and-a-trv-need) lists the details.

### Recommended

What this integration is built and tested on, and what the learning features are made for:

- **Thermostat:** an ESPHome OpenTherm thermostat with [`thermostat.yaml`](hardware.md#esphome-opentherm-thermostat-thermostatyaml): a [DIYLess Master OpenTherm Shield](https://diyless.com/product/master-opentherm-shield) on a WeMos D1 mini ESP32, or the ready built [DIYLess OpenTherm thermostat](https://diyless.com/product/opentherm-thermostat) when it is in stock. A few euros, two wires to the boiler, no cloud and no account. It replaces the thermostat on your wall and gives full multi-room control. Any OpenTherm adapter with an ESP32 works too, with your own pins in `opentherm:`. Building your own config: [Thermostat requirements](thermostat.md).
- **TRVs:** tested with these two, but any other TRV Home Assistant controls works too:
  - [Sonoff TRVZB](https://sonoff.tech/en-nl/products/sonoff-zigbee-thermostatic-radiator-valve): cheaper, fully local over Zigbee (Zigbee2MQTT or ZHA). The first choice where it fits.
  - [Shelly BLU TRV](https://www.shelly.com/products/shelly-blu-trv-single-pack): small, for radiators where space is tight. Bluetooth, through a Shelly BLU gateway.
- **Room sensors:** any will do; tested with the Xiaomi [LYWSD03MMC](https://www.zigbee2mqtt.io/devices/LYWSD03MMC-z.html), reflashed with Zigbee firmware ([how to flash](https://www.zigbee2mqtt.io/devices/LYWSD03MMC-z.html)). Cheap, tiny, battery powered, on the same Zigbee network as the TRVs, and they report in steps of 0.01 °C, which the [heat-up model](learning.md#heat-up-model-per-room) needs.
- **Boiler sensors** for the learning features: flame, flow and return temperature and the requested flow come with `thermostat.yaml`; a gas meter (a P1 smart meter reader, for example) for gas per degree-day and costs.

### Optional

- **Radiator booster fans:** DBE boards that blow air across the radiator fins while the radiator still gives off heat, so the same water temperature heats the room faster. Open hardware and ESPHome configs: [BarBaar44/ESPHome/DBE](https://github.com/BarBaar44/ESPHome/tree/main/DBE), board files in [BarBaar44/Custom-DBE](https://github.com/BarBaar44/Custom-DBE). They work on their own, next to the integration.

[Hardware](hardware.md) has the details and compares the two tested TRVs.

## Install

Search for **Cloudless Multiroom Thermostat** in the Marketplace, install it and restart Home Assistant. Then **Settings > Devices & services > Add integration > Cloudless Multiroom Thermostat**. The dashboard card comes with it.

Search doesn't find it? Use the button, or add the repository by hand as below.

[![Open your Home Assistant instance and open this repository.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=BarBaar44&repository=Cloudless-Multiroom-Thermostat&category=integration)
[![Open your Home Assistant instance and start setting up Cloudless Multiroom Thermostat.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=cloudless_multiroom_thermostat)

The first button opens the repository in the Marketplace of your Home Assistant, ready to install. After installing, the second button starts the setup.

**Adding it by hand:**

1. **Settings > Marketplace > Add from link**, enter `BarBaar44/Cloudless-Multiroom-Thermostat` and select **Add**. The Marketplace may ask you to connect GitHub first.
2. Open **Cloudless Multiroom Thermostat**, select **Install** and confirm. Restart Home Assistant if the Marketplace asks for it.
3. **Settings > Devices & services > Add integration > Cloudless Multiroom Thermostat**, if the setup didn't open by itself.

## The heating system

One heating system has one heat source. Setup asks for the heat source and your first room, nothing more; everything else is a switch on the **Features** page afterwards.

**1. Name and heat source.**

**Found for you** ([#310](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/310)): when Home Assistant already has a heat source the integration knows, setup lists it: an OpenTherm Gateway climate, a DIYLess thermostat, an EMS-ESP climate, or the climate of an ESPHome [`thermostat.yaml`](hardware.md#esphome-opentherm-thermostat-thermostatyaml) (recognised by its flow setpoint). Nothing is picked for you. Pick yours, and the next page comes filled in with what was found on its device (for `thermostat.yaml` the flow setpoint, the flow setpoint mode switch and the central heating switch; for EMS-ESP `remotetemp` and `control`). Check it and save. A heat source another heating system already uses is not listed. Every form that asks for a heat source also refuses one that is in use, a radiator valve of a room, and a thermostat of Cloudless itself. Pick **Something else** for any other heat source, or when you're not sure: then you choose the type below, as without a find.

| Type | Use it for | What it receives |
|---|---|---|
| **On/off switch** | A relay boiler | On when a room is the hysteresis below its target, off when every room reached its target |
| **Climate entity** | An ESPHome or DIYLess OpenTherm thermostat, or any thermostat with a setpoint | The target of the room that needs heat most |
| **OpenTherm Gateway (OTGW)** | The OTGW climate entity | The same target |

The Climate and OTGW types only send a *target*. For real multi-room control the thermostat must also regulate on the winning room's *temperature*, the integration's **Winning room temperature** sensor. The ESPHome PID in [`thermostat.yaml`](hardware.md#esphome-opentherm-thermostat-thermostatyaml) does. A thermostat that regulates on its own sensor heats for the spot where it hangs, whichever room won: see [How it works](how-it-works.md#which-heat-source-gives-full-multi-room-control).

**2. Heat source.**

| Setting | Default | What it does |
|---|---|---|
| Heat source | | The relay, thermostat or OTGW climate entity |
| Central heating enable switch | none | Optional. On while a room that drives the heat source is heating; off while none is (rooms off or paused, or only rooms that heat along) |
| Room temperature input | none | Climate only, beta. A number on the thermostat that takes the room temperature it regulates on (`remotetemp` on [EMS-ESP](thermostat.md#ems-esp-nefit-bosch-buderus-junkers)); it gets the Winning room temperature |
| Room temperature mode | none | With the input above: the select that puts the thermostat on it (`control` on EMS-ESP). A repair warns while it is off |
| Hysteresis | 0.3 °C | On/off switch only: start when a room is this far below its target, stop when it reaches it |

Climate and OTGW also have a closed **Flow from the integration** section, off by default: leave it closed unless you want the integration to set the flow temperature ([How it works](how-it-works.md)).

**3. Your first room,** in three short steps: name and temperatures, the temperature sensor and TRVs, and how it starts (Warm from 07:00 to 22:00 and Eco the rest of the day, every day, or scheduling off; see [Schedules](schedules.md)). [Rooms](rooms.md) explains every field; for a first room only the name and the temperature sensor matter.

**4. Control or shadow.** The last question: your choice from [the start of this page](#first-control-or-watch-first).

More rooms: **Add room** on the integration page; the gear next to a room edits it.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/integration-page.png" alt="The integration page: the heating system with its rooms, Add hub and Add room" width="720"></p>

## Features and settings

**Configure** on the heating system opens a menu:

- **System settings:** the heat source entities and these:

  | Setting | Default | What it does |
  |---|---|---|
  | Off temperature | 10 °C | Sent to the heat source and TRVs when nothing should heat (frost protection) |
  | Temperature without schedule | 15 °C | Held by a room without a schedule. See [Schedules](schedules.md) |
  | Skip unchanged TRV writes | on | Saves TRV batteries. When off, the heartbeat also resends every TRV target |
  | Heartbeat | 60 min | How often room temperatures are resent to TRV external inputs, even when unchanged |
  | Stop heating into closed valves | on | Stops the heat request while every TRV has been closed longer than the delay. See [Closed valves](how-it-works.md#closed-valves) |
  | Closed valves delay | 5 min | How long every TRV must be closed first |
  | Exercise the TRV valves | off | About once a week each TRV opens fully for a few minutes, so it doesn't stick. See [Exercising the valves](how-it-works.md#exercising-the-valves) |

- **Control or shadow:** **Control** (the default) or **Shadow (observe only)**: run it next to your current heating, write nothing, and compare. Setup asks it as its last question; shadow mode then tells you in Repairs when it has learned enough to take over. See [Shadow mode](shadow-mode.md).

- **Features:** one switch per feature, all off on a new system. A feature that is off has no settings page, no entities and no card section; its settings are kept for when you switch it back on.

  <p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/features.png" alt="The Features page: Presence and away, Windows, Sun assist, Guest mode and Learning features, each a switch" width="480"></p>

  | Feature | What it does |
  |---|---|
  | Presence and away | Rooms go off or to eco when everybody leaves. Opens its own page. See [Away](away.md) |
  | Windows | A room pauses while a window in it is open; the window fields appear in the room form. See [Windows](windows.md) |
  | Sun assist | On a sunny morning, rooms that get sun wait for the sun. Opens its own page. See [Sun assist](sun-assist.md) |
  | Guest mode | A *Someone is home* switch that ignores presence. See [Guest mode](away.md#guest-mode) |
  | Learning features | Learn how the house heats. Opens its own page. See [Learning features](learning.md) |

- A page for each feature that is on and has settings (Presence and away, Sun assist, Learning features).

Upgraded from before the Features page? Features you used stay on: a presence entity set means Presence and away is on, a room with window sensors means Windows is on.

### Another heat source

**System settings** changes the heat source entity, but not its type. To swap a relay for an OpenTherm thermostat (or any other type change), open the heating system's **⋮** menu and pick **Reconfigure**. Pick the type; the next page shows the heat source settings, filled in with what still fits (and, for a new type, a heat source that was found, as at setup). Rooms, schedules, features and learned data stay. Settings that belong only to the old type are removed, such as the hysteresis of a relay or Flow from the integration on a relay. The heating system restarts with the new heat source.

## Check that it works

Started in shadow mode? Then nothing is switched or sent: check the card's **Shadow** view instead ([Shadow mode](shadow-mode.md#what-you-see)).

In Control:

1. Add the [Cloudless Thermostat Card](card.md) to a dashboard (reload the browser once after installing).
2. Set a room to **Heat** with a target above its temperature. It shows as the winner, and the heat source gets its target (or switches on, with an on/off switch).
3. Set the target below the temperature. The room shows as reached and the heat source gets the off temperature.

Nothing happens? See [Troubleshooting](troubleshooting.md).

## What next

- [Schedules](schedules.md): shape each room's week in the card's **Week** view, and add presets of your own.
- [Away](away.md) and [Windows](windows.md), if you set a presence entity or window sensors.
- [Learning features](learning.md), to see how your house heats.

## Removing it

1. **Settings → Devices & services → Cloudless Multiroom Thermostat**, then **⋮ → Delete** on the heating system. Its rooms, entities, schedules and Repairs issues go with it; removing the last system also removes the card's dashboard resource.
2. Give the heat source its own control back: it no longer gets a room temperature or target. With `thermostat.yaml` the flow turns off after 5 minutes (its fail safe), so give it a room sensor of its own or go back to your previous setup. On an OpenTherm Gateway, clear the setpoint override so the room thermostat decides again. A switch heat source, the central heating switch and room pumps are turned off, also when you disable the system or set it to shadow mode. TRVs keep the last target they got.
3. The learning features' files stay in `/config/cloudless_multiroom_thermostat/`. A new installation does not pick them up: it starts with an empty history, in a folder of its own. Delete the old folder if you don't want it.
4. To remove the code too: the Marketplace, **Cloudless Multiroom Thermostat → ⋮ → Remove**, then restart Home Assistant.

[Download diagnostics](troubleshooting.md#download-diagnostics) first if you are removing it because something went wrong: it helps with an issue report.
