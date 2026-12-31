# Thermostat requirements

What the integration needs from the thermostat that drives your boiler, what each part gains you, and how to build it into your own ESPHome config.

**In one sentence:** for full multi-room control the thermostat must regulate on the integration's **Winning room temperature** and accept the winner's target; everything else on this page makes the learning features work, or makes the heating safer.

**Preferred:** an ESPHome OpenTherm thermostat with [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml). It covers every row below. Two ways to get the hardware:

- a [DIYLess Master OpenTherm Shield](https://diyless.com/product/master-opentherm-shield) on a WeMos D1 mini ESP32, with your own pins in `opentherm:`;
- a [DIYLess OpenTherm thermostat](https://diyless.com/product/opentherm-thermostat), ready built. The integration is built and tested on it, but it is not always in stock.

Any other OpenTherm adapter with an ESP32 works the same way; [OpenTherm hardware for ESPHome](hardware.md#opentherm-hardware-for-esphome) lists a few. Other thermostats are welcome; [Other thermostats](#other-thermostats) says what each one can and can't do.

## Capabilities

**Direction:** *read* means the integration only reads the entity; *write* means it sets it. **Level:** *required* for full multi-room control, *recommended* for the learning features, *optional* for extra detail.

### Heat source

| Capability | Direction | Level | Integration field or feature | Without it | In `thermostat.yaml` |
|---|---|---|---|---|---|
| Climate entity that accepts a target temperature and hvac mode | write | required | **Heat source** (type Climate entity) | No boiler control | `climate: platform: pid` (`main_climate`) |
| Regulates on the **Winning room temperature** sensor, not on a sensor of its own | read (by the thermostat) | required | Every room can start the boiler | *Target only*: the boiler follows the room where the thermostat hangs | `sensor: platform: homeassistant` with a 1 s heartbeat, used as the PID's `sensor` |
| Modulating flow request to the boiler, 0 means boiler off | inside the thermostat | required | Gentle low flow heating | On and off only: use the On/off switch heat source instead | `output:` `t_set` (0 to 100 °C, `zero_means_zero`) driven by the PID through `ch_flow_request` |
| Stops heating when Home Assistant is gone | inside the thermostat | required | Safety | Keeps heating towards the last target on a frozen temperature | `interval:` fail safe (5 minutes without the API: room temperature unknown, PID output off) |
| Central heating enable switch | write | optional | **Central heating enable switch** | The boiler's CH enable stays as the thermostat sets it | `switch: platform: opentherm` `ch_enable` |

### Flow limit and PID

| Capability | Direction | Level | Integration field or feature | Without it | In `thermostat.yaml` |
|---|---|---|---|---|---|
| Flow limit as a number entity | read | recommended | **Boiler maximum flow temperature**: warm-ups with another limit kept apart, PID advice limits scale with it, [heating curve data](learning.md#heating-curve-data) | Warm-ups at different limits are compared as if equal | `number:` `max_flow` (Central heating max flow temperature) |
| Kp, Ki and Kd as number entities, applied at boot and on change | read; write only with **Apply PID advice automatically** | recommended | **PID Kp / Ki / Kd**: PID advice | No PID advice | `number:` `main_kp`, `main_ki`, `main_kd` and the `apply_pid_params` script |
| Integral never below 0 | inside the thermostat | recommended | Faster mornings | The integral sinks overnight and has to unwind every morning | `climate:` `min_integral: 0` |
| Requested flow temperature sensor | read | recommended | **Requested flow temperature**: [heating curve data](learning.md#heating-curve-data), [low-load detection](learning.md#low-load-detection) | Low-load detection falls back to the flow limit and misses cycling below it | `sensor: platform: template` `flow_request`, published by `ch_flow_request` |
| PID integral sensor | read | optional | **PID integral** | Less detail in the warm-up records | `sensor: platform: pid` `INTEGRAL` |

### Boiler telemetry

| Capability | Direction | Level | Integration field or feature | Without it | In `thermostat.yaml` |
|---|---|---|---|---|---|
| Flame on, hot water active, central heating active | read | recommended | **Burner flame**, **Hot water active**, **Central heating active**: hot water split, warm-up flame starts, low-load detection | No hot water split, no flame starts | `binary_sensor: platform: opentherm` `flame_on`, `dhw_active`, `ch_active` |
| Flow water temperature | read | recommended | **Flow water temperature**: warm-up records, heating curve data | No flow data per warm-up | `sensor: platform: opentherm` `t_boiler` |
| Return water temperature | read | recommended | **Return water temperature**: [condensing share](learning.md#condensing-share) | No condensing share | `sensor: platform: opentherm` `t_ret` |
| Hot water setpoint as a **read only** sensor | read | optional | **Boiler hot water setpoint** | Setting changes don't show as a learning event | `sensor: platform: opentherm` `t_dhw_set` |
| Modulation, CH pressure, fault indication | read (card) | optional | [Cloudless Thermostat Card](card.md) | The card shows less | `rel_mod_level`, `ch_pressure`, `fault_indication` |
| OpenTherm member ID (who made the boiler) | read | optional | **Boiler member ID**: Boiler minimum power sensor; later a boiler profile you confirm | You pick the boiler by hand when profiles arrive | `sensor: platform: opentherm` `device_id` |
| Maximum capacity and minimum modulation | read | optional | **Boiler maximum capacity**, **Boiler minimum modulation**: [boiler minimum power](learning.md#low-load-detection) | Minimum power is measured or set by hand | `max_capacity`, `min_mod_level` |

### Never

| Capability | Why |
|---|---|
| A **writable** hot water setpoint (OpenTherm ID 56) | Writing it locks some boilers out: the Atag E325EC stops heating and hot water with C1 51. Set the hot water temperature on the boiler; read it with a sensor. See [Boiler notes](boiler-notes.md). |

## Build your own ESPHome config

For a DIYLess board (or any ESP32 with an OpenTherm adapter) where you keep your own config and add what the integration needs. Every snippet below is an excerpt of [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml), which passes `esphome config` as a whole. Keep the IDs, or change them everywhere they are used.

### 1. OpenTherm hub

```yaml
opentherm:
  in_pin: 21          # DIYLess; your adapter's pins otherwise
  out_pin: 22
  ch_enable: true
  dhw_enable: false   # a combi boiler still makes hot water on demand
  t_room: ch_room_temperature
```

### 2. The winning room's temperature

The PID regulates on this. Point `entity_id` at the integration's **Winning room temperature** sensor. The heartbeat keeps the PID fed when the value doesn't change.

```yaml
sensor:
  - platform: homeassistant
    id: ch_room_temperature
    entity_id: sensor.heating_winning_room_temperature   # yours may differ
    filters:
      - heartbeat: 1s
```

### 3. Flow request with a flow limit

`t_set` on a fixed 0 to 100 °C range; the PID output (0 to 1) times the flow limit is the request. Don't use `auto_max_value` or the boiler's panel maximum as the limit: on some boilers the range then stays 0 to 100 and the boiler follows requests up to its own bound.

```yaml
output:
  - platform: opentherm
    t_set:
      id: t_set
      min_value: 0
      max_value: 100
      zero_means_zero: true
  - platform: template
    id: ch_flow_request
    type: float
    write_action:
      - output.set_level:
          id: t_set
          level: !lambda |-
            float limit = id(max_flow).state;
            if (isnan(limit)) limit = 40;
            return state * limit / 100.0;
      - sensor.template.publish:
          id: flow_request
          state: !lambda |-
            float limit = id(max_flow).state;
            if (isnan(limit)) limit = 40;
            return state * limit;
```

### 4. Flow limit and PID values from Home Assistant

Number entities, restored after a reboot and applied to the PID at boot and on every change. Point **Boiler maximum flow temperature** at `max_flow` and **PID Kp / Ki / Kd** at the three gains.

```yaml
esphome:
  on_boot:
    priority: -100
    then:
      - script.execute: apply_pid_params

script:
  - id: apply_pid_params
    then:
      - climate.pid.set_control_parameters:
          id: main_climate
          kp: !lambda 'return id(main_kp).state;'
          ki: !lambda 'return id(main_ki).state;'
          kd: !lambda 'return id(main_kd).state;'

number:
  - platform: template
    name: "Central heating max flow temperature"
    id: max_flow
    entity_category: config
    unit_of_measurement: "°C"
    device_class: temperature
    optimistic: true
    restore_value: true
    initial_value: 40
    min_value: 25
    max_value: 80
    step: 0.5
  - platform: template
    name: "Central heating Kp"
    id: main_kp
    entity_category: config
    optimistic: true
    restore_value: true
    initial_value: 1.75
    min_value: 0
    max_value: 6
    step: 0.01
    on_value:
      - script.execute: apply_pid_params
  # Central heating Ki (main_ki) and Kd (main_kd) the same way
```

The PID output is a fraction of the limit, so a lower limit heats more gently with the same gains. To keep the response when you change the limit, scale Kp, Ki and Kd by old limit / new limit. Values stored on the device survive a flash: a changed `initial_value` doesn't replace them, so set new values in Home Assistant.

### 5. Requested flow temperature

```yaml
sensor:
  - platform: template
    name: "Central heating requested flow temperature"
    id: flow_request
    unit_of_measurement: "°C"
    device_class: temperature
    state_class: measurement
    accuracy_decimals: 1
    update_interval: never
    filters:
      - or:            # the PID writes every second
          - delta: 0.5
          - heartbeat: 60s
```

### 6. Boiler telemetry

Only add what your boiler reports; not every boiler supports every value.

```yaml
sensor:
  - platform: opentherm
    t_boiler:
      name: "Water temperature"
    t_ret:
      name: "Return water temperature"
    t_dhw_set:
      name: "Domestic hot water temperature setpoint"   # read only
    rel_mod_level:
      name: "Relative modulation level"
    ch_pressure:
      name: "Water pressure in CH circuit"
    device_id:                 # OpenTherm member ID, read once
      name: "Boiler member ID"
      disabled_by_default: false
    max_capacity:
      name: "Boiler maximum capacity"
      disabled_by_default: false
    min_mod_level:
      name: "Boiler minimum modulation"
      disabled_by_default: false

binary_sensor:
  - platform: opentherm
    flame_on:
      name: "Flame on"
    dhw_active:
      name: "Domestic Hot Water active"
    ch_active:
      name: "Central Heating active"
    fault_indication:
      name: "Fault indication"
```

### 7. The PID

```yaml
climate:
  - platform: pid
    id: main_climate
    name: "Central heating"
    heat_output: ch_flow_request
    default_target_temperature: 18
    sensor: ch_room_temperature
    control_parameters:
      kp: 1.75
      ki: 0.0075
      min_integral: 0
```

Pick this climate entity as the **Heat source**. Optional PID sensors (`platform: pid`, types `RESULT`, `ERROR`, `PROPORTIONAL`, `INTEGRAL`, `DERIVATIVE`) show why the loop does what it does; ESPHome reports them x100.

### 8. Fail safe

```yaml
interval:
  - interval: 30s
    then:
      - lambda: |-
          static bool lost = false;
          static uint32_t lost_since = 0;
          if (api::global_api_server->is_connected()) {
            lost = false;
            return;
          }
          if (!lost) {
            lost = true;
            lost_since = millis();
          }
          if (millis() - lost_since >= 5UL * 60UL * 1000UL && !std::isnan(id(ch_room_temperature).state)) {
            ESP_LOGW("failsafe", "No Home Assistant for 5 min: room temperature unknown, heating stops");
            id(ch_room_temperature).publish_state(NAN);
          }
```

Without it the heartbeat keeps feeding the PID the last room temperature, so it keeps heating towards the last target. When Home Assistant connects again the PID resumes.

**Check:** after flashing, the device's logs list every entity at boot, and each entity you point a field at shows up in Home Assistant.

## PID values by thermostat

Which PID decides the flow temperature, and what it starts with, depends on the thermostat. With [Flow from the integration](#flow-from-the-integration-a-pid-per-room) on, the integration runs a PID per room itself (first row). Otherwise it sends the winner's target and, for a firmware PID, the **Winning room temperature**.

| Thermostat | What sets the flow temperature | Starting values | PID advice |
|---|---|---|---|
| `thermostat.yaml`, stock DIYLess or the OpenTherm Gateway with **Flow from the integration** | The integration's PID per room; the heat source gets the highest request | Kp 70, Ki 0.3, Kd 0, in °C of flow | Yes, and **Apply PID advice automatically** |
| ESPHome with `thermostat.yaml` | Firmware PID on the Winning room temperature | Kp 1.75, Ki 0.0075, Kd 0, for a flow limit of 40 °C | Yes, and **Apply PID advice automatically** |
| ESPHome with your own config | Your PID | Your values | Only on the same scale: `climate: platform: pid`, output a fraction of the flow limit, Kp, Ki and Kd as number entities ([section 4](#4-flow-limit-and-pid-values-from-home-assistant)) |
| DIYLess with its stock firmware | Its own PI loop | Kp 30, Ki 0.01 (DIYLess defaults, another scale) | No |
| OpenTherm Gateway with its room thermostat | The room thermostat's own algorithm | Not visible to Home Assistant | No |
| EMS-ESP with its EMS room thermostat | The room thermostat and boiler | Not visible to Home Assistant | No |
| On/off relay | The integration switches the boiler on and off | None | No |

**The starting values are a start, not a tuning.** They come from the reference house (an Atag combi boiler, radiators, a 40 °C limit). The PID output is a fraction of the flow limit, so with another limit the same values heat harder or more gently. To keep the response, scale Kp, Ki and Kd by 40 / your limit ([Hardware](hardware.md#esphome-opentherm-thermostat-thermostatyaml)). From there the [PID advice](learning.md#warm-up-episodes-and-pid-advice) refines Kp and Ki from your own warm-ups. Kd is never written.

**The PID advice knows one scale.** Its limits (Kp 0.3 to 1.5, Ki 0.0005 to 0.01 on a 0 to 100 °C range) fit an ESPHome PID. Another firmware's values can be 100 times off, and an automatic change on the wrong scale goes straight to your boiler. With anything other than the first two rows, leave **PID Kp / Ki / Kd** empty.

### Flow from the integration: a PID per room

**Flow from the integration (PID per room)** (system settings, off by default, [#82](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/82)) moves the PID into the integration: every room calculates the flow temperature it needs, and the heat source gets the highest request of the rooms that drive it. The thermostat then only passes a flow setpoint to the boiler, so the PID values and their scale are the same whatever thermostat you have. Rooms that heat along only never set the flow. Existing installs keep the firmware PID until you turn it on.

- **ESPHome with `thermostat.yaml`** ([#202](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/202)): flash the current [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml), which adds the number *Central heating flow setpoint* and the switch *Central heating flow setpoint mode*. Point **Flow setpoint** at the number and **Flow setpoint mode** at the switch: the integration turns the mode on at start (and again when the thermostat comes back after being away) and off when the heating system stops, so the firmware PID takes over again. Switched off by hand, a repair [says so](troubleshooting.md#the-thermostat-is-off). The setpoint is capped at the flow limit, and 5 minutes without a new value means 0 (boiler off).
- **DIYLess with its stock firmware** ([#203](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/203)): point **Flow setpoint** at its manual mode climate (the target boiler temperature). It gets heat with the request as its target, or off when no room needs heat. To check on a real DIYLess: we tested this against Home Assistant only. Tried it? Tell us in [#541](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/541).
- **OpenTherm Gateway** ([#204](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/204)): nothing more to set. The request goes out as the control setpoint override (`opentherm_gw.set_control_setpoint`) of the gateway the heat source belongs to; 0 hands control back to the room thermostat, also when the heating system stops.

The request is sent again every minute, also when it didn't change.

What is sent stays within the limits of the heat source and the flow setpoint, because Home Assistant refuses anything outside them. A heat source whose minimum is above the off temperature gets its minimum. A request below a climate flow setpoint's minimum means off. A number flow setpoint has no off, so it gets its minimum.

**Settings** (system settings, next to the heat source):

| Setting | Default | What it does |
|---|---|---|
| Flow from the integration (PID per room) | Off | The switch |
| Flow setpoint | | Where the flow goes (Climate heat source only): a number or a climate |
| Flow setpoint mode | | `thermostat.yaml` only: the switch for flow setpoint mode |
| Maximum flow temperature | 55 °C | The cap, when the learning features have no *Boiler maximum flow temperature* with a value (that one wins) |
| PID Kp | 70 | °C of flow per °C below target (`thermostat.yaml`'s 1.75 at its 40 °C limit) |
| PID Ki | 0.3 | °C of flow per °C per second below target (0.0075 x 40) |
| PID Kd | 0 | °C of flow per °C/s the room rises |
| Floor at the return temperature | On | A request below the return water temperature is sent as 0 (see below) |
| Minimum flow temperature | 0 °C | A fixed floor; 0: none. With the return floor on, the higher of the two counts |

A room can have its own Kp, Ki and Kd (Edit room; empty: the system's). Heat only: the integral never goes below 0, doesn't build up while the request is at the cap, and starts from 0 again when the room stops heating. Each room's `flow` attribute shows its `request`, the `p`, `i` and `d` terms, its gains, `sets_the_flow` for the room whose request goes to the boiler, and the `floor`.

**A room at its target** keeps the part of its request that it built up while warming, so it goes on asking for warm water to stay there. As long as it sets the flow it counts as the room that drives the boiler: its TRVs get the [overshoot buffer](how-it-works.md#the-overshoot-buffer) and stay open, closed-valve protection counts its request, and rooms below their target show as heating along ([#544](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/544)). The request drops as soon as the room rises above its target.

**The floor** ([#355](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/355)). A boiler only fires when the flow setpoint is above its water temperature, so a request of 5 or 15 °C does nothing. Without a floor the PID swings between nothing and the cap while the room holds its target: with Kp 70 the useful band (return to cap) is only a few tenths of a degree of room error. With the floor, a request below it is sent as 0, and while a room is below target its request starts at the floor instead of climbing from 0. The floor is the return water temperature (needs **Return water temperature** on the learning page, or DIYLess telemetry) and/or the **Minimum flow temperature**, never above the cap. When the return is at or above the cap, as when a room with small radiators drives the boiler alone, the floor is the cap and the boiler runs on/off at its limit: that cycling is the boiler's minimum load ([#344](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/344)), not the gains.

**PID advice on the integration's own gains** ([#297](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/297)). With Flow from the integration on, the [PID advice](learning.md#pid-advice-with-flow-from-the-integration) judges the gains of the room to follow, and **Apply PID advice automatically** writes Kp or Ki where that room's value comes from: its own value in Edit room, or else the system setting. The firmware's PID values are no longer read or written. Planned next, for v2.3.0: **EMS-ESP** through the boiler's selected flow temperature ([#292](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/292)), once an EMS-ESP user can test it. A smart room thermostat that only takes a room target keeps its own PID, and the on/off relay has none.

**When Home Assistant stops: a known limit.** With a flow setpoint, Home Assistant is the controller. `thermostat.yaml` turns the flow off after 5 minutes without Home Assistant. For DIYLess with its stock firmware and for the OpenTherm Gateway, what happens when the setpoints stop coming is up to their firmware, and it isn't documented: they may keep heating at the last flow temperature until Home Assistant is back. That is outside what the integration can control, and accepted. If you want the fail safe, flash ESPHome with `thermostat.yaml`: the board is the same for DIYLess.

## Other thermostats

<!-- Same table as README "Which thermostat": keep both up to date. -->

| Thermostat | Heat source covered | Learning features | In practice |
|---|---|---|---|
| ESPHome with `thermostat.yaml` (DIYLess or any ESP32 OpenTherm adapter) | Full, with its own PID or with Flow from the integration | All | The tested path, and the only one with a fail safe when Home Assistant stops |
| DIYLess with its stock firmware | Full, with Flow from the integration (manual mode, [#203](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/203)), or with a Home Assistant automation (below) | Gas, night model, boiler telemetry read over MQTT with one switch (below); PID advice with Flow from the integration | Works for heating, with PID advice through Flow from the integration |
| OpenTherm Gateway | Full, with Flow from the integration (control setpoint override, [#204](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/204)); otherwise target only, its room thermostat decides | Gas, night model, telemetry; PID advice with Flow from the integration | Full control with Flow from the integration; otherwise the room thermostat decides |
| On/off relay | Full (the integration switches on and off) | Gas, night model; no PID, no flow data | No gentle low flow heating |
| Smart room thermostat with its own sensor | Target only | Gas, night model | A cold bedroom can't start the boiler while the room with the thermostat is warm |
| EMS-ESP with its EMS room thermostat | Full (beta), with the room temperature input | Gas, night model, telemetry | Beta: the EMS thermostat regulates on the winning room ([below](#ems-esp-nefit-bosch-buderus-junkers)); flow setpoint planned for v2.3.0 ([#292](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/292)) |

### DIYLess with its stock firmware

What the stock firmware (v2.x, closed source, MQTT with Home Assistant discovery) offers against the table above, from DIYLess's own [configuration overview](https://diyless.com/blog/opentherm-thermostat-cfg-overview) ([#108](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/108)):

- **Entities in Home Assistant:** climate entities only. Discovery creates two devices, *Diyless Thermostat* and *Diyless DHW*, with climates for heating, hot water and manual mode. The boiler telemetry is in one JSON state message; the integration reads it for you with one switch ([below](#boiler-telemetry-from-the-stock-firmware)).
- **MQTT topics:** every topic starts with `diyless_thermostat_` and the board's MAC address, for example `diyless_thermostat_CCDBA79784CC`. Find yours with MQTT Explorer or `mosquitto_sub -t 'diyless_thermostat_+/#' -v`.
- **Regulating on the winning room:** possible. Set its temperature source to *MQTT sensor* and publish the **Winning room temperature** to its `diyless_thermostat_<MAC>/.../properties/temperature` topic from an automation, at least every minute. It is the only way the stock firmware can follow the winning room. It ignores a single change of more than 50 %.
- **Target:** its heating climate entity accepts the target; pick it as the **Heat source**.
- **Fail safe:** built in. Without a valid MQTT temperature for 2 minutes it goes into sensor failure mode and, by default, shuts the boiler down (*Heat on sensor failure* off).
- **Flow limit:** *CH Max* (0 to 80 °C, through the `chmax` MQTT command or its web page). DIYLess's own advice matches ours: with another limit in place (a boiler service menu maximum, for example), set CH Max to the same value. The state message carries `chMax`; see the note under the sensors.
- **PID:** a PI loop with its own gains (Kp default 30, Ki default 0.01) on a different scale than ESPHome's. They can be set through its web page or a JSON `config` message over MQTT, but not as number entities, so there is **no PID advice** and no automatic apply. The state message carries `IntegralTerm`, on the same other scale.
- **Boiler identity:** its *Member ID* setting emulates a vendor code for the thermostat itself, to fix compatibility. The state message has no boiler member ID, maximum capacity or minimum modulation: set the **boiler minimum power** by hand, or let it be measured.

#### Boiler telemetry from the stock firmware

The thermostat publishes its state as one JSON message on `diyless_thermostat_<MAC>/stat/things/thermostat/properties`, and whether it is online on `diyless_thermostat_<MAC>/avail` ([#157](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/157), with a sample from DIYLess). The integration reads it for you ([#258](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/258)):

1. Set up Home Assistant's **MQTT** integration on the broker the thermostat uses, and pick the DIYLess heating climate as the **Heat source**.
2. Turn on the learning features, then in **Configure → Learning features** turn on **Read boiler telemetry from the DIYLess thermostat**. The switch only shows when the heat source is a DIYLess: the integration finds the MAC in its device (MQTT discovery), unique id or entity id.
3. The heating system device gets these sensors. They feed the learning fields you leave empty; a field you fill in yourself wins.

| JSON field | Sensor | Feeds |
|---|---|---|
| `FlameState` | Boiler flame | **Burner flame** |
| `DHWState` | Boiler hot water | **Hot water active** |
| `CHState` | Boiler central heating | **Central heating active** |
| `CHTemperature` | Boiler flow temperature | **Flow water temperature** |
| `CHSetpoint` | Boiler requested flow temperature | **Requested flow temperature** |
| `FlameLevel`, `CHPressure`, `FaultState` | Boiler modulation, Boiler water pressure, Boiler fault | The [Cloudless Thermostat Card](card.md): point its `modulation`, `pressure` and `fault` at them |

When the thermostat reports offline (`"ot": "offline"` on the avail topic) the sensors go unavailable; a field missing from the message, or `null`, stays unknown. Without MQTT set up nothing changes: a warning in the log, and the sensors stay unavailable.

**Fallback: MQTT sensors by hand.** For a field the integration doesn't read yet (the return temperature, below), or with the switch off, add MQTT sensors to `configuration.yaml` with your own MAC, and point the learning fields at them:

| JSON field | Integration field | Entity |
|---|---|---|
| `FlameState` | **Burner flame** | binary sensor |
| `DHWState` | **Hot water active** | binary sensor |
| `CHState` | **Central heating active** | binary sensor |
| `CHTemperature` | **Flow water temperature** | sensor |
| `CHRetTemp` | **Return water temperature** | sensor |
| `CHSetpoint` | **Requested flow temperature** | sensor |
| `FlameLevel`, `CHPressure`, `FaultState` | [Cloudless Thermostat Card](card.md) | sensor, sensor, binary sensor |

```yaml
mqtt:
  binary_sensor:
    - name: "DIYLess flame on"
      unique_id: diyless_flame_on
      state_topic: &state diyless_thermostat_CCDBA79784CC/stat/things/thermostat/properties
      value_template: "{{ 'ON' if value_json.FlameState else 'OFF' }}"
      availability: &avail
        - topic: diyless_thermostat_CCDBA79784CC/avail
          value_template: "{{ value_json.ot }}"
          payload_available: "online"
          payload_not_available: "offline"
    - name: "DIYLess hot water active"
      unique_id: diyless_dhw_active
      state_topic: *state
      value_template: "{{ 'ON' if value_json.DHWState else 'OFF' }}"
      availability: *avail
    - name: "DIYLess central heating active"
      unique_id: diyless_ch_active
      state_topic: *state
      value_template: "{{ 'ON' if value_json.CHState else 'OFF' }}"
      availability: *avail
    - name: "DIYLess fault indication"
      unique_id: diyless_fault
      state_topic: *state
      device_class: problem
      value_template: "{{ 'ON' if value_json.FaultState else 'OFF' }}"
      availability: *avail
  sensor:
    - name: "DIYLess flow water temperature"
      unique_id: diyless_flow_temperature
      state_topic: *state
      unit_of_measurement: "°C"
      device_class: temperature
      state_class: measurement
      value_template: "{{ value_json.CHTemperature }}"
      availability: *avail
    - name: "DIYLess return water temperature"
      unique_id: diyless_return_temperature
      state_topic: *state
      unit_of_measurement: "°C"
      device_class: temperature
      state_class: measurement
      # 0 means the boiler doesn't report it
      value_template: "{{ value_json.CHRetTemp if value_json.CHRetTemp else none }}"
      availability: *avail
    - name: "DIYLess requested flow temperature"
      unique_id: diyless_flow_request
      state_topic: *state
      unit_of_measurement: "°C"
      device_class: temperature
      state_class: measurement
      value_template: "{{ value_json.CHSetpoint }}"
      availability: *avail
    - name: "DIYLess relative modulation level"
      unique_id: diyless_modulation
      state_topic: *state
      unit_of_measurement: "%"
      state_class: measurement
      value_template: "{{ value_json.FlameLevel }}"
      availability: *avail
    - name: "DIYLess water pressure"
      unique_id: diyless_ch_pressure
      state_topic: *state
      unit_of_measurement: "bar"
      device_class: pressure
      state_class: measurement
      value_template: "{{ value_json.CHPressure | round(2) }}"
      availability: *avail
```

**Not verified on a running boiler yet.** The field names come from DIYLess; the sample was taken without a boiler heating, so check the values against the boiler's display once:

- `CHRetTemp` reads 0 on boilers that don't report the return temperature over OpenTherm; the sensor above then stays unknown and there is no condensing share. The switch leaves it out until a capture from a running boiler confirms it.
- `chMax` (CH Max, the flow limit) read 0 in the sample, next to `chBoilerMax` (the boiler's own maximum). Point **Boiler maximum flow temperature** at it only when it shows the CH Max you set.
- `DHWSetpoint` and `DHWTemperature` both exist; which one is the boiler's own hot water setpoint is not confirmed, so **Boiler hot water setpoint** is left out above.

Running a DIYLess on its stock firmware with a boiler that heats? A copy of the state message during a warm-up and during hot water use settles these in [#541](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/541).

**Recommendation:** for anything beyond heating, flash ESPHome. The board is the same; the config above is all it needs.

### EMS-ESP (Nefit, Bosch, Buderus, Junkers)

Boilers on the EMS bus don't speak OpenTherm. [EMS-ESP](https://emsesp.org) on a [BBQKees gateway](https://bbqkees-electronics.nl) brings them into Home Assistant locally over MQTT. **Beta:** built from the EMS-ESP documentation and its maintainer's answers, and fine tuned as EMS-ESP users report back in [#278](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/278).

- **Heat source:** pick the EMS-ESP climate entity of your heating circuit (one per circuit, usually hc1) as the **Heat source** (Climate entity). The integration sets its target to the winner's target; the EMS room thermostat and the boiler work out the flow temperature. On its own that is target only: the boiler follows the room where the EMS thermostat hangs. The room temperature input below makes it full multi-room control.
- **Don't write the flow temperature yourself:** `selflowtemp` is writable and stays until something else writes it, but with a room controller present the controller recalculates it and overwrites it.
- **Flow limit:** `maxflowtemp` is writable; point the learning features' flow limit field at it.
- **Write limits:** EMS-ESP skips the same value to the same entity within 55 seconds and warns above 10 writes a minute to one entity or 120 in total. The integration stays well under that.

**Full multi-room control: the room temperature input (beta).** EMS-ESP can act as a remote room sensor for the EMS thermostat. The thermostat then regulates on a temperature from Home Assistant instead of its own sensor: the integration sends it the **Winning room temperature**, so the boiler follows whichever room wins.

- **Set up in EMS-ESP:** set the heating circuit's `control` (select `thermostat/hc1/control`) to a remote type your thermostat family supports.
- **Set up in the integration:** in the heat source settings (at setup, or **Configure → System settings**), pick the `remotetemp` number as **Room temperature input** and the `control` select as **Room temperature mode**. While that select is off, a repair says the temperature sent is ignored.

  | Thermostat family | Remote types |
  |---|---|
  | RC300, RC310, Moduline, HMC310 | rc200, rc100, rc100h (tc100 on some) |
  | BC400 | rc100, rc100h, rc120rf |
  | UI800 | cr10, cr10h, cr20rf, rt800 |
  | RC35, RC30_N | RC20 style remote |
  | Junkers (not the old models) | FB10 style remote |

- **How often:** the integration writes on a change, at most once a minute. It writes again at every heartbeat, and when the input no longer holds the value, for example after EMS-ESP restarted. EMS-ESP repeats the last value to the thermostat about every 15 seconds. With no winner it sends the temperature of the room closest to its target, while the thermostat's target goes to the off temperature.
- **Turning it off:** a value outside 0 to 100 (usually -1) stops the emulation; the thermostat goes back to its own sensor. The integration writes -1 when the heating system is disabled or removed (and briefly when it reloads after a settings change).
- **When Home Assistant stops:** by default EMS-ESP keeps replaying the last room temperature with no end, so the thermostat keeps heating against a temperature that no longer changes. **Turn on "Disable remote on missing room temperature"** in EMS-ESP and set `remote_timeout` (hours, default 24) as short as you can live with: after that the emulation stops and the thermostat falls back, usually to outdoor compensation. If the gateway itself goes offline, the emulation stops at once and the thermostat's own firmware decides, usually an error and outdoor compensation.

Running EMS-ESP with a room thermostat? Try it and tell us how your thermostat follows the winning room in [#278](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/278), with a copy of your EMS-ESP entities. That is how this leaves beta.

---

Related: [Learning features](learning.md), [Cloudless Thermostat Card](card.md), [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml).
