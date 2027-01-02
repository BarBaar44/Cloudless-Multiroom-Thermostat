# Learning features (observe only)

**In one sentence:** optional features that record how your house and boiler behave and say what they would change, without changing the heating.

Earlier versions called them *experimental features*, but nothing here is an experiment: they collect data to learn from. Settings made under the old name carry over by themselves.

**Observe only** is the default: nothing here changes the heating (no setpoints, no PID values, no schedule), with one opt-in exception: **[Apply PID advice automatically](#applying-the-advice-automatically)** writes the PID advice to your Kp and Ki numbers.

## When you want it

When you want to know how your house heats: what a degree colder costs in gas, how fast the living room cools at night, and whether the boiler's PID values can do better. Most useful with an OpenTherm controller such as [`thermostat.yaml`](hardware.md#esphome-opentherm-thermostat-thermostatyaml). The heating control itself (rooms, TRVs, winner, heat source) does not depend on them.

## How to turn it on

A new system starts with them on, observing only, filled with what Home Assistant already knows; systems set up before v2.3.0 keep what they had. To switch them on or off: **Settings > Devices & services > Cloudless Multiroom Thermostat > Configure > Features**, **Learning features (observe only)**. Fill in the entities on the next page (later under **Configure > Learning features**). Every entity is optional; each feature runs as soon as the entities it needs are set. Fields you never filled in come prefilled where Home Assistant already knows the answer: the flame, hot water, central heating, return water, boiler and PID entities from the heat source's own device, and the weather entity when you have exactly one. Nothing is saved until you save the page, and a field you cleared stays empty. [The entities on the settings page](#the-entities-on-the-settings-page) explains each one and where to get it.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/learning-settings.png" alt="The learning features page with the room to follow, comfort times, outdoor temperature, weather forecast and people at home" width="420"></p>

## What this is for

The aim is to learn how one room and the boiler behave, so the heating can later tune its own settings to the weather instead of running on fixed values. The room you pick under **Room to follow** (usually the living room: people are there and it leads the heating most often) is profiled:

- **How it warms up**: how the boiler's PID loop behaves on each warm-up, per outdoor temperature band (warm-up episodes).
- **How it cools down**: how fast the room loses heat at night (night cooldown model).
- **What it costs**: gas use corrected for the weather (gas per degree-day). This one covers the whole house and is the yardstick: it shows whether a change to the other two actually saved gas.

The end goal is **dynamic parameters**: PID values per outdoor band instead of one fixed set, and a morning start time that reaches the comfort temperature just in time (optimum start).

## When a feature is proven

What a feature needs is not only data but proof: does the model predict well, does the advice actually help, in more than one kind of weather. Each feature has a bar to clear. Until it does, it stays observe only. After it does, it may act on the heating, but only once you switch that on separately.

| Feature | Proven when | Then it may |
|---|---|---|
| Gas per degree-day | A full year of data (so a whole heating season), and with the boiler signals set, a measured (or set) hot-water rate | Serve as the official check for the other features |
| Night cooldown model | At least 30 predicted nights; in every outdoor band that occurs (5 or more of those nights) the average error is 0.3 °C or less and no night is off by more than 0.6 °C. Bands that don't occur aren't waited for | Optimum start: begin heating at the predicted time, only in confirmed bands |
| Warm-up episodes and PID advice | Confirmed in every outdoor band the house actually gets: each band with at least 5 of the last 30 warm-ups. A band is confirmed by [probing](#probing-values-that-get-no-advice) (neither a step up nor a step down was better, so the values were already right) or by a PID change (by hand or automatically): in that band, 5 or more valid episodes of the followed room after the change with less overshoot or a faster warm-up on average than the 5 before it in that band (or, when nothing before it can be compared, 5 that hold steady against a baseline of the first 5 after it), and gas per degree-day not worse | Set the PID values per outdoor band (gain scheduling) |

The night model counts its last 30 valid nights that had a prediction. A change is noticed when the effective gains of a warm-up differ from the warm-up before, whether you made it or [the advice was applied automatically](#applying-the-advice-automatically). Effective gains are Kp, Ki and Kd times what the PID output is multiplied by: the flow limit with `thermostat.yaml` (records from schema 3 on), otherwise 100. So a firmware change that rescales the output and the gains together, as `thermostat.yaml` did on 2026-11-07 (output times the flow limit instead of 0 to 100, Kp and Ki times 2.5), is the same controller and no change. There is one set of PID values for all weather, so a change is judged in every band it runs in: per band, its warm-ups on the new values against the 5 before the change in that band. One change can confirm several bands once the weather has varied; a later change replaces it.

Only the bands that occur need confirming: a band counts when at least 5 of the last 30 warm-ups of the followed room fell in it. The house adjusts to the weather it gets; it never waits for weather that doesn't come. A band that comes back with the season needs confirming again.

Only warm-ups with the same boiler flow limit and the same record schema are compared. When the change came together with a new flow limit or a schema change (a new version that measures differently), nothing before it can be compared. The first 5 warm-ups after the change in that band then become the baseline, and the band is confirmed once the next 5 hold steady against it: on average at most 0.1 °C more overshoot and at most 10% longer warm-up. The report names the change it judges and, per band, which path it is on, how many warm-ups are still needed and why nothing before it can be compared, for example:

> PID advice: 0 of 2 outdoor bands confirmed (0_8, 8_15 seen in the last 30 warm-ups), for the change of 2026-11-20 (Kp 1.75 → 1.9). 0_8: 2 of 5 warm-ups after the change, better so far (3 more warm-ups needed); 8_15: 1 of 5 warm-ups for a baseline (9 more warm-ups needed; nothing to compare with: no warm-ups in this band before it). Check gas per degree-day did not get worse

Only warm-ups count (top-ups are left out of the advice), so expect about one a day. Whether gas per degree-day got worse is left to you: one change does not move it enough to tell automatically.

The [Learning progress sensor](#live-sensors-and-events) shows where each feature stands against these numbers. They are a starting point and may be adjusted as more data comes in.

## Where each feature stands

| Feature | Stage | Needs | Output |
|---|---|---|---|
| [Gas per degree-day](#gas-per-degree-day) | **Checking**: running daily since October 2026, the figures are usable for comparing weeks | Gas meter, outdoor temperature. For the hot-water split also burner flame, hot water active, central heating active. Optional: people at home | `sensor.<system>_gas_per_degree_day`, plus [statistics sensors](#long-term-statistics) |
| [Night cooldown model](#night-cooldown-model) | **Learning**: first back-test was 0.2 to 0.8 °C off | Outdoor temperature, weather forecast, a room to follow | `sensor.<system>_night_prediction`, plus [statistics sensors](#long-term-statistics) |
| [Warm-up episodes and PID advice](#warm-up-episodes-and-pid-advice) | **Learning**: records reliably, advice not yet validated; applied only when you switch that on | Room to follow. Helpful: burner flame, outdoor temperature. For advice: Kp, Ki, Kd of a firmware PID (for example ESPHome) | `sensor.<system>_last_warm_up_overshoot`, `sensor.<system>_pid_advice`, plus [statistics sensors](#long-term-statistics) |
| [Live sensors and events](#live-sensors-and-events) | **Checking**: the above as it happens | Any of the above | `sensor.<system>_learning_progress`, the model sensors, `event.<system>_learning_events` |

The stages:

- **Learning**: collecting data and building the model. Read what it says, don't act on it yet.
- **Checking**: the numbers are useful and are being checked against what really happens; details may still change.
- **Proven**: it cleared its bar (see [When a feature is proven](#when-a-feature-is-proven)) and may act on the heating once you allow it. None has got there yet.

The stages describe the learning features only: they learn and monitor, they don't run the heating. They are optional (on for a new system, but never acting unless you allow it); the heating control itself (rooms, TRVs, winner, heat source, schedules) does not depend on them.

The analysis has run in one house (an Atag boiler on OpenTherm with an ESPHome PID) since October 2026; the stages above describe that analysis. If something looks wrong, please [open an issue](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues).

## The entities on the settings page

The settings page asks for a lot of entities. You do not need all of them: each feature starts as soon as the entities it needs are set, and an empty field simply means less detail. This section explains every field: what it is, why it is asked for, whether you need it and where you can get it.

### Which fields each feature needs

✔ = needed for the feature to run, ○ = optional, adds detail, blank = not used.

| Field | Gas per degree-day | Night cooldown model | Warm-up episodes and PID advice |
|---|---|---|---|
| Room to follow | | ✔ | ✔ (advice only counts this room) |
| Comfort time on weekdays / at weekends | | ✔ | |
| Outdoor temperature | ✔ | ✔ | ○ (sorts warm-ups by weather) |
| Weather forecast | | ✔ (for the prediction) | |
| People at home | ○ | ○ | ○ |
| Gas meter | ✔ | ○ | ○ |
| Burner flame | ○ (hot-water split) | | ○ (short-cycling check) |
| Hot water active | ○ (hot-water split) | | ○ (skips hot-water disturbed warm-ups) |
| Central heating active | ○ (hot-water split) | | |
| Hot water gas rate | ○ (leave empty: measured) | | |
| Flow water temperature | | | ○ |
| Return water temperature | | | ○ |
| Boiler maximum flow temperature | ○ (stored per day) | | ○ (keeps warm-ups with a different limit apart) |
| Requested flow temperature | | | ○ ([heating curve data](#heating-curve-data), [low load](#low-load-detection)) |
| Boiler minimum power | | | ○ (leave empty: measured) |
| Boiler hot water setpoint | ○ (stored per day) | | |
| PID Kp, Ki, Kd | | | ✔ for advice (all three) |
| PID integral | | | ○ |
| Apply PID advice automatically | | | ○ (off: advice only) |
| Heating curve: flow limit per outdoor band | | | ○ (off: the flow limit stays yours; see [Heating curve applied](#heating-curve-applied)) |
| Gas price before / after 06:00 | ○ (cost per day) | ○ | ○ (cost per warm-up) |

**A sensible start for most houses:** outdoor temperature, weather forecast and gas meter. That gives you gas per degree-day and the night model. The boiler fields only make sense with a smart (OpenTherm) boiler connection; the PID fields only with an ESPHome style PID.

**Long-term statistics.** Gas per degree-day reads Home Assistant's long-term statistics of the gas meter and the outdoor temperature, so both sensors need them. A sensor has them when it has a `state_class` (`measurement` for a temperature, `total_increasing` or `total` for a meter). Most integrations set this already. Check it under **Developer tools > Statistics**: if the sensor is listed there, it is fine.

### Room to follow

- **What:** one of your rooms, picked from a list.
- **Why:** the night model and the PID advice study one room in depth. Pick the room where people spend the most time and that leads the heating most often, usually the living room. Its **warm** temperature is the morning target for the night prediction.
- **Required:** yes, the form always has a value.
- **Where from:** your own rooms in this integration.
- **Renaming:** the room is matched by its id, not its name, so renaming it keeps its warm-up history. Each episode in `episodes.jsonl` stores the id of the room that led it (`room_id`). Older records without it, such as copied pyscript history, are matched by room name.
- **Changing it:** advice, the warm-up estimate, the night model and the progress check always use the room you follow now. Each night in `nights.jsonl` stores its room (`room_id`); older nights without one count for whichever room you follow. A warm-up recorded as `other_room` while another room was followed counts once you follow its room. A night in progress when you change the room is dropped.

### Comfort time on weekdays / at weekends

- **What:** the time in the morning by which the followed room should be warm.
- **Why:** the night prediction works out how cold the room will be at that time and when the heating would have to start to be warm by then.
- **With a schedule:** when the room to follow has an active schedule, its morning comes from the schedule instead ([Night cooldown model](#night-cooldown-model)); these times are only used on a day without a warmer switch point.
- **Required:** yes, with defaults you can keep.
- **Where from:** your own routine.

### Outdoor temperature

- **What:** a sensor with the temperature outside, in °C.
- **Why:** almost everything here depends on the weather. Gas use is corrected for how cold it was (degree-days), the night model needs the difference between inside and outside to know how fast the room cools, and warm-ups are grouped by outdoor temperature so advice compares like with like.
- **Required:** for gas per degree-day and the night model, yes. Without it, warm-ups still get recorded but all land in one "unknown" weather group.
- **Where from:**
  - **Your own outdoor sensor** (Zigbee, Bluetooth, a weather station) is best: it measures your house's real outside. Place it in the shade, out of the sun and away from walls that warm up.
  - **Your boiler**, if it has an outdoor sensor and an OpenTherm connection (OpenTherm Gateway, ESPHome OpenTherm).
  - **A weather service** works too: many weather integrations (Buienradar, OpenWeatherMap) add a temperature *sensor*. The default Met.no integration only has a weather *entity*; you can turn its temperature into a sensor with a template sensor (device class temperature, state class measurement).

### Weather forecast

- **What:** a `weather` entity that offers an **hourly** forecast.
- **Why:** at 21:00 the night model reads tonight's expected outdoor temperatures to predict how cold the room will be in the morning. It also records the wind speed during the night, since wind cools a house faster.
- **Required:** for the prediction, yes. Without it nights are still recorded and learned from, but no prediction is made.
- **Where from:** Home Assistant sets one up for you at installation: Met.no, usually called `weather.forecast_home`. Buienradar, OpenWeatherMap and similar weather integrations also work, as long as they have an hourly forecast. If the forecast is missing, the Home Assistant log shows "No hourly forecast from …".

### People at home

- **What:** something that says how many people are at home, as a number.
- **Why:** days when nobody was home are left out of the gas figures, because an empty house uses less gas and would make the weather correction look better than it is. Warm-ups and nights also note how many people were home: people, cooking and appliances warm a room too.
- **Required:** no. Without it, every day counts and nothing is left out.
- **Where from:** `zone.home` (filled in for you when it exists). Its value is the number of **persons** inside your home zone, so it works when each person has a device tracker, usually the Home Assistant Companion app on their phone. A sensor that counts people in another way (for example a template sensor) works too.

### Gas meter

- **What:** a sensor with the **total** gas use in m³, the number that only goes up.
- **Why:** this is the gas use itself, the thing gas per degree-day measures. Nights and warm-ups also record how much gas they used.
- **Required:** for gas per degree-day, yes.
- **Where from:** in the Netherlands and Belgium, the smart meter's P1 port, read with the DSMR Smart Meter integration, a HomeWizard P1 meter or a similar dongle. If your gas already shows up in Home Assistant's **Energy** dashboard, that sensor is the right one. A daily or monthly usage sensor (one that resets) does **not** work.

### Burner flame, Hot water active, Central heating active

With a DIYLess on its stock firmware as the heat source, **Read boiler telemetry from the DIYLess thermostat** fills these three, the flow water temperature and the requested flow temperature for you ([Thermostat](thermostat.md#boiler-telemetry-from-the-stock-firmware)).

- **What:** three on/off sensors from the boiler: is the flame burning, is the boiler making hot water for a tap or shower, and is it heating the house.
- **Why:**
  - Together they split each day's gas into **hot water** and **heating**. Only the heating part depends on the weather, so without the split a long shower can look like a cold day. All three are needed for the split.
  - Burner flame also counts how often the boiler starts during a warm-up. Many short starts (short-cycling) wear the boiler and waste gas.
  - Hot water active lets warm-ups be skipped when a lot of hot water was used in the middle of one; the boiler then stops heating the house for a while and the warm-up does not show how the heating behaves.
- **Required:** no. Without them gas per degree-day still works, but uses an estimate for hot water.
- **Where from:** only boilers with a digital connection give these, usually **OpenTherm**:
  - the **OpenTherm Gateway** integration (OTGW),
  - an **ESPHome OpenTherm** board (flame, DHW active and CH active binary sensors),
  - a **DIYLess** thermostat,
  - some manufacturers' own integrations.
  A boiler switched by a simple relay (on/off) cannot report these.

### Hot water gas rate

- **What:** how much gas the boiler burns per minute while it makes hot water, in m³ per minute. **Leave it empty**: the integration measures it.
- **Why:** in an hour with both heating and hot water (a combi boiler takes turns: hot water interrupts heating), the hot-water part of that hour's gas is its hot-water minutes times this rate. With the wrong rate, gas shifts between hot water and heating, and gas per degree-day is off.
- **How it is measured:** from draws outside heating hours. A draw counts when the hours on both sides had no heating, no burner and no hot water, so no heating gas leaks in and gas the meter reports an hour late is still caught. The rate is the draws' total gas over their total hot-water minutes, from the last 60 split days. Until 60 minutes are collected the split uses **0.019 m³/min** (measured on one boiler, about 11 kW on hot water). The gas per degree-day sensor says which rate is in use (`hot_water_rate`, `hot_water_rate_source`).
- **Short draws are left out.** A draw under 3 minutes of hot water (washing hands, a quick rinse) is too noisy: the meter's resolution and the boiler's start-up dominate. If your house mostly has short draws, collecting 60 minutes takes longer.
- **Built and tested in one house** where the boiler's hot water only goes to the bathroom (the kitchen has its own supply). Where the kitchen and other taps also use the boiler, the measured rate mixes showers with lower-flow draws. That should still be the right average for the split, but it has not been checked.
- **Required:** no. Only matters when burner flame, hot water active and central heating active are set.
- **Setting it:** only to pin a value you measured yourself (gas meter change during a shower with the heating off, divided by the hot-water minutes). A set value always wins over the measured one.
- **Changing it:** only days split after the change use the new rate. Days already split keep theirs, because Home Assistant keeps the boiler history for 7 days only. Each split day stores the rate it used and where it came from (`dhw_rate`, `dhw_rate_source` in `gas_days.jsonl`).

### Flow water temperature, Return water temperature

- **What:** two sensors in °C. *Flow* is the water leaving the boiler towards the radiators, *return* is the water coming back.
- **Why:** recorded with each warm-up and shown on the last warm-up overshoot sensor (highest flow, average return), so you can see how hard the boiler worked. A condensing boiler is most efficient when the return water stays below about 55 °C: then it recovers extra heat from its exhaust. With the return set, each warm-up also gets its [condensing share](#condensing-share).
- **Required:** no. They do not affect the advice.
- **Where from:** the same sources as the flame sensors: OpenTherm Gateway, ESPHome OpenTherm, DIYLess.

### Boiler maximum flow temperature, Boiler hot water setpoint

- **What:** two entities in °C: the highest flow temperature the thermostat asks for, and the boiler's hot water setpoint (OpenTherm ID 56). They are only read, never written, except the flow limit by the [heating curve](#heating-curve-applied) when you turn that on. The hot water setpoint is never written.
- **Why:** the maximum flow temperature caps what the PID can ask for. Lower it from 50 to 40 °C and warm-ups get slower with less overshoot, whatever the PID values are. The PID advice limits also follow it (see [the PID values](#pid-kp-pid-ki-pid-kd)). Each warm-up stores the limit (`max_ch`), advice only combines warm-ups with the same limit, and the [progress check](#when-a-feature-is-proven) only compares warm-ups before and after a PID change that had the same limit. A warm-up during which the limit changed is skipped (`max_ch_changed`). Each gas day stores both settings in effect at the end of the day (`max_ch`, `dhw_setpoint` in `gas_days.jsonl`), so you can see what a lower hot water setpoint did to the hot-water gas. When either setting changes, a `boiler_settings_changed` [learning event](#live-sensors-and-events) fires.
- **Required:** no. Without them nothing changes; older records without `max_ch` are only compared with each other.
- **Where from:** for the flow limit, the entity that sets the limit: with [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml) the **Central heating max flow temperature** number. The boiler's own maximum (ESPHome OpenTherm `max_t_set`, an OpenTherm Gateway) only fits when the thermostat really stops there; on the ATAG this was built on, the boiler followed requests above its panel maximum. For the hot water setpoint: ESPHome OpenTherm `t_dhw_set`, DIYLess, or an OpenTherm Gateway. **Don't make the hot water setpoint changeable from Home Assistant** just to see it: some boilers stop working when a thermostat sends it (see [Atag E325EC](boiler-notes.md#atag-e325ec-set-the-hot-water-temperature-on-the-boiler-never-from-the-thermostat-c1-51)).

### Requested flow temperature

- **What:** a sensor in °C: the flow temperature the thermostat asks the boiler for at this moment. Only read.
- **Why:** to check that the flow really stays at the [flow limit](#boiler-maximum-flow-temperature-boiler-hot-water-setpoint), and to collect data for a heating curve later. Each warm-up stores the highest and average request (`flow_req_max`, `flow_req_avg`) and the minutes the request was above the limit (`req_above_limit_min`). See [Heating curve data](#heating-curve-data).
- **Required:** no. Without it the warm-ups still record how long the real flow ran above the limit.
- **Where from:** with [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml) the **Central heating requested flow temperature** sensor. Other thermostats: whatever shows the control setpoint (OpenTherm ID 1), for example an OpenTherm Gateway.

### Boiler member ID, Boiler maximum capacity, Boiler minimum modulation

- **What:** sensors with what the boiler reports about itself over OpenTherm: its member ID (a number per manufacturer, ID 3), its maximum capacity in kW and its minimum modulation in % (ID 15). Only read.
- **Why:** `sensor.<system>_boiler_minimum_power` shows them in its `identity` attribute. Capacity times minimum modulation gives the [boiler minimum power](#boiler-minimum-power) without measuring. The member ID is groundwork for boiler profiles (v2.3): it will only ever *suggest* a make, which you confirm ([#107](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/107)).
- **Required:** no. Not every boiler answers these messages; an unknown value is skipped, and a minimum modulation of 0 % (often "not supported") is ignored.
- **Where from:** with [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml) the **Boiler member ID**, **Boiler maximum capacity** and **Boiler minimum modulation** sensors (read once at boot). An OpenTherm Gateway shows the member ID in its own integration. See [Thermostat requirements](thermostat.md).

### Boiler minimum power

- **What:** the boiler's smallest burner power in kW (the minimum load in its manual).
- **Why:** below it the boiler can only cycle. Shown on `sensor.<system>_boiler_minimum_power`; [May take excess heat](rooms.md#may-take-excess-heat) uses it.
- **Required:** no. Leave it empty and it comes from the boiler (maximum capacity times minimum modulation, when it reports them), otherwise it is [measured](#low-load-detection). Set it only to pin the value from the manual.

### PID Kp, PID Ki, PID Kd

- **What:** the three tuning values of the PID controller in your boiler firmware that decides the flow temperature. Roughly: **Kp** reacts to how far the room is below target, **Ki** to how long it has been below, **Kd** to how fast the temperature changes.
- **Why:** the PID advice suggests a better value for one of these. It needs to know the current values to suggest a change, and it notices when one changes so it can check whether the change helped. With [Apply PID advice automatically](#applying-the-advice-automatically) on, it writes Kp and Ki itself, so they must be **number** or **input_number** entities it can set.
- **Required:** all three for advice. Without them warm-ups are still recorded and judged, but no advice is given.
- **Where from:** an ESPHome firmware with a PID climate, where the values are exposed as **number** entities (or kept in **input_number** helpers that match what you flashed). The advice limits (Kp 0.3 to 1.5, Ki 0.0005 to 0.01, Kd 0 to 2000) fit an ESPHome PID driving an OpenTherm flow temperature on a 0 to 100 °C range. The PID output is a fraction of the flow range, so with the **Boiler maximum flow temperature** set the limits scale by 100 / limit: at 40 °C they are Kp 0.75 to 3.75, Ki 0.00125 to 0.025, Kd 0 to 5000. Without that field the 0 to 100 limits apply, so the 40 °C starting values of `thermostat.yaml` get no advice until you set it. **If your boiler has no such PID, leave these empty**: the advice would not make sense for it. Since 2.0.4 the integration also checks this itself: with the On/off switch or the OpenTherm Gateway as heat source, or Kp, Ki and Kd numbers from another integration than ESPHome, there is no advice and nothing is written, and the advice sensor says why. Input number helpers are still accepted. See [PID values by thermostat](thermostat.md#pid-values-by-thermostat).

### PID integral

- **What:** a sensor with the PID's integral term: the part of its output built up from how long the room has been below target.
- **Why:** recorded with each warm-up (lowest and highest value) to help explain an overshoot: an integral that keeps building up is a classic cause.
- **Required:** no. It does not affect the advice.
- **Where from:** ESPHome's PID climate can publish it as a sensor (`type: INTEGRAL`). ESPHome reports it as a percentage (times 100); the integration divides it by 100. A sensor from other firmware that reports the plain value would come out 100 times too small: leave the field empty, or feed it a template sensor that multiplies by 100.

### Gas price tomorrow before 06:00 / after 06:00

- **What:** two sensors with the gas price for tomorrow, before and after 06:00.
- **Why:** dynamic gas contracts change price at 06:00. The prices are shown next to the night prediction, so you can see whether starting the heating a bit earlier would be cheaper. They also give each warm-up and each day a [cost](#cost-per-warm-up-and-per-day).
- **Required:** no, purely informational.
- **Where from:** an integration for a dynamic energy contract, such as Frank Energie, Zonneplan, Tibber or EnergyZero. These usually give the current price or a list of prices; you may need a template sensor to pick tomorrow's price before and after 06:00.

## Heat pump readiness

`sensor.<system>_heat_pump_readiness` answers "would this house stay warm on a heat pump?" without changing anything. It reads the steady water temperature the [heating curve](#warm-up-episodes-and-pid-advice) learned for each room, which is the water temperature that holds the room at its target, and compares it with the 35 to 45 °C a heat pump runs well at.

- **State**: the estimated water temperature the limiting room needs, in the coldest outdoor band that has data. The limiting room is the one that needs the warmest water: it sets what the whole house can go down to.
- **Attributes**: `ready_at` (the lowest standard step, 35 to 70 °C in steps of 5, that holds the house), `limiting`, `undersized` (rooms whose radiator is too small) and `rooms`. Each room has its `verdict` (`ready`, `ready_at_higher_flow`, `radiator_too_small` or `no_data`), its `hold_flow`, its `radiator_factor` (how many times its current radiator output it needs at 45 °C) and `advice`.
- **Cold weather**: without data below 0 °C outdoors `cold_tested` is false: the evening report calls the line an estimate ("would be ready at ... in this weather, not tested below 0 °C yet"), not a verdict for the coldest days. It only reports weather it has seen; it does not extrapolate to a design temperature.
- **An estimate**: the water temperature is not read from a sensor, it is worked out from the burner's duty and the radiators' cooling between burns (see [Hold flow](#heating-curve-learned)). The cooling uses one default time constant (25 minutes); radiators and pipes differ per house, so treat the number as a few degrees either way until it can be learned per house.
- A radiator factor above 1.25 counts as too small. The factor uses the usual rule of thumb that a radiator's output follows (water minus room temperature) to the power 1.3.

It needs the heating curve learning and a few weeks of data per outdoor band.

## Gas per degree-day

**Question it answers:** did a change (a new setpoint, PID values, a schedule) save gas?

Raw gas use per day mostly follows the weather, so it can't show that. The feature normalises it with **degree-days**: base 18 °C, so a day averaging 8 °C outside counts 10. It reports **heating gas per degree-day** over the last 7 days (the sensor value) and 28 days (an attribute). It reads Home Assistant's long-term statistics of the gas meter and the outdoor temperature, up to a year back, so it has values straight away. Single days are too noisy in mild weather (one shower more or less outweighs the heating), which is why only rolling values are reported.

- **Hot water is split off per day.** When burner flame, hot water active and central heating active are set, each complete day is split into hot-water and heating gas from the hourly gas statistics and the boiler history. An hour without heating demand burned only for hot water. In an hour with heating demand, the hot-water part is its hot-water minutes at the [hot water gas rate](#hot-water-gas-rate), which the integration measures from showers outside heating hours (0.019 m³ per minute until it has enough). Home Assistant keeps that history for 7 days, so each split is stored as it is made. Days before the first split use a base estimate instead: the median measured hot-water gas, or the median gas on summer days without heating.
- **Days nobody was home are left out.** With **People at home** set (`zone.home` by default), a day counts as away only if nobody was home for the whole calendar day. The day you come back stays in: warming the house up again is real gas the trip cost.

**Gas meter:** a total meter in m³ with long-term statistics (for example a P1 or HomeWizard gas meter). The sensor shows `unknown` until a 7-day window holds at least 5 degree-days.

## Night cooldown model

**Question it answers:** how cold will the room be tomorrow morning, and when would the heating have to start to be warm in time?

When the heating goes off in the evening (no room that drives the heat source heating any more, between 18:00 and 02:00: switched off, or at a switch point to Off; a room with **Drives the heat source** off, such as a hallway on eco, doesn't count), a **night** starts. Every 10 minutes it samples the room you chose under **Room to follow**, the outdoor temperature, wind, that room's windows, the sun and how many people are home, until the heating comes back on (or 11:00). Nights shorter than 4 hours are ignored.

- **The quiet part of the night** (from 01:00 until sunrise or until heating starts, windows closed, on the morning the night runs into: the next day, or the same day for a night that starts after midnight) follows Newton's law of cooling, `dT/dt = -k * (T_room - T_outdoor)`, with time constant tau = 1/k.
- **The evening does not follow that law.** People, cooking and appliances keep a living room warm for a few hours after the heating stops, then it drops around bedtime. That part is learned as a plain number: the evening drop from 21:00 to 01:00. Only nights during which the heating was already off at 21:00 can measure it (the prediction applies it from 21:00); a night that starts later still teaches the cooling rate.

At 21:00 it takes the hourly forecast and predicts the room temperature at the morning time. From the warm-up speed of earlier morning warm-ups in a similar outdoor temperature, it says when heating would have to start to reach the morning temperature by then.

**The morning** ([#304](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/304)): with an active schedule on the room to follow, the first switch point of the morning's day (tomorrow, or today for a prediction after midnight) to a preset warmer than the night's, at that preset's temperature. *Warm by* and *at* switch points count the same. A living room still on Warm at 21:00 waits for its Eco of the night first, so Warm at 22:00 the evening before is never the morning. Without an active schedule, or on a day that stays on the night's preset, it is your **comfort time** (weekday and weekend times are settings) and the room's **warm** temperature. The night prediction sensor says which in `comfort_from` (`schedule` or `settings`), with `comfort_at` and `morning_target`. The next morning the prediction is compared with what really happened.

**Why still learning:** predictions start after 2 valid nights and 2 morning warm-ups. In the house it was built in, a back-test on the first 9 evenings was off by 0.2 to 0.8 °C. It needs many more nights before it can drive anything (for example an optimum start).

**The weather it gets** ([#139](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/139)): outdoor temperature is an input of the model, so it has to prove itself in each kind of night separately. But it doesn't wait for weather that doesn't come: only the bands with 5 or more of the last 30 predicted nights must hold. A new kind of night (the first frost) shows as "not confirmed yet" until it has 5 nights that hold; optimum start won't act in a band before that. The evening report shows it per band:

```
Night model: 30 of 30 predicted nights, 2 of 2 outdoor bands confirmed. below 0 °C: 2 of 5 nights (not confirmed yet); 0 to 8 °C: 14 nights, average error 0.12, worst 0.3 (holds); 8 to 15 °C: 14 nights, average error 0.18, worst 0.5 (holds)
```

### Cooling per room

Every night also samples every room, and fits each room's cooling by the same rules: quiet part only, its own windows closed (an open window makes that room's night invalid, reason `window`), enough difference with outside ([#102](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/102)). It is stored per room id in the night record (`rooms`), so renaming a room keeps its history.

The time constant per room (median of its last 7 valid nights, after 2) is in the `cooling_per_room` attribute of `sensor.<system>_night_prediction`. A room that cools fast needs to start earlier, and a well insulated room can coast longer. That is what comfort times per room and the buffer rooms will build on. Observe only: the prediction still uses the room to follow.

## Warm-up episodes and PID advice

**Question it answers:** is the boiler's PID loop tuned well for this house?

Once a minute it samples the heat source target, the winning room's temperature, flame, hot water, flow and return temperature, the boiler's maximum flow temperature, outdoor temperature and the gas meter. The highest flow temperature of an episode (`water_peak`) leaves out minutes with hot water: a combi boiler runs much hotter for a tap than for the radiators. An **episode** starts when the winning room drops more than 0.1 °C below target. From the start it follows that room's temperature and target, also after it reaches the target and no room wins any more. It ends after 4 hours without reaching the target, or when heating stops. Once the room reaches the target, a **watch** follows: it measures how far the room overshoots and dips, and how often the burner starts. The watch ends:

- at the **first reheat**: the burner starts again for heating after it went off. What comes after that is the next heat, not this warm-up. A hot-water draw doesn't count.
- when heating stops, the target changes, another room starts winning or the room's window pauses heating. The episode is judged on what came before, if the watch lasted at least 20 minutes.
- after 90 minutes at the latest.

Each record stores how long the watch lasted (`watch_min`) and why it ended (`watch_end`: `reheat`, `heating_stopped`, `target_changed`, `winner_changed`, `garden_doors` or `cap`).

An episode in progress survives a restart, such as one to install an update: it's saved every 5 minutes and when Home Assistant stops, and the minutes it missed are filled with the last sample. After a gap of more than 15 minutes the episode is dropped.

Each episode is judged on time to target (more than 60 minutes is slow), overshoot (more than 0.4 °C), the dip below target afterwards (more than 0.4 °C) and flame starts per hour (more than 6 is short-cycling). A [low-load](#low-load-detection) warm-up is never called short-cycling or swinging: there the cycling comes from the boiler, not from the PID.

- **Only episodes led by the room to follow count for the advice that can be applied.** Others are recorded (reason `other_room`), get [advice of their own](#advice-per-room), and count again if you follow their room later.
- **Only warm-ups count, not top-ups.** An episode that starts less than 0.5 °C below target is a **top-up** (`kind: top_up`): the burner reheating a room that sits just below target. Top-ups are valid records, shown in the `warm_up_finished` event with "top-up (not used for advice)", but the advice, the progress check and the automatic changes leave them out. On a boiler whose minimum output is well above the room's load, one burn overshoots whatever the PID values are, so top-ups would push Ki down for nothing. The watch ends at the first reheat, so a quiet afternoon can produce several top-ups. Whether top-ups would gain from PID values of their own is an open question: the records keep them so that can be checked later.
- **Disturbed episodes are skipped:** winner or target changed, or that room's window paused heating, before the room reached the target or within 20 minutes after; heating stopped in that time; more than 10 minutes of hot water; the boiler's maximum flow temperature changed; or shorter than 30 minutes.
- **Advice needs agreement:** the last 2 valid episodes in the same outdoor band (below 0, 0 to 8, 8 to 15, above 15 °C) and with the same boiler maximum flow temperature must point the same way. Only records of one schema are compared, here and in the before and after comparison of a PID change. Then exactly one value moves by 10%: overshoot means lower Ki; swinging or short-cycling means lower Kp; slow without overshoot means raise Kp. Hard limits: Kp 0.3 to 1.5, Ki 0.0005 to 0.01, Kd 0 to 2000 for a 0 to 100 °C flow range, scaled by 100 / the recorded flow limit when there is one. A value outside its range gets no advice ("outside the range the advice knows"): moving it into the range could go against the verdict, and it usually means another PID scale.
- **Advice only appears when Kp, Ki and Kd are all set.** Without them the advice sensor says "no PID numbers configured". When they are set but have no value (the device is offline, or still connecting after a restart) it says "PID numbers unavailable", keeps the stored advice, and shows it again as soon as the numbers have values. Those limits fit an ESPHome PID climate driving an OpenTherm flow temperature; for another controller they may not make sense.

**Why still learning:** no advice has been applied and checked yet. Without the option below it says what it *would* do, nothing more.

### Advice per room

Every room that has led at least 2 valid warm-ups gets its own advice, judged on its own warm-ups by the same rules. It is observe only: never applied, also with **Apply PID advice automatically** on. There is one PID in the thermostat, and it follows the room to follow.

It answers a question for later: do rooms warm up so differently that each needs PID values of its own ([#82](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/82))? If the rooms keep getting the same advice, one set of values fits the house. If they don't, the advice per room is where each room's values start.

You find it in the `per_room` attribute of `sensor.<system>_pid_advice` (room, whether it is the room to follow, number of warm-ups, advice). Rooms with fewer warm-ups are left out; a room that does not drive the heat source never leads a warm-up, so it never shows up.

### Applying the advice automatically

With **Apply PID advice automatically** on (off by default, on the learning features page), the advice is not only reported but written to your Kp or Ki number after the warm-up that produced it. This is how the advice proves itself: a change has to be applied before the progress check can see whether it helped.

Guardrails:

- **One value, one small step:** the advice's own 10% step, rounded to the number's step, never outside the [limits](#pid-kp-pid-ki-pid-kd) for the current flow limit. Kd is never written, and the flow limit only by the [heating curve](#heating-curve-applied).
- **Its own warm-ups first:** a change is only made when the warm-ups the advice is based on ran on the current values. After a change, 2 valid warm-ups of the followed room in the same outdoor band, flow limit and schema decide whether it stays. Until then nothing else changes.
- **Revert when not better:** the problem the advice acted on must be smaller on average than in the 2 warm-ups before (overshoot for Ki, flame starts or undershoot for swinging, warm-up time for slow), and the other one of a pair must not get worse. Otherwise the old value is written back, and that same change is never tried again.
- **You can always take over:** change Kp, Ki or Kd yourself and the check in progress ends without a revert.
- **A check stays with its room:** follow another room and the change is still judged on the warm-ups of the room it started in.
- **Nothing is forgotten:** a change is saved before the value is written, so a restart or a full disk in between cannot leave a value that is never checked.
- **No check waits forever:** after 14 days without 2 such warm-ups (the weather moved to another band, few clean mornings) the check ends as inconclusive and the change stays. There is no evidence it made things worse, and the next advice can follow.
- **Only warm-ups:** top-ups are left out of the advice and of the check.
- **Failures never block heating:** a value that can't be written is logged and tried again after the next warm-up.

### Probing values that get no advice

Advice only comes when a warm-up misses a target, so values that are already good would never be tested, and the feature could never show it works. With **Apply PID advice automatically** on, the integration therefore also probes:

- **When:** 5 warm-ups in a row of the followed room ran on the current values and met every target (no overshoot above the limit, no swinging, not slow), and there is no advice.
- **What:** Kp one 10% step up, rounded to the number's step and inside the limits. 5 warm-ups in the same outdoor band, flow limit and schema then decide.
- **Better** (less overshoot or a faster warm-up on average, the other not worse than the warm-ups before the probe): the new value stays, and the next probe starts from it after another 5 good warm-ups.
- **Not better:** the old value is written back and Kp is probed one step down the same way. Neither direction better: the values are **confirmed optimal** for that band, flow limit and schema, and are not probed there again until they change.
- **Safety:** a probe warm-up that misses a target ends the probe at once and writes the old value back. A probe without 5 warm-ups after 14 days is reverted too: unlike advice, nothing asked for it.
- **Advice first:** advice always wins; a probe only starts when there is none. Changing Kp, Ki or Kd yourself ends a probe without a revert, as with advice.
- **Abandoned probes are put back:** switching **Apply PID advice automatically** or all learning features off, switching **Flow from the integration** on or off, or following another room writes the old value back, in the PID the probe was made in.

A confirmed optimum counts towards [proven](#when-a-feature-is-proven) the same way as a change that helped.

Every change (applied, probed, kept, reverted, dropped, inconclusive, failed) is a `pid_changed` [learning event](#live-sensors-and-events). The PID advice sensor's `mode` attribute says `auto` or `observe`, and its `check` attribute the check or probe in progress.

Turning it on doesn't change any other feature: they stay observe only.

### PID advice with Flow from the integration

With [Flow from the integration](thermostat.md#flow-from-the-integration-a-pid-per-room) on, every room runs its own PID in the integration and the advice works on those gains instead of the firmware's. **PID Kp, PID Ki, PID Kd** on this page are not needed and not read.

- **Which gains:** the ones the room actually runs on: its own Kp, Ki or Kd from Edit room, or else the system's. The advice and the automatic changes follow the room to follow; [advice per room](#advice-per-room) judges every other room on its own gains, observe only.
- **Where a change goes:** Apply PID advice automatically writes the new value where the followed room's value comes from: the room's own setting when it has one, otherwise the system setting (which every room without its own value shares). The value shows in the form at once; the integration doesn't reload for it.
- **Limits:** the gains are in °C of flow, so the limits are the ones above times 100: Kp 30 to 150, Ki 0.05 to 1, Kd 0 to 200000, whatever the flow limit. Steps are rounded to 0.5 for Kp, 0.001 for Ki.
- **A history of its own:** warm-ups with Flow from the integration on are stored as schema 4 and only compared with each other. Turning it on starts the PID advice, its checks and the [heating curve data](#heating-curve-data) over, the same as a new schema; turning it off goes back to the firmware's history.

## Live sensors and events

Since v2.2.0 ([#119](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/119)) there is no 21:00 report. Each part of it is a sensor that updates when its data changes, and what used to be a line about a change is an event.

| Sensor | State | Attributes | Updated |
|---|---|---|---|
| `sensor.<system>_warm_up` | Idle, Warming up, or On target, watching the overshoot | `room`, `start`, `start_temperature`, `target`, `reason` | when a warm-up starts, reaches target and ends |
| `sensor.<system>_learning_progress` | Features proven (of 3) | `features`, and per feature (`gas`, `night`, `pid`): `proven` and `text` | after every warm-up, night, at 21:00 |
| `sensor.<system>_heat_up_model` | Outdoor bands with a fitted model, all rooms | `rooms` (model and errors per band), `text` | after every warm-up |
| `sensor.<system>_hold_profile` | Top-ups recorded, all rooms | `rooms` (coast per time of day), `text` | after every warm-up or top-up |
| `sensor.<system>_heating_curve_learned` | Outdoor bands with a learned steady flow | `room`, `limit`, `bands`, `text`, `flow_at_limit` | after every warm-up or top-up |
| `sensor.<system>_boiler_minimum_power` | kW | `source`, `burner_minutes`, `member_id`, `max_capacity`, `min_modulation`, `text`, `identity` | after every warm-up |

The night prediction sensor also has `last_error` and `last_night`: how far off the last prediction was. The PID advice sensor has `check`. Each `text` attribute is the line the report used to show, for a Markdown card.

**Events.** `event.<system>_learning_events` fires when something happens:

| Event type | When | Data |
|---|---|---|
| `warm_up_finished` | a warm-up or top-up ended | `room`, `start`, `valid`, `invalid_reasons`, `overshoot`, `rise_min`, `text` |
| `pid_changed` | [Apply PID advice automatically](#applying-the-advice-automatically) applied, kept, reverted or probed a value | `text` |
| `boiler_settings_changed` | the maximum flow temperature or hot water setpoint changed | `before`, `after`, `text` |
| `feature_proven`, `feature_needs_more_data` | a feature became [proven](#when-a-feature-is-proven), or needs more data again | `feature`, `text` |
| `file_moved_aside` | an unreadable learning file was moved aside | `file`, `text` |

To get a notification, trigger an automation on it (for a system called "Heating"):

```yaml
triggers:
  - trigger: state
    entity_id: event.heating_learning_events
    not_from: unavailable
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.attributes.event_type != 'warm_up_finished' }}"
actions:
  - action: persistent_notification.create
    data:
      title: Heating learning
      message: "{{ trigger.to_state.attributes.text }}"
```

**History.** The service `cloudless_multiroom_thermostat.get_learning_history` returns the records of one learning file (`kind`: `warm_ups`, `nights`, `heat_up`, `hold`, `heating_curve` or `gas_days`) from the last `days` (default 14, 0 for everything), without the minute samples. It is for the Cloudless Thermostat Card and scripts; nothing leaves Home Assistant. The card's [Learning view](card.md#learning) shows these sensors and the warm-ups of the last 14 days.

**21:00.** The night model still predicts at 21:00, because it measures the evening drop from then. If the weather forecast is unavailable, it tries again at 22:00 and 23:00, predicting as of 21:00. A restart in between cancels the retries.

**A switch point during a warm-up** makes the warm-up invalid with reason `schedule_changed` (a change by hand stays `target_changed`), so you can tell the schedule's doing from your own.

## Heat-up model per room

**Question it answers:** how does each room respond to heat? After how many minutes does it start to rise (dead time), how fast does it then rise (time constant), and how much warmer does it get per degree of flow (gain)? ([#152](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/152), step 2 of [#135](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/135).)

Every warm-up keeps its minute samples. From them each warm-up gets a fit of a first order plus dead time model: the room's rise against the [requested flow](#requested-flow-temperature) (the flow water temperature when the request isn't known). Hot water minutes count as no heat; an open window or a target change ends the data. It needs 20 minutes and a rise of 0.3 °C.

**Predicted against real:** once a room has 5 fitted warm-ups in an outdoor band, the median of its last 7 is its model in that band. Every next warm-up there is first predicted with that model, using the flow it really got, and then compared: did the room reach its target when the model said? The evening report shows it per room and band, for example:

```
- Heat-up model per room: Living Room (0 to 8 °C: dead time 12 min, time constant 95 min, gain 0.081, reaches target within 9 min of the prediction (6 predicted); 8 to 15 °C: 3 of 5 warm-ups fitted)
```

The same is in the `rooms` attribute of `sensor.<system>_heat_up_model`; the records are in `heatup.jsonl`.

**What it is for:** calculating PID gains per room and per forecast instead of finding them by trial and error. That isn't built yet ([#135](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/135)): for now the model learns, checks itself and tells [comfort times](schedules.md#comfort-times-warm-by) when to start.

**Sensor resolution matters:** a room sensor in steps of 0.1 °C makes the time constant come out too low (fewer than 1 in 10 minutes shows a change). Sensors with 0.01 °C steps, such as reflashed LYWSD03MMC, fit well.

**Why still learning:** a first model, observe only.

## Hold profile: coast after top-ups

**Question it answers:** once the room is warm, how far does it keep rising after a reheat? ([#163](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/163).)

During the day the burner reheats a warm room in short top-ups. The flame stops when the room is back at target, but the water in the radiators still carries heat, so the room keeps rising after the burner is off. That rise is the **coast**. In the house this was built in it is most of a top-up's overshoot (about 0.3 °C in the morning, up to 0.8 °C late in the afternoon), and it happens after the burner stopped, so PID values can't reach it.

Each top-up with kept minute samples gets a record: the coast (room peak after the flame stopped minus the room when it stopped), the room against target when the flame stopped, the dip before the reheat, the burn length, the highest requested flow and the hour. The coast ends where the burner starts heating again (short cycling before the room cools counts as one burn). A target change or an open window ends the data; it needs 10 minutes after the flame stops (fewer when the room had already fallen before the relight), and a burn with more than 2 minutes of hot water is left out. The kept samples from before this release are measured too.

**Predicted against real:** the coast is modelled per room, time of day (before 10:00, 10:00 to 13:00, 13:00 to 15:00, after 15:00) and outdoor band. Once a cell has 5 coasts, the median of its last 9 is its model; until then the time of day block over all bands stands in, once it has 5. Every next top-up is first predicted and then compared. The evening report shows it per room and time of day, for example:

```
- Coast after top-ups (rise after the burner stops): Living Room, 38 top-ups: before 10:00 0.25 °C (10), predicted within 0.05; 10:00 to 13:00 0.39 °C (14), predicted within 0.15; 13:00 to 15:00 0.33 °C (9), predicted within 0.13; after 15:00 0.77 °C (5)
```

The same is in the `rooms` attribute of `sensor.<system>_hold_profile`; the records are in `hold.jsonl`.

**What it is for:** stopping a top-up early by the predicted coast, so the room lands on target instead of above it. See the next section.

**Why still learning:** a first model. It only acts when you switch on the early stop below, and then only where it has proven itself.

### Stopping top-ups early

With **Stop top-ups early by the predicted coast** on (off by default, on the learning features page), a top-up ends below the target and the coast does the rest ([#164](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/164)):

- **Only where the model has proven itself:** the room's time of day block has at least 5 predicted top-ups (15 after 15:00, where the coast is largest and its prediction still moves), with a median error within 0.15 °C. Until then nothing changes, also with the option on.
- **How much:** half the predicted coast to start with, at most 0.3 °C, rounded to 0.1. A predicted coast of 0.4 °C stops 0.2 °C below the target. On the living room's data from December this took about a third off the overshoot and practically never ended below the target.
- **One step at a time:** after 3 early-stopped top-ups in a row that still reached the target, the share goes up by 0.1, up to the whole predicted coast. A top-up that ends below the target steps it back by 0.1, never under half. The share per room is kept in `early_stop.json`.
- **When:** only on a top-up (the room started less than 0.5 °C below its target), never on a warm-up. The reheat starts on the room's own target; once the burner has run and the room is within the stop of its target, the heat source gets the lower target until the coast is done: the room reaches its target, or falls 0.1 °C from its highest point short of it. From then on the heat source has the room's own target again, so the next reheat is not held back. It is planned once per top-up, at its start.
- **What changes:** only the target the heat source gets (and the room's demand for Flow from the integration or a switch heat source). The room, its TRVs and the card keep the room's target. Its **Why this target** shows `early_stop` while it is in use, and each minute sample keeps the stop in `early_stop`.
- **Needs:** the burner flame (the coast is measured from when it stops). The outdoor temperature makes the model per band; without it the time of day block is used.

The coast keeps being measured and predicted with the early stop on, so the model keeps checking itself. A lower flow limit for reheats, which would also mean less coast, is left out: the flow limit stays yours to set.

## Cost per warm-up and per day

**Question it answers:** what did the heating cost? Kept now so v2 starts with a cost history ([#109](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/109)). Needs the [gas price sensors](#gas-price-tomorrow-before-0600--after-0600) and a gas meter.

- **Prices:** the price sensors as they were at 21:00 the evening before, when they give the coming day's prices (the night prediction reads them at the same moment). Before 06:00 the first price applies, from 06:00 the second. They are read from Home Assistant's history, so a day or warm-up that is processed more than about 10 days later (the recorder's default) gets no cost.
- **Per warm-up:** `gas_price` (at its start) and `cost` (its gas use times that price), in the `warm_up_finished` event text ("gas 0.8 m3 cost 1.12") and as attributes of the last warm-up overshoot sensor. The gas comes from the meter at the start and end of the warm-up, so with a meter that reports every few minutes it is an estimate.
- **Per day:** `gas_price_before6`, `gas_price_after6` and `cost` in `gas_days.jsonl`: each hour's gas at the price of that hour. Stored with the [hot water split](#burner-flame-hot-water-active-central-heating-active), so it needs those three sensors too.

The amount is in the unit of the price sensors (for example euro). A fixed price contract works too: point both fields at the same sensor (a template sensor with your price).

**Why still learning:** data collection only.

## Low-load detection

**Question it answers:** is the boiler short-cycling because the room needs less heat than its smallest flame? ([#103](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/103), phase 1 of [#80](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/80)). Then every burn heats the water faster than the radiators give it off, the flow overshoots, the boiler stops itself and waits its anti-cycle time. No PID value prevents that. Example from the reference house: a bedroom of about 2.5 kW on a boiler with a 6.1 kW minimum, burns of 3 minutes, off for 5, about 6.5 starts an hour.

Each warm-up stores:

| Field | Meaning |
|---|---|
| `burn_avg_min`, `burn_min_min` | average and shortest burn for heating, in minutes |
| `off_avg_min`, `off_min_min` | average and shortest pause between two burns |
| `burns_end_hot` | burns that ended with the flow more than 1 °C above the [requested flow](#requested-flow-temperature) (without it: at the flow limit) |
| `low_load` | more than 6 starts an hour, and at least half of the burns ended hot. Empty without flow data |

Samples are one a minute, so burns and pauses are rounded to whole minutes. Burns with hot water, and burns cut off at the start or end of the warm-up, are left out.

**What it changes:** a low-load warm-up never gets the verdict "swinging or short-cycling", so the advice never lowers Kp for it and **Apply PID advice automatically** never acts on it. Overshoot and a slow rise still count. The `warm_up_finished` event text marks it: "low load: 6.5 starts/h, burns 3.4 min, off 5.1 min (not a PID problem)".

**Boiler minimum power:** measured from low-load warm-ups without hot water, where the boiler burns at its minimum: gas used over burner minutes, converted with the calorific value of Dutch gas (9.77 kWh/m³). It needs a gas meter and 60 burner minutes in low-load warm-ups; until then `sensor.<system>_boiler_minimum_power` has source "measuring". A gas meter that reports every few minutes makes this an estimate. The [setting](#boiler-minimum-power) replaces it, and so does what the boiler reports ([maximum capacity and minimum modulation](#boiler-member-id-boiler-maximum-capacity-boiler-minimum-modulation)): setting first, then the boiler, then measured. 

**Why still learning:** observe only; nothing changes in the heating.

## Condensing share

**Question it answers:** how much of the burner time was the boiler condensing? A condensing boiler gets up to about 10% more heat out of the same gas when the return water is below about 55 °C, because the water vapour in its exhaust then condenses on the heat exchanger ([#105](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/105)).

Each warm-up stores the share of minutes the burner heated (not hot water) with the return below 55 °C (`condensing_pct`). The last warm-up overshoot sensor shows it per warm-up ("condensing 74%"), the last warm-up overshoot sensor has it as an attribute, and `sensor.<system>_last_warm_up_condensing_share` keeps it in the [long-term statistics](#long-term-statistics).

Together with the [heating curve data](#heating-curve-data) it lets a lower flow limit be judged on gas, not only on comfort: a lower limit usually raises the share. Needs the [return water temperature](#flow-water-temperature-return-water-temperature).

**Why still learning:** data collection only; 55 °C is a rule of thumb, the real dew point depends on the boiler and the gas.

## Heating curve data

**Question it answers:** which flow limit does this house need at which outdoor temperature? That is the start of a heating curve: Home Assistant lowering the flow limit on mild days and raising it in a frost ([#75](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/75)). This release only collects the data; nothing changes the limit.

Two things have to be known first ([#104](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/104)):

1. **Does the flow stay at the limit?** Each warm-up stores the minutes the real flow ran more than 2 °C above the flow limit (`flow_above_limit_min`), its average while the burner heated (`water_avg`), and, with the [requested flow temperature](#requested-flow-temperature) set, the same for the request. A request above the limit means the thermostat asks for too much; a request at the limit with the real flow above it means the boiler overshoots its own setpoint, which happens when its smallest flame is more than the radiators can take. Minutes with hot water are left out.
2. **Warm-ups at one fixed limit across the weather.** Keep the flow limit the same for a while and let the cold and mild mornings come.

The sensor's `text` attribute has a line for it, for example:

```
Heating curve data at flow limit 40 °C: 14 warm-ups (outdoor below 0: 2, 0 to 8: 10, 8 to 15: 2, above 15: 0 °C). Flow more than 2 °C above the limit in 3 of 14 (highest 49 °C); requested flow above the limit in 0 of 14
```

It counts warm-ups (not top-ups) of every room that weren't disturbed, at the limit of the latest warm-up. Change the limit and the count starts again, as warm-ups at another limit aren't comparable. Change one thing at a time.

**Why still learning:** data collection only.

## Heating curve learned

**Question it answers:** which flow limit does this house need per outdoor band? Learned from daily use, without a calibration run, so the heating curve ([#75](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/75)) starts from measured values ([#167](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/167)). Uses the room to follow.

**Hold flow.** Once the room is warm, the burner reheats it in short top-ups. Two top-ups in a row are a hold interval: the burner minutes of the first (hot water minutes left out) over the time until the second starts is the share of time the house needed the burner to stay on target. The radiators do not go cold when the burner stops: the water in them cools toward the room with a time constant of 25 minutes (a default, the same for every house), so they keep heating for the rest of the interval. The **hold flow** is the steady water temperature that gives the room as much heat as the burn plus that cooling, whichever flow limit was set when it was measured. It is an estimate, and never lower than the plain duty share (burning 10% of the time with 40 °C water in a 20 °C room would be 22 °C; with the cooling, a 60 minute interval with a 6 minute burn gives about 29 °C). The boiler's own flow sensor can't show this: while the pump is idle it reads stale boiler water. The water temperature at the burn is taken when the burner stops, else the warm-up's peak, else the flow limit. Records from before v2.5.1 are recalculated once with the same rule.

Left out: intervals shorter than 10 minutes or longer than 3 hours, a target change in between, a burn with hot water, and low-load episodes (the boiler can't burn less than its smallest flame, so the burn time overstates what the house needed; see [Low-load detection](#low-load-detection)).

**Predicted against real:** once a band has 5 hold flows, the median of its last 9 is its model, and every next one is first predicted and then compared.

**Suggested limit.** Per band with 5 hold flows: the upper quartile of the last 18 hold flows plus 5 °C headroom for warm-ups, rounded up to the flow limit number's step (0.5 °C, inside 25 to 80 °C). The upper quartile keeps sunny hours, which need less, from pulling it down. When warm-ups at the current limit ask on average 90% of it or more, they already use it in full: then the suggestion is never below the current limit, as a lower one would make them slower.

The sensor's `text` attribute has a line for it, for example:

```
- Heating curve (learned, never applied): Living Room, now 40 °C. Outdoor 0 to 8 °C: holds at 26.5 °C (31), predicted within 1.2, warm-ups ask 72% of the limit (9), suggested limit 33 °C; 8 to 15 °C: holds at 24 °C (12), predicted within 0.9, warm-ups ask 55% of the limit (3), suggested limit 30.5 °C
```

The same is in `sensor.<system>_heating_curve_learned`; the records are in `curve.jsonl`. It sits next to [Heating curve data](#heating-curve-data), which checks that the flow stays at the limit.

**Known limits:** treating radiator output as proportional to the water's temperature above the room is a simplification (radiators give off a bit more when hotter, fan convectors are closer to it). The 5 °C headroom is a first guess, to be checked against warm-ups once a limit is applied. Sun on holds lowers the burner time; only the upper quartile guards against that.

**What it is for:** the values the [heating curve](#heating-curve-applied) uses for a band you leave empty. On its own it only learns and checks itself.

**Why still learning:** a first model, observe only.

## Heating curve applied

**What it does:** with **Heating curve: flow limit per outdoor band** on (learning features page, off by default), the **Boiler maximum flow temperature** follows the outdoor temperature in fixed steps, one value per outdoor band (below 0, 0 to 8, 8 to 15, above 15 °C) ([#75](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/75)). Cooler water on mild days, more when it freezes.

- **Which value:** the one you set for the band on the same page, or else the [learned limit](#heating-curve-learned) for it.
- **In doubt, warm** ([#563](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/563)): a learned limit is never lower in a colder band than the value of a warmer one. A band with neither goes back to the limit from before the curve, or to the highest known value if that is higher. When a warm-up of 2 hours or more doesn't reach its target, a learned limit that low is not used for 7 days, for that band and the colder ones. The values you set yourself are always used as they are.
- **Switching it off** puts the limit from before the curve back, unless you changed the limit by hand since. A limit you set by hand while the curve is on counts as the new limit from before, until the curve changes it again.
- **Which outdoor temperature:** the mean of the last 3 hours, so a passing shower or a sunny hour doesn't move it, and a temperature near a band edge doesn't make it flip.
- **When:** checked every minute, changed only between episodes: never during a warm-up or a top-up. While the limit entity is unavailable nothing is sent, and a boiler that rounds the value by less than 1 °C is not sent it again.
- **Needs:** the outdoor temperature, and a Boiler maximum flow temperature that is a `number` or `input_number` (with [`thermostat.yaml`](thermostat.md) the *Central heating max flow temperature* number). A sensor there is read, never written.

`sensor.<system>_heating_curve_flow_limit` (only with the option on) shows the limit the curve wants now, with `outdoor_mean`, `band`, `source` (`set`, `learned` or `fallback`), `status` (`changed`, `at_value`, `waiting_for_episode`, `no_outdoor_temperature`, `no_value_for_band`, `flow_limit_not_writable`, `flow_limit_unavailable`, `write_failed`), the `flow_limit` now, the `last_change` and the `learned` limits per band.

**The PID and the limit.** With `thermostat.yaml` the PID output is a share of the flow limit, so a lower limit also makes the PID respond more gently. The PID advice already keeps warm-ups apart per outdoor band and flow limit, and with the curve on those are the same groups, so advice and [Apply PID advice automatically](#applying-the-advice-automatically) only compare warm-ups at the same limit. The PID values themselves are not rescaled when the limit changes: with the PID per room ([#82](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/82)) the integration works out the flow in degrees itself, and that coupling goes away.

**Why still learning:** it acts, but its values come from a first model; judge it on gas per degree-day and flame starts per hour, not on condensing alone.

## Long-term statistics

Home Assistant keeps the history of a sensor's state for about 10 days, and keeps long-term statistics (hourly averages, forever) only for numeric sensors with a state class. It keeps neither for attributes. So the numbers worth following over a season also have a sensor of their own. They are diagnostic entities: on the device page, not on an auto-generated dashboard. Statistics start the day the sensor exists, so there is no history from before.

| Sensor | Unit | Same value as | Updated |
|---|---|---|---|
| `sensor.<system>_last_warm_up_rise_time` | min | `rise_min` of the last warm-up overshoot | after each warm-up or top-up |
| `sensor.<system>_last_warm_up_undershoot` | °C | `undershoot` of the last warm-up overshoot | after each warm-up or top-up |
| `sensor.<system>_last_warm_up_flame_starts` | | `flame_starts` of the last warm-up overshoot | after each warm-up or top-up |
| `sensor.<system>_last_warm_up_condensing_share` | % | `condensing_pct` of the last warm-up overshoot: [condensing share](#condensing-share) | after each warm-up or top-up |
| `sensor.<system>_predicted_warm_up_time` | min | `warmup_min` of the night prediction | at 21:00 |
| `sensor.<system>_night_cooling_time_constant` | h | `tau_h` of the night prediction: how slowly the room cools, higher is better insulated | at 21:00 |
| `sensor.<system>_evening_drop` | °C | `evening_drop` of the night prediction | at 21:00 |
| `sensor.<system>_gas_per_degree_day_28_days` | m³/°Cd | `per_dd_28` of gas per degree-day | when the gas summary is made |
| `sensor.<system>_hot_water_gas_rate` | m³/min | `hot_water_rate` of gas per degree-day | when the gas summary is made |
| `sensor.<system>_base_gas_use_per_day` | m³ | `base_per_day` of gas per degree-day | when the gas summary is made |

The attributes stay where they are. Use a statistics graph card to see a trend, for example the 28 day gas per degree-day over a winter.

## Data and privacy

Everything stays on your Home Assistant. Files are stored in `config/cloudless_multiroom_thermostat/<entry id>/`:

- `episodes.jsonl`, `nights.jsonl`, `gas_days.jsonl`, `heatup.jsonl`, `hold.jsonl`, `curve.jsonl`: append-only, one JSON record per line.
- `samples/<YYYY-MM>/<start>.json.gz`: the minute samples of each episode (warm-ups and top-ups, every room), gzipped, one file per episode. `episodes.jsonl` only keeps a summary of each, and Home Assistant keeps raw history for about 10 days, so these are what a future model of how each room heats up learns from ([#135](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/135)). Each sample also holds every room's temperature and target (`rooms`). Expect a few MB a year.
- `state.json`, `night_state.json`, `episode_state.json`, `live.json`: small state files (`episode_state.json` holds the warm-up episode in progress, `live.json` what the next learning progress check compares against for events). `report.json` from before v2.2.0 is removed.

The records, minute samples and exports are never removed automatically, so the folder keeps growing. You can delete old files in `samples/` and `export/` yourself; without its samples, an old warm-up can't be used by features that read them.

### Export your learning data

The learning features are tuned on one house. To help them fit other houses you can share your data, if you want to ([#238](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/238)). Nothing is ever sent anywhere: the action `cloudless_multiroom_thermostat.export_learning_data` only writes a file on your Home Assistant, in `config/cloudless_multiroom_thermostat/export/`, with a README next to it that says what is in it.

- **What is in it:** the records of the learning files (warm-ups, nights, heat-up model, hold profile, heating curve, gas days) and the minute samples of each warm-up and top-up from the last `days` (default 14), and the settings that shape them: heat source type, number of rooms, which rooms drive the heat source, the flow limit, the PID values and whether the advice is applied.
- **What is taken out:** rooms are `room_1`, `room_2`; no room names, areas or entity IDs; every time is the day since the start of the export with the weekday and local time (`d3 Thu 06:30`); no gas prices or costs; nothing about how many people were home or which days nobody was. The export stops without writing anything if a room name or entity ID would still be in it.
- **What you can add:** `house_type`, `build_year`, `radiators` and `boiler`, all optional.

The **Export learning data** button on the heating system device does the same for the last 14 days in one click. Both show a notification with a link to download the file and a link to a prefilled new issue; the action also returns the file's path and how many records it holds. Open the file (it is plain JSON) before you share it, in a new Learning data issue.

**How to share it, step by step:** [Share your learning data](share-learning-data.md).

Switching the features off stops all sampling; the files and your entity choices are kept, so switching back on continues where it left off. Delete the folder to start over.
