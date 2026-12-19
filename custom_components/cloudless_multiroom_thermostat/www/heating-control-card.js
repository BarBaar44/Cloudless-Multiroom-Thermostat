/*
 * Cloudless Thermostat Card
 * One Lovelace card for every room of Cloudless Multiroom Thermostat and the
 * boiler behind them. Ships with the integration, which serves this file and
 * registers it as a dashboard resource:
 * https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat
 *
 * Header: the room the boiler is heating for (the winner), its current and
 * target temperature, what the boiler is doing, schedule and pressure notes.
 * Rows: one per room climate, each with room temperature, target with - and
 * +, Heat/Off, and its role (heating, heating along, waiting, reached, off,
 * paused).
 *
 * What it reads from that backend:
 *  - The room climates of the Cloudless Multiroom Thermostat integration:
 *    the single source of truth per room, the card only ever writes here.
 *    Their attributes say which room is the winner (is_winner), each room's
 *    role (role: winner, passenger, calls_for_heat, waiting, reached,
 *    paused, off), why a room is paused (paused_reason: window, away,
 *    manual) and why it has its target (decision: reason, params). A waiting room is below target but does not drive the heat
 *    source: it only heats along while another room drives, so it is never
 *    shown as demand.
 *  - binary_sensor.main_thermostat_central_heating_active / ..._domestic_hot_
 *    water_active: the mode the boiler is in. CH active alone does not mean
 *    the burner fires: it can just be pumping water that is already warm.
 *  - binary_sensor.diyless_thermostat_flame_on: whether the burner fires.
 *    Heating = CH active + flame, Pumping = CH active without flame.
 *    Without a flame entity, CH active counts as heating.
 *  - sensor.thermostat_relative_modulation_level: burner load while it fires.
 *  - When the boiler entity is unavailable or unknown the ESPHome thermostat
 *    is offline: the header says so instead of guessing "idle". The rows keep
 *    working, the virtual thermostats live in HA itself.
 *  - switch.main_thermostat_central_heating_enabled: owned by the Heating
 *    Schedule. The card reports it, never touches it.
 *  - sensor.thermostat_water_pressure_in_ch_circuit: low and high pressure
 *    warnings (the safety valve opens at 3 bar).
 *  - water_flow (optional, e.g. sensor.watermeterkit_water_meter_kit_current_
 *    usage): L/min, 0 when no water flows. Shown only while it is above 0.
 *    "Hot water at 6.2 L/min" during a hot water run, else "Cold water at
 *    4.0 L/min". With no winning room it replaces the status line, else it
 *    is a small line under the room's temperatures.
 *  - binary_sensor.main_thermostat_fault_indication: OpenTherm fault flag.
 *    When on, the whole card turns red and a banner says so first. OpenTherm
 *    sends only this one bit, not the code on the boiler display, so the
 *    card does not try to interpret it.
 *
 * Boiler view (#317): the boiler entities above plus flow_temp, return_temp and flow_setpoint over
 *  history_hours, from the recorder (history/history_during_period), with each room's role over the same
 *  period from the room climates' history. Read only.
 *
 * Schedules (the integration runs them; the card shows and edits):
 *  - Each row gets a schedule line and a today strip from the room's
 *    attributes schedule_state, schedule (the week), next_change, override,
 *    sun_assist and presets (names and colours). A room without a schedule is
 *    hatched, holds the temperature without schedule and offers only Make
 *    schedule and Scheduling off.
 *  - Tapping the target opens "Keep this until" (next schedule change, 1 hour,
 *    3 hours, until I change it, keep when everyone is away): set_override.
 *    The - and + buttons set the target until the next schedule change.
 *  - Header pills: Schedule / Suspended (suspend_schedules, resume_schedules)
 *    and Guest mode (the integration's guest switch, set_guest_mode).
 *
 * Setpoint taps are batched per room: the new target shows at once and one
 * climate.set_temperature goes out 0.8 s after the last tap.
 *
 * Originally https://github.com/BarBaar44/Heating-Control-Card  (MIT)
 */

const VERSION = "2.3.2";

const INTEGRATION = "cloudless_multiroom_thermostat";
// The integration's learning entities (translation key: what the Learning view calls it).
const LEARN_KEYS = {
  learn_progress: "progress",
  learn_warm_up: "warm_up",
  learn_recommendation: "advice",
  learn_night_prediction: "night",
  learn_heat_up_model: "heatup",
  learn_hold_profile: "hold",
  learn_heating_curve: "curve",
  learn_boiler_min_power: "minpower",
  learning: "events",
};
const LEARN_FEATURES = [
  ["gas", "Gas per degree-day"],
  ["night", "Night cooldown model"],
  ["pid", "PID advice"],
];
// Why a warm-up isn't used for the advice (invalid_reasons), in words
const SKIP_TEXT = {
  too_short: "too short",
  other_room: "not the room to follow",
  winner_changed: "another room took over",
  target_changed: "target changed by hand",
  schedule_changed: "schedule changed",
  garden_doors: "window open",
  hot_water: "long hot water run",
  target_not_reached: "target not reached",
  max_ch_changed: "flow limit changed",
  heating_stopped: "heating stopped",
};
// Causes first, consequences (too short, target not reached) last: the first is shown as the main reason
const SKIP_ORDER = [
  "heating_stopped",
  "target_changed",
  "schedule_changed",
  "winner_changed",
  "garden_doors",
  "hot_water",
  "max_ch_changed",
  "other_room",
  "target_not_reached",
  "too_short",
];
const HISTORY_DAYS = 14;
/** Why a warm-up isn't used: the main reason, the rest behind a tap (#371). */
const skipDetail = (reasons) => {
  const rank = (x) => {
    const i = SKIP_ORDER.indexOf(x);
    return i < 0 ? SKIP_ORDER.length : i;
  };
  const texts = [...reasons].sort((a, b) => rank(a) - rank(b)).map((x) => SKIP_TEXT[x] || String(x).replace(/_/g, " "));
  if (texts.length < 2) return `<small>${esc(`Not used: ${texts[0] || "unknown"}`)}</small>`;
  const main = `Not used: ${texts[0]} and ${texts.length - 1} more`;
  return `<details class="why"><summary><small>${esc(main)}</small></summary><small>${esc(texts.join(", "))}</small></details>`;
};
const TABS = [
  ["rooms", "Rooms"],
  ["shadow", "Shadow"],
  ["today", "Today"],
  ["week", "Week"],
  ["learning", "Learning"],
  ["boiler", "Boiler"],
];
const HISTORY_ROWS = 12;
// Shadow report flags (#282).
const SHADOW_FLAGS = {
  closed_valves: "heating on while every valve was closed",
  nobody_home: "heating on with nobody home",
};

// Room roles the integration sets (attribute `role`).
const ROLES = ["winner", "passenger", "calls_for_heat", "waiting", "reached", "paused", "off"];

const DEFAULTS = {
  title: "Heating",
  // null: every room climate of the integration, sorted by name.
  thermostats: null,
  boiler: "binary_sensor.main_thermostat_central_heating_active",
  hot_water: "binary_sensor.main_thermostat_domestic_hot_water_active",
  flame: "binary_sensor.diyless_thermostat_flame_on",
  modulation: "sensor.thermostat_relative_modulation_level",
  ch_enabled: "switch.main_thermostat_central_heating_enabled",
  pressure: "sensor.thermostat_water_pressure_in_ch_circuit",
  pressure_min: 1.4,
  pressure_max: 2.7,
  fault: "binary_sensor.main_thermostat_fault_indication",
  // Optional water meter in L/min; null hides the flow entirely.
  water_flow: null,
  // Boiler view: flow and return water temperature, and how many hours back (0 or null: no Boiler view).
  flow_temp: "sensor.thermostat_water_temperature",
  return_temp: "sensor.thermostat_return_water_temperature",
  // What the flow was asked to be, e.g. the integration's flow setpoint (Flow from the integration).
  flow_setpoint: "number.thermostat_central_heating_flow_setpoint",
  history_hours: 24,
  step: null,
  on_mode: null,
  show_off: true,
  // Any CSS color ("#ff9800", "orange", "var(--orange-color)") or [r, g, b].
  // Unset keys keep the defaults in COLORS.
  colors: null,
};

// Boiler view options the integration fills in when the card config leaves them out (#343).
const BOILER_FROM_INTEGRATION = ["flow_temp", "return_temp", "flow_setpoint"];

// colors key -> CSS variable and default.
const COLORS = {
  heating: ["--hc-fire", "#ff5722"],
  hot_water: ["--hc-dhw", "var(--amber-color, #ffb300)"],
  pumping: ["--hc-pump", "var(--disabled-color, #9e9e9e)"],
  idle: ["--hc-idle", "var(--disabled-color, #9e9e9e)"],
  offline: ["--hc-offline", "var(--disabled-color, #9e9e9e)"],
  fault: ["--hc-err", "var(--error-color, #db4437)"],
  warning: ["--hc-warn", "var(--error-color, #db4437)"],
  room: ["--hc-heat", "var(--state-climate-heat-color, #ff8100)"],
  water: ["--hc-water", "var(--light-blue-color, #03a9f4)"],
  // Primary buttons, selection and focus in the card and its dialogs
  accent: ["--hc-accent", "#ff8100"],
  // Changes by hand that expire, on rows and the today strip
  override: ["--hc-override", "#ffb26b"],
};

// Labels of the Colors section of the card settings. Its keys overlap with the
// entity fields there (hot_water, fault), so they have their own map and travel
// on the schema item.
const COLOR_LABELS = {
  heating: "Heating",
  hot_water: "Hot water",
  pumping: "Pumping",
  idle: "Idle",
  offline: "Offline",
  fault: "Fault",
  warning: "Pressure warning",
  room: "Rooms in heat",
  water: "Water flow",
  accent: "Accent (buttons, selection)",
  override: "Change by hand",
};

// Preset colours when a preset has none of its own (set in the presets dialog).
const PRESET_COLORS = { eco: "#2f8f83", warm: "#ff8100", off: "#3d3d3d" };
const PALETTE = ["#9b8bd6", "#5c9ded", "#d6a23a", "#c76fa8", "#6fbf73", "#e07a5f", "#8d99ae", "#4db6ac"];
const SUN = "#f5c242";

const cssColor = (v) => {
  if (Array.isArray(v) && v.length === 3 && v.every((n) => num(n) !== null)) return `rgb(${v.map(Number).join(",")})`;
  return typeof v === "string" && v.trim() ? v.trim() : null;
};

const BAD = ["unknown", "unavailable", "none", ""];
const num = (v) => (v === undefined || v === null || v === "" || isNaN(Number(v)) ? null : Number(v));
const fmt = (v, d = 1) => (num(v) === null ? "--" : Number(v).toFixed(d));
const esc = (s) => String(s).replace(/[&<>"']/g, (ch) => `&#${ch.charCodeAt(0)};`);
const pad = (n) => String(n).padStart(2, "0");
// Local wall time of an ISO time from the integration, e.g. 17:00
const hhmm = (iso) => {
  const d = iso ? new Date(iso) : null;
  return d && !isNaN(d.getTime()) ? `${pad(d.getHours())}:${pad(d.getMinutes())}` : "";
};
const minutes = (t) => {
  const [h, m] = String(t).split(":").map(Number);
  return h * 60 + m;
};
// A typed temperature: comma or point, with or without °
const typedTemp = (text) => num(String(text).replace(",", ".").replace(/[°\s]/g, ""));

// Tap steps once; hold repeats, speeding up the longer it is held
function holdRepeat(btn, step) {
  if (!btn) return;
  let timer = null;
  let n = 0;
  const stop = () => {
    if (timer === null) return;
    clearTimeout(timer);
    timer = null;
    window.removeEventListener("pointerup", stop);
    window.removeEventListener("pointercancel", stop);
  };
  const tick = () => {
    if (btn.disabled) return stop();
    step();
    n++;
    timer = setTimeout(tick, n < 8 ? 150 : n < 24 ? 80 : 40);
  };
  btn.addEventListener("pointerdown", (ev) => {
    if ((ev.button !== undefined && ev.button !== 0) || btn.disabled) return;
    ev.preventDefault();
    stop();
    n = 0;
    step();
    timer = setTimeout(tick, 450);
    window.addEventListener("pointerup", stop);
    window.addEventListener("pointercancel", stop);
  });
  btn.addEventListener("contextmenu", (ev) => ev.preventDefault());
  // Keyboard (Enter, Space) and scripted clicks have no pointer
  btn.addEventListener("click", (ev) => {
    if (ev.detail === 0) step();
  });
}

// Presets of a room: id -> { name, color, temperature } (attribute presets).
function presetMap(a) {
  const out = { off: { name: "Off", color: PRESET_COLORS.off, temperature: null } };
  (a.presets || []).forEach((p, i) => {
    out[p.id] = {
      name: p.name,
      color: p.color || PRESET_COLORS[p.id] || PALETTE[(i - 2 + PALETTE.length) % PALETTE.length],
      temperature: p.temperature,
    };
  });
  return out;
}

// A room with Drives the heat source off: its schedule only sets what it heats along to
const ALONG_TEXT =
  "Heats along only: never starts the boiler. The schedule sets what it heats to while another room heats.";

const DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const MAX_POINTS = 12; // switch points per day, as the integration allows
const SNAP = 15;
const hm = (m) => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;
const snap = (m) => Math.round(m / SNAP) * SNAP;

// The preset in force at the start of `day`: the last point of an earlier day.
function carriedPreset(week, day) {
  for (let back = 1; back <= 7; back++) {
    const pts = (week && week[(day - back + 7) % 7]) || [];
    if (pts.length && pts[pts.length - 1].preset) return pts[pts.length - 1].preset;
  }
  return null;
}

// One day's switch points -> blocks [start, end, preset, by] in minutes, the
// point in force at midnight carried over from earlier days. `by` is set
// for a "warm by" switch point (a comfort time): the room is warm by then.
function dayBlocks(week, day, fallback) {
  const pts = ((week && week[day]) || []).map((p) => [minutes(p.time), p.preset, p.mode === "by"]);
  if (!pts.length || pts[0][0] > 0) pts.unshift([0, carriedPreset(week, day) || (pts[0] ? pts[0][1] : fallback)]);
  return pts.map(([start, preset, by], i) => {
    const b = [start, i + 1 < pts.length ? pts[i + 1][0] : 1440, preset];
    if (by) b.push(true);
    return b;
  });
}

// A week of switch points -> per day blocks, Eco where nothing is known.
const weekBlocks = (week) => Array.from({ length: 7 }, (_, day) => merge(dayBlocks(week, day, "eco")));

// Neighbouring blocks with the same preset become one.
function merge(blocks) {
  const out = [];
  blocks
    .filter(([a, e]) => e > a)
    .forEach((b) => {
      const last = out[out.length - 1];
      if (last && last[2] === b[2]) last[1] = b[1];
      else out.push(b.slice());
    });
  return out;
}

// Paint [from, to) with a preset over a day's blocks.
function paint(blocks, from, to, preset) {
  const out = [];
  blocks.forEach((b) => {
    const [a, e, p] = b;
    if (e <= from || a >= to) out.push(b.slice());
    else {
      if (a < from) out.push([a, from, ...b.slice(2)]); // keeps its start, so its warm by too
      if (e > to) out.push([to, e, p]);
    }
  });
  out.push([from, to, preset]);
  out.sort((x, y) => x[0] - y[0]);
  return merge(out);
}

// Move switch point k (the start of block k) to minute `to`. It can go as far
// as the far edge of either neighbour; a block that shrinks to nothing goes.
function moveBoundary(blocks, k, to) {
  const out = blocks.map((b) => b.slice());
  if (k <= 0 || k >= out.length) return out;
  const v = Math.min(Math.max(to, out[k - 1][0]), out[k][1]);
  out[k - 1][1] = v;
  out[k][0] = v;
  return merge(out);
}

// Move block i whole to start at `start`, keeping its length. The time it
// leaves goes to the block before it (the one after, for the first block),
// like Remove block; then it is painted at its new place.
function moveBlock(blocks, i, start) {
  const [a, e, p] = blocks[i];
  const len = e - a;
  const from = Math.min(Math.max(start, 0), 1440 - len);
  const base = blocks.map((b) => b.slice());
  if (base.length > 1) {
    base[i][2] = i > 0 ? base[i - 1][2] : base[i + 1][2];
    base[i].length = 3; // its warm by moves with it
  }
  return paint(merge(base), from, from + len, p);
}

// Split block i at minute m: from m on it gets `other`. Both parts keep at least 15 minutes.
function splitAt(blocks, i, m, other) {
  const [a, e] = blocks[i];
  if (e - a < 2 * SNAP) return blocks.map((b) => b.slice());
  const at = Math.min(e - SNAP, Math.max(a + SNAP, snap(m)));
  return paint(blocks, at, e, other);
}

// The easy start: Eco, Warm 07:00 to 22:00, Eco, every day. Two
// switch points, so the editor has handles to drag right away.
const DEFAULT_DAY = [
  { time: "00:00", preset: "eco" },
  { time: "07:00", preset: "warm" },
  { time: "22:00", preset: "eco" },
];
const defaultWeek = () => Array.from({ length: 7 }, () => DEFAULT_DAY.map((p) => ({ ...p })));

// Blocks -> the integration's week: every day starts with an explicit
// 00:00 point, so a day never depends on the one before it.
const toWeek = (days) =>
  days.map((blocks) =>
    merge(blocks).map(([a, , p, by]) => ({ time: hm(a), preset: p, ...(by ? { mode: "by" } : {}) })),
  );

// Today's blocks [start, end, preset] in minutes from a week (Monday first),
// with the point in force at midnight carried over from earlier days.
function todayBlocks(week, now = new Date()) {
  if (!Array.isArray(week) || week.length !== 7) return [];
  return dayBlocks(week, (now.getDay() + 6) % 7, undefined);
}

const degrees = (v) => `${fmt(v, 1).replace(/\.0$/, "")}°`;

const pick = (choices, fallback) => choices.find((c) => c.when) || fallback;

// A room's role when it is held off, off or unavailable, or null.
function stoppedRole(st) {
  return pick(
    [
      { when: st.unavailable, role: "Unavailable", icon: "mdi:help-circle-outline" },
      { when: st.paused && st.reason === "window", role: "Paused · window open", icon: "mdi:window-open-variant" },
      // Away is the normal state of an empty house, not something to act on:
      // a calm "Away", the header says "nobody home" for the whole house.
      { when: st.paused && st.reason === "away", role: "Away", icon: "mdi:home-export-outline" },
      { when: st.paused, role: "Paused", icon: "mdi:pause" },
      { when: st.isOff, role: "Off", icon: "mdi:power" },
    ],
    null,
  );
}

// A heating room's role: from the winner, the integration's role, or worked out here.
function heatingRole(st, ctx) {
  const winner = [
    { when: st.isWinner && ctx.heating, role: "Heating", icon: "mdi:fire" },
    { when: st.isWinner && ctx.pumping, role: "Pumping", icon: "mdi:pump" },
    { when: st.isWinner, role: "Calls for heat", icon: "mdi:fire" },
  ];
  const own = [
    { when: st.own === "waiting", role: "Waiting for heat", icon: "mdi:timer-sand" },
    { when: st.own === "calls_for_heat", role: "Calls for heat", icon: "mdi:thermometer-chevron-up" },
    { when: st.own === "reached", role: "Reached", icon: "mdi:check" },
    // The heat source runs for another room; the boiler entities only say
    // whether it fires or pumps (a switch heat source has neither: heating).
    { when: st.own === "passenger" && ctx.pumping, role: "Pumping along", icon: "mdi:pump" },
    { when: st.own === "passenger", role: "Heating along", icon: "mdi:radiator", along: true },
  ];
  return pick([...winner, ...own], null) || belowRole(st, ctx);
}

// Without a role from the integration: below target heats along or calls, else reached.
function belowRole(st, ctx) {
  return pick(
    [
      { when: st.below && ctx.heating, role: "Heating along", icon: "mdi:radiator", along: true },
      { when: st.below && ctx.pumping, role: "Pumping along", icon: "mdi:pump" },
      { when: st.below, role: "Calls for heat", icon: "mdi:thermometer-chevron-up" },
    ],
    { role: "Reached", icon: "mdi:check" },
  );
}

// Role in the two-tier model: { role, icon, along }.
function rowRole(st, ctx) {
  const r = stoppedRole(st) || heatingRole(st, ctx);
  return { role: r.role, icon: r.icon, along: !!r.along };
}

// The weekly run, so valves that open or a floor that runs in summer have a reason
// on screen. It lasts a few minutes and the boiler stays off. Null otherwise.
function exerciseLine(d) {
  const adj = d.adjustments || [];
  const valves = adj.includes("valve_exercise");
  const floor = adj.includes("pump_run");
  if (valves && floor) return { text: "Weekly run · valves and floor heating", icon: "mdi:valve", cls: "exercise" };
  if (valves) return { text: "Valve exercise · open a few minutes", icon: "mdi:valve", cls: "exercise" };
  if (floor) return { text: "Floor heating weekly run · a few minutes", icon: "mdi:heating-coil", cls: "exercise" };
  return null;
}

// A rule above the schedule that changes the target the row shows: a bypass room is
// always open, away lowers it to eco, or Off still heats to the off temperature
// against frost. The weekly run goes first while it lasts. Null otherwise (the
// role and the schedule line already say the rest).
function decisionLine(a) {
  const d = a.decision;
  if (!d) return null;
  const exercise = exerciseLine(d);
  if (exercise) return exercise;
  if (d.reason === "bypass") return { text: "Bypass · always open", icon: "mdi:valve-open", cls: "bypass" };
  if (d.reason === "away_eco")
    return { text: `Away · lowered to ${degrees(d.target)}`, icon: "mdi:home-export-outline", cls: "away" };
  if (d.reason === "frost_guard")
    return { text: `Frost guard · heats to ${degrees(d.target)}`, icon: "mdi:snowflake-thermometer", cls: "frost" };
  return null;
}

// Sun assist waits for the forecast or holds the preset back.
function sunLine(a, name) {
  const pending = a.sun_assist.status === "pending";
  const check = a.sun_assist.check_at ? `, checks ${hhmm(a.sun_assist.check_at)}` : "";
  return {
    text: pending ? "Sun assist · reading the forecast" : `Sun assist · ${name(a.preset_mode)} waits${check}`,
    icon: "mdi:white-balance-sunny",
    cls: "sun",
  };
}

// The preset now; a preset the room doesn't use means Off there.
function currentPresetText(a, P, name) {
  const now = a.preset_mode && a.preset_mode !== "none" ? a.preset_mode : null;
  if (!now) return "";
  if (now !== "off" && P[now] && P[now].temperature === null) return `${name(now)} → Off (not used here)`;
  return name(now);
}

// The preset now and the next change; a comfort time says when the room starts.
function presetLine(a, P, name) {
  const c = a.comfort;
  if (c && c.started)
    return {
      text: `${name(c.preset)} by ${hhmm(c.at)} · warming up since ${hhmm(c.starts)}`,
      icon: "mdi:clock-check-outline",
      cls: "comfort",
    };
  let text = currentPresetText(a, P, name);
  const n = a.next_change;
  if (n) {
    let next = `${name(n.preset)} ${n.mode === "by" ? "by" : "at"} ${hhmm(n.at)}`;
    if (c && c.at === n.at) next += ` · starts ${hhmm(c.starts)}${c.learned ? "" : " (not learned yet)"}`;
    text = `${text ? `${text} · ` : ""}${next}`;
  }
  return { text: text || "Schedule", icon: "mdi:clock-outline", cls: "" };
}

const waterKind = (b) => (b.offline ? "Water" : b.dhw ? "Hot water" : "Cold water");

// The integration reached the value set from the card: stop showing it as pending.
function settlePending(r, a) {
  if (r.pending !== null && !r.timer && num(a.temperature) === r.pending) {
    r.pending = null;
    clearTimeout(r.clear);
  }
}

const isBelow = (a) => {
  const temp = num(a.temperature);
  const current = num(a.current_temperature);
  return temp !== null && current !== null && current < temp;
};

const tempRange = (a) => ({ min: a.min_temp ?? 5, max: a.max_temp ?? 30 });

const builtinPreset = (id) => id === "eco" || id === "warm";

// One room's temperature for one preset in the presets grid.
function presetCell(st, r, p) {
  const pid = p.key || p.id;
  const v = st.temps[r.entity][pid];
  const unused = v === null || v === undefined;
  const sel = st.cell && st.cell[0] === r.entity && st.cell[1] === pid;
  return `<button class="cell${unused ? " nu" : ""}${sel ? " sel" : ""}" data-e="${esc(r.entity)}" data-p="${esc(pid)}" aria-label="${esc(r.label)} ${esc(p.name)}">${unused ? "not used" : `${fmt(v)}°`}</button>`;
}

// The editor of the selected cell: step, type or set not used.
function presetCellEditor(st) {
  const [e, pid] = st.cell;
  const p = st.presets.find((x) => (x.key || x.id) === pid);
  const v = st.temps[e][pid];
  const label = st.rooms.find((r) => r.entity === e).label;
  const off = v === null ? " disabled" : "";
  const value =
    v === null
      ? "<b>--</b>"
      : `<label class="cval"><input type="text" inputmode="decimal" enterkeyhint="done" value="${fmt(v)}" aria-label="Temperature"><span>°</span></label>`;
  return `<div class="cedit"><div><b style="font-size:13px;min-width:0;text-align:left">${esc(label)} · ${esc(p.name)}</b></div>
          ${builtinPreset(pid) ? "" : `<button class="btn nu" style="flex:none">${v === null ? "Use here" : "Not used"}</button>`}
          <button class="adj cdown" aria-label="Lower"${off}>−</button>${value}<button class="adj cup" aria-label="Raise"${off}>+</button></div>`;
}

// The editor of the selected preset: name, colour, remove.
function presetHeadEditor(p) {
  const fixed = builtinPreset(p.id);
  return `<div class="cedit" style="flex-direction:column;align-items:stretch"><div class="pform">
          <input type="text" class="pname" value="${esc(p.name)}" aria-label="Preset name">
          <input type="color" class="pcolor" value="${esc(p.color)}" aria-label="Preset colour">
          ${fixed ? "" : `<button class="btn premove" style="flex:none">Remove</button>`}</div>
          <div class="hint">${fixed ? "Eco and Warm are built in: rename or recolour them, they can't be removed." : "A preset still used in a schedule can't be removed."}</div></div>`;
}

// Ids for new presets from their names, as the integration makes them: { key: id }.
function newPresetIds(presets) {
  const taken = new Set(
    presets
      .filter((p) => !p.key)
      .map((p) => p.id)
      .concat(["off"]),
  );
  const ids = {};
  presets
    .filter((p) => p.key)
    .forEach((p) => {
      const base =
        p.name
          .toLowerCase()
          .replace(/[^a-z0-9]+/g, "_")
          .replace(/^_+|_+$/g, "")
          .slice(0, 28) || "preset";
      let id = base;
      for (let n = 2; taken.has(id); n++) id = `${base}_${n}`;
      taken.add(id);
      ids[p.key] = id;
    });
  return ids;
}

// From and To of the selected block, with 15-minute steps; a whole-day block has none.
function blockTimesHtml(b, firstBlock, lastBlock, whole) {
  if (whole) return `<div class="hint">One block for the whole day: split it to get a switch point you can move.</div>`;
  const from = firstBlock ? " disabled" : "";
  const to = lastBlock ? " disabled" : "";
  return `<div class="trow"><span class="hint">From</span><button class="adj" data-t="0" data-d="-1" aria-label="Start 15 minutes earlier"${from}>−</button><b>${hm(b[0])}</b><button class="adj" data-t="0" data-d="1" aria-label="Start 15 minutes later"${from}>+</button></div>
          <div class="trow"><span class="hint">To</span><button class="adj" data-t="1" data-d="-1" aria-label="End 15 minutes earlier"${to}>−</button><b>${hm(b[1])}</b><button class="adj" data-t="1" data-d="1" aria-label="End 15 minutes later"${to}>+</button></div>`;
}

// Warm by: the block's preset is reached by its start time (a comfort time),
// so the room starts early. Not for Off, which has nothing to warm up to.
function byHtml(b) {
  if (b[2] === "off") return "";
  return `<label class="opt bytoggle"><input type="checkbox" class="bychk"${b[3] ? " checked" : ""}><span><b>Warm by ${hm(b[0])}</b><br><span class="hint">Starts early, as late as the room's learned warm-up allows</span></span></label>`;
}

function setBy(b, on) {
  if (on && b[2] !== "off") b[3] = true;
  else b.length = 3;
}

function wireBy(d, b, render) {
  const chk = d.querySelector(".bytoggle .bychk");
  if (chk)
    chk.addEventListener("change", () => {
      setBy(b, chk.checked);
      render();
    });
}

// The switch point (start of block k > 0) nearest to m0 within reach, or -1.
function nearestPoint(blocks, m0, reach) {
  let k = -1;
  let best = reach;
  blocks.forEach(([a], i) => {
    if (i > 0 && Math.abs(a - m0) <= best) {
      best = Math.abs(a - m0);
      k = i;
    }
  });
  return k;
}

// The lane nearest to screen height y.
function laneIndexAt(lanes, y, fallback) {
  let best = fallback;
  let dist = Infinity;
  lanes.forEach((l, i) => {
    const r = l.getBoundingClientRect();
    const dd = y < r.top ? r.top - y : y > r.top + r.height ? y - r.top - r.height : 0;
    if (dd < dist) {
      dist = dd;
      best = i;
    }
  });
  return best;
}

// Keep the pointer events on the element while dragging, where the browser allows it.
function capturePointer(el, ev) {
  if (!el.setPointerCapture || ev.pointerId === undefined) return;
  try {
    el.setPointerCapture(ev.pointerId);
  } catch {
    /* not capturable */
  }
}

// The clock time h hours from now.
function laterTime(h) {
  const d = new Date(Date.now() + h * 3600e3);
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

const hoursText = (h) => `${fmt(h, 1).replace(/\.0$/, "")} ${h === 1 ? "hour" : "hours"}`;

// What a room with scheduling off goes back to after a change by hand.
function manualBack(m, P, isOff, a) {
  if (!m) return isOff ? "off" : `${fmt(a.temperature)}°`;
  if (!m.restore.on) return "off";
  return m.restore.preset ? (P[m.restore.preset]?.name ?? m.restore.preset) : `${fmt(m.restore.target)}°`;
}

// One row per switch point: time, preset and remove; the 00:00 point stays.
function listPointsHtml(blocks, options, P) {
  return blocks
    .map(
      ([a, , p, by], i) => `<div class="pt" data-i="${i}">
          <input type="time" step="900" aria-label="Time" value="${hm(a)}"${i === 0 ? " disabled" : ""}>
          <select aria-label="Preset">${options.map((k) => `<option value="${esc(k)}"${k === p ? " selected" : ""}>${esc(P[k].name)}${k !== "off" && P[k].temperature === null ? " (not used: Off)" : ""}</option>`).join("")}</select>
          <label class="by" title="Warm by this time: the room starts early"><input type="checkbox" class="bychk"${by ? " checked" : ""}${p === "off" ? " disabled" : ""}>by</label>
          <button class="rm" aria-label="Remove switch point"${i === 0 ? " disabled" : ""}><ha-icon icon="mdi:close"></ha-icon></button></div>`,
    )
    .join("");
}

// A room whose schedule the editor can open.
const editable = (s) => !!s && s.attributes.schedule_state !== undefined && s.attributes.schedule_state !== "blocked";

// Position in a day bar: minutes as a percentage of the day, clamped.
const dayPct = (m) => `${(Math.max(0, Math.min(1440, m)) / 1440) * 100}%`;

// The Coming up list: rooms that change at the same time to the same preset share one line.
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

/* ---------- Boiler view (#317) ---------- */

// Fetch the boiler history again after this many ms while the Boiler view is open.
const BOILER_REFRESH_MS = 5 * 60 * 1000;
// Periods offered in the Boiler view, in hours.
const BOILER_PERIODS = [6, 24, 72, 168];
// Zoom: the shortest window, and what one ctrl+wheel step or the zoom out button does.
const BOILER_MIN_ZOOM_MS = 10 * 60 * 1000;
const BOILER_WHEEL_ZOOM = 1.25;

// A view window [a, b] inside [t0, t1], at least BOILER_MIN_ZOOM_MS wide (null: the whole period).
function clampView(a, b, t0, t1) {
  let w = Math.max(b - a, BOILER_MIN_ZOOM_MS);
  if (w >= t1 - t0) return null;
  let s = Math.min(Math.max(a, t0), t1 - w);
  return [s, s + w];
}

// A condensing boiler condenses with its return water below about this temperature.
const CONDENSING_RETURN = 55;
// Burns shorter than this on average, with at least SHORT_CYCLE_STARTS starts, count as short cycling.
const SHORT_BURN_MIN = 10;
const SHORT_CYCLE_STARTS = 6;

// Room roles drawn in the Boiler view, with the words for them.
const ROOM_LANES = [
  ["winner", "Drives the boiler"],
  ["calls_for_heat", "Calls for heat"],
  ["passenger", "Heats along"],
];

// What the legend of the Boiler view can hide and show, one tap each.
const BOILER_SERIES = [
  "flow",
  "ret",
  "set",
  "fire",
  "dhw",
  "dem",
  "mod",
  "cond",
  "winner",
  "calls_for_heat",
  "passenger",
];

// Recorder history (compressed: s = state, a = attributes, lu/lc = seconds) as [ms, value] points,
// oldest first. pick takes the value from a point: the state, or for a room its role.
function histPoints(list, pick = (p) => p.s) {
  return (list || [])
    .map((p) => [Math.round(Number(p.lu ?? p.lc) * 1000), String(pick(p))])
    .filter(([t]) => !isNaN(t))
    .sort((a, b) => a[0] - b[0]);
}

// The state at every moment of [t0, t1] as [from, to, state] spans.
function histSpans(points, t0, t1) {
  const out = [];
  points.forEach(([t, s], i) => {
    const a = Math.max(t, t0);
    const b = Math.min(i + 1 < points.length ? points[i + 1][0] : t1, t1);
    if (b > a) out.push([a, b, s]);
  });
  return out;
}

// Walk [t0, t1] in pieces where none of the series changes: fn(from, to, states) with the state of each
// series (undefined where it has no history). Linear in the number of points.
function walkSpans(series, t0, t1, fn) {
  const cuts = [...new Set([t0, t1, ...series.flat().flatMap(([a, b]) => [a, b])])].sort((a, b) => a - b);
  const idx = series.map(() => 0);
  for (let i = 0; i < cuts.length - 1; i++) {
    const a = cuts[i];
    const states = series.map((sp, k) => {
      while (idx[k] < sp.length && sp[idx[k]][1] <= a) idx[k]++;
      const cur = sp[idx[k]];
      return cur && cur[0] <= a ? cur[2] : undefined;
    });
    fn(a, cuts[i + 1], states);
  }
}

// Merged spans per value: { winner: [[a, b], ...], ... }.
function spansByValue(spans) {
  const out = {};
  spans.forEach(([a, b, v]) => addSpan((out[v] = out[v] || []), a, b));
  return out;
}

const spanMs = (spans) => (spans || []).reduce((sum, [a, b]) => sum + (b - a), 0);

// Add [a, b] to merged spans.
function addSpan(spans, a, b) {
  const last = spans[spans.length - 1];
  if (last && last[1] === a) last[1] = b;
  else spans.push([a, b]);
}

// "3 h 20 min", "45 min"
function duration(ms) {
  const m = Math.round(ms / 60000);
  return m >= 60 ? `${Math.floor(m / 60)} h ${pad(m % 60)} min` : `${m} min`;
}

// While the burner fires for heating: the time with a known return (and below CONDENSING_RETURN), and
// flow minus return weighted by time.
function addHeating(st, ms, flow, ret) {
  st.heatMs += ms;
  const r = num(ret);
  const f = num(flow);
  if (r === null) return;
  st.retMs += ms;
  if (r < CONDENSING_RETURN) st.condMs += ms;
  if (f === null) return;
  st.dtMs += ms;
  st.dtSum += (f - r) * ms;
}

// What the boiler history says: burner spans and starts, demand, hot water, and the heating numbers.
function boilerStats(sp, t0, t1) {
  const st = { burn: [], dem: [], dhw: [], starts: 0, heatMs: 0, retMs: 0, condMs: 0, dtMs: 0, dtSum: 0 };
  const hasFlame = sp.flame.length > 0;
  let wasOn = null;
  walkSpans([sp.boiler, sp.flame, sp.hot_water, sp.flow_temp, sp.return_temp], t0, t1, (a, b, s) => {
    const [ch, fl, dhw, flow, ret] = s;
    const known = hasFlame ? fl !== undefined : ch !== undefined;
    const on = (hasFlame ? fl : ch) === "on";
    if (on && wasOn === false) st.starts++;
    if (known) wasOn = on;
    if (ch === "on") addSpan(st.dem, a, b);
    if (!on) return;
    addSpan(st.burn, a, b);
    if (dhw === "on") addSpan(st.dhw, a, b);
    else addHeating(st, b - a, flow, ret);
  });
  st.burnMs = spanMs(st.burn);
  return st;
}

// An SVG path for numeric points scaled into a 0..100 x 0..H box, as steps: a value holds until the next
// one, like the recorder keeps it. Unavailable values, and with skipZero a 0 (no flow asked), break the line.
function linePath(points, t0, t1, lo, hi, H, skipZero = false) {
  const x = (t) => (((Math.min(t1, Math.max(t, t0)) - t0) / (t1 - t0)) * 100).toFixed(2);
  let d = "";
  let pen = false;
  points.forEach(([t, s]) => {
    const v = num(s);
    if (pen) d += `H${x(t)}`;
    if (v === null || (skipZero && v <= 0) || t > t1) {
      pen = false;
      return;
    }
    const y = (H - ((Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * H).toFixed(2);
    d += pen ? `V${y}` : `M${x(t)} ${y}`;
    pen = true;
  });
  return pen ? `${d}H100` : d;
}

// A warm-up that started less than 0.5 °C below target: the burner topping up (record `kind`).
function isTopUp(r) {
  if (r.kind) return r.kind === "top_up";
  return num(r.target) !== null && num(r.start_temp) !== null && r.target - r.start_temp < 0.5;
}

// "Today 06:15", or "Mon 8 06:15" (the history spans two weeks)
function dayTime(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "";
  const day =
    d.toDateString() === new Date().toDateString()
      ? "Today"
      : `${d.toLocaleDateString(undefined, { weekday: "short" })} ${d.getDate()}`;
  return `${day} ${hhmm(iso)}`;
}

function comingHtml(coming) {
  coming.sort((x, y) => x.at - y.at);
  const grouped = [];
  coming.forEach((c) => {
    const same = grouped.find((g) => g.at === c.at && g.text === c.text);
    if (same) same.room += `, ${c.room}`;
    else grouped.push({ ...c });
  });
  if (!grouped.length) return `<div class="hint">Nothing more changes today.</div>`;
  return grouped
    .slice(0, 6)
    .map(
      (c) =>
        `<div class="citem"><b>${hm(c.at)}</b><i style="background:${esc(c.color)}"></i><span>${esc(c.room)}<small>${esc(c.text)}</small></span></div>`,
    )
    .join("");
}

const isOnState = (state) => !!state && state.state === "on";
const isOffState = (state) => !!state && state.state === "off";

const isBad = (state) => !!state && BAD.includes(state.state);

const roomsText = (list, one, many) => (list.length === 1 ? `${list[0].label} ${one}` : `${list.length} rooms ${many}`);

// The status line when no room wins: the boiler's activity, and the rooms waiting for heat.
function idleSub(h, activity) {
  const note = !h.chOff && !h.calling.length && h.waiting.length ? roomsText(h.waiting, "waiting", "waiting") : "";
  return [activity.charAt(0).toUpperCase() + activity.slice(1), note].filter(Boolean).join(" · ");
}

// The header line when no room wins: nothing set to heat, or every room at target.
function idleHeadline(b, h) {
  if (b.dhw) return "Hot water";
  if (!h.anyHeat || h.chOff) return "Heating off";
  if (h.awayAll) return "Heating off · nobody home";
  if (h.allPaused) return "Heating paused";
  if (h.calling.length) return roomsText(h.calling, "calls for heat", "call for heat");
  // On, but nothing drives the boiler now; off is only for off
  return h.waiting.length ? "Not heating" : "All rooms at target";
}

const STYLE = `
  :host {
${Object.values(COLORS)
  .map(([v, d]) => `    ${v}: ${d};`)
  .join("\n")}
    --hc-soft: var(--secondary-background-color, rgba(127,127,127,.15));
  }
  ha-card { container-type: inline-size; padding: 12px; box-sizing: border-box; display: flex; flex-direction: column; gap: 10px; }
  button {
    border: none; font: inherit; cursor: pointer; padding: 0;
    display: flex; align-items: center; justify-content: center;
    -webkit-tap-highlight-color: transparent;
  }
  button:disabled { opacity: .35; cursor: default; }

  /* Header */
  .head { display: flex; align-items: center; gap: 10px; }
  .icon {
    width: 44px; height: 44px; border-radius: 50%; flex: none;
    color: var(--hc-idle); background: color-mix(in srgb, var(--hc-idle) 15%, transparent);
    transition: background .3s, color .3s; position: relative;
  }
  .pumping .head .icon { color: var(--hc-pump); background: color-mix(in srgb, var(--hc-pump) 15%, transparent); }
  .dhw .head .icon { color: var(--hc-dhw); background: color-mix(in srgb, var(--hc-dhw) 15%, transparent); }
  .coldwater .head .icon { color: var(--hc-water); background: color-mix(in srgb, var(--hc-water) 15%, transparent); }
  /* Cold water: hide the icon's own drop and let a drop fall from the spout. */
  #drip {
    display: none; position: absolute; left: 27px; top: 23px; width: 4px; height: 4px; pointer-events: none;
    background: currentColor; border-radius: 0 50% 50% 50%; transform: rotate(45deg);
  }
  .coldwater #flame { clip-path: polygon(0 0, 100% 0, 100% 58%, 66% 58%, 66% 100%, 0 100%); }
  .coldwater #drip { display: block; animation: drop 1.1s ease-in infinite; }
  .burning .head .icon { color: var(--hc-fire); background: color-mix(in srgb, var(--hc-fire) 20%, transparent); }
  .alert .head .icon { color: var(--hc-warn); background: color-mix(in srgb, var(--hc-warn) 20%, transparent); }
  .offline .head .icon { color: var(--hc-offline); background: color-mix(in srgb, var(--hc-offline) 15%, transparent); }
  /* Animations run only while the header shows the flame or shower head:
     fault and pressure warnings keep their own static icon. Offline never
     sets burning or dhw. */
  .burning:not(.fault):not(.alert) #flame { animation: flicker 1.6s ease-in-out infinite; transform-origin: 50% 90%; }
  .dhw:not(.fault):not(.alert) #flame { animation: shower 0.7s ease-out infinite; }
  .htext { flex: 1; min-width: 0; cursor: pointer; }
  .title { font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); }
  .winner { font-size: 18px; font-weight: 600; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .burning .winner { color: var(--hc-fire); }
  .sub { font-size: 12px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .note { display: none; align-items: center; gap: 6px; cursor: pointer; font-size: 12px; padding: 6px 8px; border-radius: 8px; }
  .note ha-icon { --mdc-icon-size: 16px; flex: none; }
  .note.show { display: flex; }
  #warn { color: var(--hc-warn); background: color-mix(in srgb, var(--hc-warn) 12%, transparent); }
  #fault {
    display: none; align-items: center; gap: 10px; cursor: pointer;
    padding: 10px 12px; border-radius: 10px; color: #fff; background: var(--hc-err);
    font-size: 14px; font-weight: 600; animation: pulse 2s ease-in-out infinite;
  }
  #fault ha-icon { --mdc-icon-size: 26px; flex: none; }
  #fault small { display: block; font-size: 12px; font-weight: 400; opacity: .9; }
  .fault #fault { display: flex; }
  ha-card.fault { border: 2px solid var(--hc-err); }
  .fault .head .icon { color: var(--hc-err); background: color-mix(in srgb, var(--hc-err) 20%, transparent); }
  .fault .winner { color: var(--hc-err); }
  #sched { color: var(--secondary-text-color); background: var(--hc-soft); }

  /* Water flow under the status line while a room wins (or a fault shows). */
  .flowline { display: none; align-items: center; gap: 3px; font-size: 12px; font-weight: 500; color: var(--hc-water); white-space: nowrap; }
  .flowline.show { display: flex; }
  .flowline.hot { color: var(--hc-dhw); }
  .flowline ha-icon { --mdc-icon-size: 14px; flex: none; }
  .flowline.show #drop { animation: drip 1.4s ease-in infinite; }
  .flowhead .winner { color: var(--hc-water); }
  .flowhead.dhw .winner { color: var(--hc-dhw); }

  /* Header pills: schedule / suspended, guest mode */
  .pills { display: flex; gap: 6px; flex-wrap: wrap; }
  .pill { height: 32px; padding: 0 12px; border-radius: 16px; gap: 6px; font-size: 12px; font-weight: 500; background: var(--hc-soft); color: var(--primary-text-color); }
  .pill ha-icon { --mdc-icon-size: 16px; color: var(--hc-accent); }
  .pill.on { background: color-mix(in srgb, var(--hc-accent) 18%, transparent); }
  .pill.susp { background: color-mix(in srgb, ${SUN} 15%, transparent); color: ${SUN}; font-weight: 600; }
  .pill.susp ha-icon { color: ${SUN}; }
  #nosched { color: ${SUN}; background: color-mix(in srgb, ${SUN} 12%, transparent); }

  /* Rooms */
  .rooms { display: flex; flex-direction: column; gap: 4px; }
  .row { padding: 6px 6px 7px 10px; border-radius: 12px; border: 1px solid transparent; }
  .rgrid { display: grid; grid-template-columns: minmax(0,3fr) minmax(56px,2fr) auto 34px; align-items: center; gap: 8px; }
  .rsched { font-size: 11px; color: var(--secondary-text-color); display: none; align-items: center; gap: 3px; white-space: nowrap; overflow: hidden; }
  .rsched.show { display: flex; }
  .rsched ha-icon { --mdc-icon-size: 12px; flex: none; }
  .rsched span { overflow: hidden; text-overflow: ellipsis; }
  .rsched.manual { color: var(--hc-override); font-weight: 500; }
  .rsched.sun, .rsched.none, .rsched.susp { color: ${SUN}; }
  .rsched.none { font-weight: 600; }
  .rsched.mine { font-style: italic; }
  .strip { position: relative; height: 4px; margin-top: 7px; border-radius: 2px; background: var(--hc-soft); overflow: hidden; display: none; }
  .strip.show { display: block; }
  .strip i { position: absolute; top: 0; bottom: 0; }
  .strip i.over { background: repeating-linear-gradient(135deg, var(--hc-override) 0 4px, transparent 4px 8px); }
  .strip i.sunwait { background: repeating-linear-gradient(135deg, ${SUN} 0 4px, transparent 4px 8px); }
  .strip i.now { width: 2px; background: var(--primary-text-color); }
  .rtgt.tap { cursor: pointer; border-radius: 6px; }
  .rtgt.tap:hover { background: var(--hc-soft); }
  .row.manual .rtgt { color: var(--hc-override); }
  /* No schedule: hatched, holds the temperature without schedule, two ways out */
  .row.nosched { border: 1px dashed color-mix(in srgb, ${SUN} 50%, transparent); background: repeating-linear-gradient(135deg, color-mix(in srgb, ${SUN} 6%, transparent) 0 8px, transparent 8px 16px); }
  .row.nosched .rtgt { opacity: .55; }
  .nsbox { display: none; margin-top: 8px; }
  .row.nosched .nsbox { display: block; }
  .nsbox p { margin: 0 0 8px; font-size: 11px; color: var(--secondary-text-color); line-height: 1.4; }
  .nsbtns { display: flex; gap: 8px; }
  .btn { flex: 1; min-height: 40px; border-radius: 10px; font-size: 13px; font-weight: 600; background: var(--hc-soft); color: var(--primary-text-color); padding: 0 12px; }
  .btn.primary { background: var(--hc-accent); color: #1c1c1c; font-weight: 700; }

  /* Views */
  .tabs { display: flex; gap: 4px; background: var(--hc-soft); border-radius: 10px; padding: 3px; }
  .tab { flex: 1; height: 34px; border-radius: 8px; background: transparent; color: var(--secondary-text-color); font-size: 13px; font-weight: 500; }
  .tab.on { background: color-mix(in srgb, var(--primary-text-color) 14%, transparent); color: var(--primary-text-color); font-weight: 600; }
  .rsched { cursor: pointer; }
  .chips { display: flex; gap: 6px; flex-wrap: wrap; }
  .chip { min-height: 34px; padding: 0 12px; border-radius: 17px; font-size: 12px; font-weight: 500; background: var(--hc-soft); color: var(--primary-text-color); border: 1px solid transparent; }
  .chip.on { background: var(--hc-accent); color: #1c1c1c; font-weight: 600; }
  .chip.pick { border-color: var(--hc-accent); background: color-mix(in srgb, var(--hc-accent) 14%, transparent); }
  .legend { display: flex; gap: 10px; flex-wrap: wrap; font-size: 12px; color: var(--secondary-text-color); }
  .legend span { display: inline-flex; align-items: center; gap: 5px; }
  .legend i { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  .lanes { display: flex; flex-direction: column; gap: 6px; }
  .lane { display: grid; grid-template-columns: 38px 1fr; align-items: center; gap: 8px; }
  .lane > span { font-size: 13px; font-weight: 600; color: var(--secondary-text-color); }
  .lane.today > span { color: var(--hc-accent); }
  .bar { position: relative; height: 30px; border-radius: 8px; overflow: hidden; background: var(--hc-soft); cursor: pointer; touch-action: none; }
  .bar b { position: absolute; top: 0; bottom: 0; box-sizing: border-box; border-right: 2px solid var(--card-background-color, #1c1c1c); font-size: 11px; font-weight: 600; display: flex; align-items: center; padding-left: 8px; overflow: hidden; white-space: nowrap; }
  .bar b.sel { outline: 3px solid var(--primary-text-color); outline-offset: -3px; z-index: 1; border-radius: 6px; }
  .bar.ed { height: 38px; }
  .edgrid .lane { grid-template-columns: 50px 1fr; }
  .edgrid .ticks { margin-left: 58px; }
  .lane .dl { cursor: grab; touch-action: none; user-select: none; padding: 8px 0; border-radius: 6px; }
  .lane .dl::before { content: "⠿"; margin-right: 3px; opacity: .5; }
  .lane.copysrc .dl { color: var(--hc-accent); }
  .lane.copydst .bar { outline: 2px dashed var(--hc-accent); outline-offset: 2px; }
  .bar .g { position: absolute; top: 3px; bottom: 3px; width: 8px; margin-left: -4px; border-radius: 4px; background: #fff; box-shadow: 0 1px 4px rgba(0,0,0,.6); z-index: 2; cursor: ew-resize; pointer-events: none; }
  .bar.ed b { cursor: grab; }
  .bar.dragging, .bar.dragging b { cursor: grabbing; }
  .bar .bubble { position: absolute; top: 0; transform: translate(-50%, 0); background: var(--primary-text-color); color: var(--card-background-color, #1c1c1c); font-size: 12px; font-weight: 700; padding: 2px 6px; border-radius: 6px; z-index: 3; pointer-events: none; }
  .ticks { display: flex; justify-content: space-between; font-size: 10px; color: var(--secondary-text-color); margin-left: 46px; font-variant-numeric: tabular-nums; }
  .hint { font-size: 11px; color: var(--secondary-text-color); line-height: 1.4; }
  .warnline { font-size: 12px; color: var(--hc-warn); }
  /* Editor: grid plus side panel on wide screens, one day as a list on a phone */
  .dbox.wide { width: min(1180px, 96vw); }
  .edgrid { display: grid; grid-template-columns: 1fr 300px; gap: 18px; }
  .panel { display: flex; flex-direction: column; gap: 10px; padding: 14px; border-radius: 14px; background: var(--hc-soft); }
  .trow { display: grid; grid-template-columns: 44px 44px 1fr 44px; align-items: center; gap: 6px; }
  .trow .adj { width: 44px; height: 44px; border-radius: 10px; }
  .trow b { text-align: center; font-size: 18px; font-variant-numeric: tabular-nums; }
  .choices { display: grid; grid-template-columns: repeat(auto-fill, minmax(78px, 1fr)); gap: 6px; }
  .edgrid .chip[data-tool], .edgrid .choice { touch-action: none; }
  .pghost { position: fixed; z-index: 11; pointer-events: none; transform: translate(-50%, -140%); padding: 4px 10px; border-radius: 10px; font-size: 12px; font-weight: 700; box-shadow: 0 4px 12px rgba(0,0,0,.4); }
  .choice { min-height: 48px; padding: 6px 12px; border-radius: 12px; font-size: 14px; font-weight: 700; flex-direction: column; align-items: flex-start; background: var(--card-background-color, #1c1c1c); color: var(--primary-text-color); }
  .choice small { font-size: 11px; font-weight: 500; opacity: .8; }
  .pts { display: flex; flex-direction: column; gap: 6px; }
  .pt { display: grid; grid-template-columns: 96px 1fr auto 40px; gap: 6px; align-items: center; }
  .pt .by { display: flex; align-items: center; gap: 2px; font-size: 13px; color: var(--secondary-text-color); }
  .pt input[type="time"] { height: 40px; font: inherit; font-size: 15px; background: var(--hc-soft); color: inherit; border: 0; border-radius: 8px; padding: 0 6px; color-scheme: light dark; }
  .pt select { height: 40px; font: inherit; background: var(--hc-soft); color: inherit; border: 0; border-radius: 8px; padding: 0 6px; }
  .pt .rm { width: 40px; height: 40px; border-radius: 8px; background: var(--hc-soft); color: var(--secondary-text-color); }
  @media (max-width: 899px) { .edgrid { grid-template-columns: 1fr; } }

  /* Today: every room on one timeline, and what comes next */
  .tlane[data-e] { cursor: pointer; }
  .tlane { display: grid; grid-template-columns: minmax(80px, 140px) 1fr; align-items: center; gap: 10px; }
  .tlane > span { font-size: 13px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tbar { position: relative; height: 22px; border-radius: 6px; overflow: hidden; background: var(--hc-soft); }
  .tbar b { position: absolute; top: 0; bottom: 0; box-sizing: border-box; border-right: 2px solid var(--card-background-color, #1c1c1c); }
  .tbar .over { position: absolute; top: 0; bottom: 0; background: repeating-linear-gradient(135deg, var(--hc-override) 0 4px, transparent 4px 8px); }
  .tbar .now { position: absolute; top: 0; bottom: 0; width: 2px; background: var(--primary-text-color); }
  .tbar .nosch { position: absolute; inset: 0; display: flex; align-items: center; padding-left: 8px; font-size: 11px; color: ${SUN}; background: repeating-linear-gradient(135deg, color-mix(in srgb, ${SUN} 10%, transparent) 0 6px, transparent 6px 12px); }
  .tticks { margin-left: 150px; }
  .coming { display: flex; flex-direction: column; gap: 6px; }
  .learnv, .shadowv { display: flex; flex-direction: column; gap: 12px; }
  .note.shadown { background: color-mix(in srgb, var(--info-color, #039be5) 12%, transparent); }
  .srow { display: grid; grid-template-columns: 96px 1fr; gap: 8px; font-size: 13px; }
  .srow b { font-weight: 500; }
  .sstrip { width: 100%; height: 18px; align-self: center; background: color-mix(in srgb, var(--secondary-text-color) 8%, transparent); border-radius: 3px; }
  .sstrip .sw, .skey.sw { fill: var(--info-color, #039be5); background: var(--info-color, #039be5); }
  .sstrip .sd, .skey.sd { fill: var(--hc-heat, #ff5722); background: var(--hc-heat, #ff5722); }
  .skey { display: inline-block; width: 10px; height: 8px; border-radius: 2px; margin: 0 4px 0 8px; }
  .srow small, .snote { display: block; color: var(--secondary-text-color); font-size: 12px; }
  .lsec { display: flex; flex-direction: column; gap: 6px; }
  .lsec h4 { margin: 4px 0 0; font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); font-weight: 500; }
  .litem { display: grid; grid-template-columns: 22px 1fr; gap: 8px; align-items: start; font-size: 13px; cursor: pointer; }
  .litem ha-icon { --mdc-icon-size: 18px; color: var(--secondary-text-color); }
  .litem.proven ha-icon { color: var(--success-color, #43a047); }
  .litem small, .wrow small { display: block; color: var(--secondary-text-color); font-size: 12px; }
  .wrow { display: grid; grid-template-columns: 96px 1fr; gap: 8px; font-size: 13px; }
  .wrow b { font-weight: 500; font-variant-numeric: tabular-nums; }
  .wrow.skip span { color: var(--secondary-text-color); }
  .wrow details.why summary { cursor: pointer; list-style: none; }
  .wrow details.why summary::-webkit-details-marker { display: none; }
  .boilv { display: flex; flex-direction: column; gap: 8px; }
${BOILER_SERIES.map((k) => `  .boilv.off-${k} [data-s="${k}"] { display: none; }`).join("\n")}
  .blane { display: grid; grid-template-columns: 40px 1fr; gap: 6px; font-size: 10px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .bchart { position: relative; height: 150px; border-radius: 6px; background: var(--hc-soft); overflow: hidden; cursor: crosshair; touch-action: pan-y; user-select: none; }
  .bchart > .bsel { position: absolute; top: 0; bottom: 0; background: color-mix(in srgb, var(--primary-text-color) 18%, transparent); border-left: 1px solid var(--primary-text-color); border-right: 1px solid var(--primary-text-color); pointer-events: none; }
  .bzoom { display: flex; align-items: center; gap: 4px; font-size: 13px; font-weight: 500; font-variant-numeric: tabular-nums; }
  .bzoom span { flex: 1; }
  .bzoom .zb { width: 34px; height: 34px; border-radius: 10px; background: var(--hc-soft); color: var(--primary-text-color); }
  .bzoom .zb ha-icon { --mdc-icon-size: 20px; }
  .bchart.small { height: 50px; }
  .bchart svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  .bchart path { fill: none; stroke-width: 2; vector-effect: non-scaling-stroke; stroke-linejoin: round; }
  .bchart path.flow { stroke: var(--hc-fire); }
  .bchart path.ret { stroke: var(--hc-water); }
  .bchart path.mod { stroke: var(--hc-accent); }
  .bchart path.set { stroke: var(--primary-text-color); stroke-width: 1; stroke-dasharray: 4 3; opacity: .6; }
  .bchart > b.cond { position: absolute; left: 0; right: 0; border-top: 1px dotted var(--hc-water); opacity: .7; }
  .bchart > i { position: absolute; }
  .bchart > i.dem { top: 0; bottom: 0; background: color-mix(in srgb, var(--hc-fire) 14%, transparent); }
  .bchart > i.fire, .bchart > i.dhw { bottom: 3px; height: 8px; border-radius: 2px; }
  .baxis { display: flex; flex-direction: column; justify-content: space-between; text-align: right; }
  .boilv .ticks { margin-left: 46px; }
  .blegend { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; color: var(--secondary-text-color); }
  .blegend .lg { display: inline-flex; align-items: center; min-height: 28px; padding: 0 8px; border-radius: 14px; font-size: 12px; color: var(--primary-text-color); background: var(--hc-soft); }
  .blegend .lg.off { opacity: .45; text-decoration: line-through; }
  .blegend i { display: inline-block; width: 12px; height: 4px; border-radius: 2px; margin-right: 4px; vertical-align: 3px; }
  .bchart > i.fire, .blegend i.fire, .blegend i.flow { background: var(--hc-fire); }
  .bchart > i.dhw, .blegend i.dhw { background: var(--hc-dhw); }
  .blegend i.ret { background: var(--hc-water); }
  .blegend i.mod { background: var(--hc-accent); }
  .blegend i.set { height: 0; border-top: 2px dashed var(--primary-text-color); opacity: .6; }
  .rlanes { display: flex; flex-direction: column; gap: 3px; margin-left: 46px; }
  .rlane { position: relative; height: 18px; border-radius: 4px; background: var(--hc-soft); overflow: hidden; cursor: pointer; }
  .rlane i { position: absolute; top: 0; bottom: 0; }
  .rlane span { position: absolute; left: 2px; top: 0; line-height: 18px; font-size: 11px; color: var(--primary-text-color); white-space: nowrap; padding: 0 4px; border-radius: 3px; background: color-mix(in srgb, var(--card-background-color, #fff) 70%, transparent); }
  .rlane i.winner, .blegend i.winner { background: var(--hc-heat); }
  .rlane i.calls_for_heat, .blegend i.calls_for_heat { background: color-mix(in srgb, var(--hc-heat) 45%, transparent); }
  .rlane i.passenger, .blegend i.passenger { background: repeating-linear-gradient(135deg, var(--hc-heat) 0 3px, transparent 3px 6px); opacity: .7; }
  .blegend i.winner, .blegend i.calls_for_heat, .blegend i.passenger { height: 10px; vertical-align: -1px; }
  .blegend i.cond { height: 0; border-top: 2px dotted var(--hc-water); }
  .blegend i.fire, .blegend i.dhw, .blegend i.dem { height: 10px; vertical-align: -1px; }
  .blegend i.dem { background: color-mix(in srgb, var(--hc-fire) 25%, transparent); }
  .coming h4 { margin: 4px 0 0; font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); font-weight: 500; }
  .citem { display: grid; grid-template-columns: 46px 10px 1fr; gap: 8px; align-items: center; font-size: 13px; }
  .citem b { font-variant-numeric: tabular-nums; }
  .citem i { width: 10px; height: 10px; border-radius: 50%; }
  .citem small { display: block; color: var(--secondary-text-color); font-size: 12px; }
  /* Presets dialog: rooms by presets */
  .pgrid { display: grid; gap: 6px; align-items: center; overflow-x: auto; }
  .pgrid .ph { min-height: 40px; border-radius: 10px; background: var(--hc-soft); color: var(--primary-text-color); font-size: 13px; font-weight: 600; gap: 6px; padding: 0 8px; }
  .pgrid .ph i { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  .pgrid .rn { font-size: 13px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .pgrid .cell { min-height: 40px; border-radius: 10px; font-size: 14px; font-weight: 600; font-variant-numeric: tabular-nums; background: var(--hc-soft); color: var(--primary-text-color); border: 1px solid transparent; }
  .pgrid .cell.nu { background: transparent; color: var(--secondary-text-color); font-size: 11px; font-weight: 500; border: 1px dashed var(--divider-color, #3a3a3a); }
  .pgrid .cell.sel { border-color: var(--hc-accent); color: var(--hc-accent); }
  .cedit { display: flex; align-items: center; gap: 8px; padding: 12px; border-radius: 12px; border: 1px solid var(--hc-accent); background: color-mix(in srgb, var(--hc-accent) 8%, transparent); }
  .cedit > div { flex: 1; }
  .cedit .adj { width: 40px; height: 40px; border-radius: 10px; }
  .cedit b { font-size: 18px; min-width: 64px; text-align: center; font-variant-numeric: tabular-nums; }
  .cedit .cval { display: flex; align-items: center; justify-content: center; min-width: 64px; font-size: 18px; font-weight: 700; }
  .cedit .cval input { width: 3.2em; font: inherit; color: inherit; text-align: right; font-variant-numeric: tabular-nums; background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 4px 2px; }
  .cedit .cval input:hover, .cedit .cval input:focus { border-color: var(--hc-accent); outline: none; background: var(--hc-soft); }
  .cedit .adj { touch-action: none; user-select: none; -webkit-user-select: none; }
  .pform { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .pform input[type="text"] { flex: 1; min-width: 120px; height: 40px; font: inherit; background: var(--hc-soft); color: inherit; border: 0; border-radius: 10px; padding: 0 10px; }
  .pform input[type="color"] { width: 44px; height: 40px; border: 0; background: none; padding: 0; }

  /* Dialogs: over the card, full screen on a phone */
  .dlg { position: fixed; inset: 0; z-index: 10; display: flex; align-items: center; justify-content: center; background: rgba(0,0,0,.55); }
  .dbox { width: min(420px, 100vw); max-height: 100vh; overflow: auto; box-sizing: border-box; padding: 18px 20px; border-radius: 20px; background: var(--card-background-color, var(--ha-card-background, #1c1c1c)); color: var(--primary-text-color); display: flex; flex-direction: column; gap: 14px; }
  @media (max-width: 500px) { .dbox { width: 100vw; height: 100vh; border-radius: 0; } }
  .dhead { display: flex; align-items: flex-start; gap: 10px; }
  .dhead > div { flex: 1; min-width: 0; }
  .dtitle { font-size: 18px; font-weight: 600; }
  .edroom { height: 40px; min-width: 220px; max-width: 100%; font: inherit; font-weight: 500; background: var(--hc-soft); color: var(--primary-text-color); border: 0; border-radius: 10px; padding: 0 10px; }
  .dsub { font-size: 12px; color: var(--secondary-text-color); }
  .dclose { width: 40px; height: 40px; border-radius: 50%; background: var(--hc-soft); color: var(--primary-text-color); flex: none; }
  .dset { display: flex; align-items: center; justify-content: center; gap: 18px; }
  .dset .adj { width: 48px; height: 48px; border-radius: 12px; }
  .dval { font-size: 34px; font-weight: 700; font-variant-numeric: tabular-nums; text-align: center; min-width: 110px; }
  .dval .dv { display: flex; align-items: baseline; justify-content: center; }
  .dval .dv input { width: 3.4em; font: inherit; color: inherit; text-align: right; font-variant-numeric: tabular-nums; background: transparent; border: 1px solid transparent; border-radius: 10px; padding: 0 2px; }
  .dval .dv input:hover, .dval .dv input:focus { border-color: var(--hc-accent); outline: none; background: var(--hc-soft); }
  .dval small { display: block; font-size: 12px; font-weight: 400; color: var(--secondary-text-color); }
  fieldset { border: 0; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
  legend { font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); margin-bottom: 6px; padding: 0; }
  .opt { display: flex; align-items: center; gap: 12px; min-height: 48px; padding: 6px 12px; border-radius: 12px; border: 1px solid var(--divider-color, #2e2e2e); cursor: pointer; }
  .opt:has(input:checked) { border-color: var(--hc-accent); background: color-mix(in srgb, var(--hc-accent) 10%, transparent); }
  .opt input { accent-color: var(--hc-accent); width: 20px; height: 20px; margin: 0; flex: none; }
  .opt span { display: flex; flex-direction: column; }
  .opt b { font-size: 14px; font-weight: 600; }
  .opt small { font-size: 12px; color: var(--secondary-text-color); }
  .opt input[type="datetime-local"] { width: auto; height: auto; accent-color: auto; font: inherit; background: var(--hc-soft); color: inherit; border: 0; border-radius: 8px; padding: 6px 8px; margin-top: 4px; }
  .dbtns { display: flex; gap: 8px; }
  .row.win { border-color: color-mix(in srgb, var(--hc-fire) 45%, transparent); background: color-mix(in srgb, var(--hc-fire) 8%, transparent); }
  .rinfo { min-width: 0; cursor: pointer; }
  .rname { font-size: 14px; font-weight: 500; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .rrole { font-size: 11px; color: var(--secondary-text-color); display: flex; align-items: center; gap: 3px; white-space: nowrap; overflow: hidden; }
  .rrole ha-icon { --mdc-icon-size: 13px; flex: none; }
  .rtext { overflow: hidden; text-overflow: ellipsis; }
  .row.win .rrole { color: var(--hc-fire); font-weight: 600; }
  .row.along .rrole { color: var(--hc-heat); }
  .row.paused .rrole { color: var(--hc-heat); }
  .row.away .rrole { color: var(--secondary-text-color); }
  /* Waiting: below target, but nothing heats it; calmer than Calls for heat. */
  .row.waiting .rrole { opacity: .7; }
  /* Room temperature is the main reading: larger and bolder than the target. */
  .rcur { display: flex; align-items: center; justify-content: center; gap: 2px; font-size: 20px; font-weight: 600; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .rcur ha-icon { --mdi-icon-size: 16px; --mdc-icon-size: 16px; color: var(--secondary-text-color); }
  .set { display: flex; align-items: center; gap: 2px; }
  .adj { width: 28px; height: 28px; border-radius: 8px; background: var(--hc-soft); color: var(--primary-text-color); }
  .adj ha-icon { --mdc-icon-size: 18px; }
  .adj:active:not(:disabled) { transform: scale(.92); }
  .rtgt { font-size: 14px; font-weight: 500; min-width: 46px; text-align: center; color: var(--primary-text-color); }
  .row.off .rtgt, .row.paused .rtgt { opacity: .4; }
  .row.pending .rtgt { color: var(--hc-heat); opacity: 1; }
  .mode { width: 32px; height: 32px; border-radius: 50%; background: var(--hc-soft); color: var(--secondary-text-color); }
  .mode ha-icon { --mdc-icon-size: 18px; }
  .row.heat .mode { background: var(--hc-heat); color: #fff; }
  /* Heats along only (Drives the heat source off): on, but never fires the boiler, so a ring instead of a filled button. */
  .row.follows .mode, #hmode.follows { background: transparent; color: var(--hc-heat); box-shadow: inset 0 0 0 2px var(--hc-heat); }
  .row.paused .mode { background: var(--hc-soft); color: var(--hc-heat); opacity: 1; cursor: pointer; }
  .row.unavailable { opacity: .45; }
  /* One room: its Heat/Off sits in the header, the row loses that column. */
  #hmode { display: none; flex: none; }
  .single #hmode { display: flex; }
  .single .rgrid { grid-template-columns: minmax(0,3fr) minmax(56px,2fr) auto; }
  .single .row .mode { display: none; }
  #hmode.heat { background: var(--hc-heat); color: #fff; }
  #hmode.paused { background: var(--hc-soft); color: var(--hc-heat); opacity: 1; cursor: pointer; }
  .empty { font-size: 13px; color: var(--secondary-text-color); padding: 4px 2px; }

  @keyframes shower {
    0%   { clip-path: inset(0 0 45% 0); }
    100% { clip-path: inset(0 0 0 0); }
  }
  @keyframes drop {
    0%   { transform: translateY(0)   rotate(45deg) scale(.3); opacity: 0; }
    25%  { transform: translateY(0)   rotate(45deg) scale(1);  opacity: 1; }
    100% { transform: translateY(9px) rotate(45deg) scale(1);  opacity: 0; }
  }
  @keyframes drip {
    0%   { transform: translateY(-2px); opacity: .5; }
    60%  { transform: translateY(1px);  opacity: 1;  }
    100% { transform: translateY(2px);  opacity: .5; }
  }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .75; } }
  @keyframes flicker {
    0%   { transform: rotate(-1.5deg) scaleY(1);    opacity: .9; }
    20%  { transform: rotate(1.8deg)  scaleY(1.12); opacity: 1;  }
    40%  { transform: rotate(-.8deg)  scaleY(.94);  opacity: .8; }
    60%  { transform: rotate(1.2deg)  scaleY(1.08); opacity: 1;  }
    80%  { transform: rotate(-1.8deg) scaleY(.97);  opacity: .85;}
    100% { transform: rotate(-1.5deg) scaleY(1);    opacity: .9; }
  }
  @media (prefers-reduced-motion: reduce) { .burning #flame, .dhw #flame, #fault, #drop { animation: none !important; } .coldwater #flame { clip-path: none; } .coldwater #drip { display: none; } }
  /* Narrow card (phone, small grid cell): room name and role get the space. */
  @container (max-width: 360px) { .rgrid { gap: 4px; } .rcur { font-size: 18px; } .rcur ha-icon { display: none; } }
`;

class HeatingControlCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._rows = new Map(); // entity_id -> { el, refs, pending, timer, clear }
    this._rowKey = "";
  }

  static getConfigElement() {
    return document.createElement("heating-control-card-editor");
  }

  static getStubConfig() {
    return {};
  }

  setConfig(config) {
    const c = { ...DEFAULTS, ...(config || {}) };
    // Keys of the old YAML setup (without the integration) do nothing anymore.
    const old = ["climate", "name", "paused", "heating_area"].filter((k) => c[k] !== undefined);
    if (old.length)
      console.warn(
        `heating-control-card: ${old.join(", ")} belonged to the YAML setup and are ignored. The card shows the rooms of Cloudless Multiroom Thermostat.`,
      );
    if (c.thermostats && !Array.isArray(c.thermostats)) throw new Error("thermostats must be a list");
    if (c.colors != null && (typeof c.colors !== "object" || Array.isArray(c.colors)))
      throw new Error("colors must be a map, e.g. hot_water: orange");
    this._config = c;
    this._own = { ...config };
    this._applyColors(c.colors || {});
    this._rows.forEach((r) => {
      clearTimeout(r.timer);
      clearTimeout(r.clear);
    });
    this._rows.clear();
    this._rowKey = "";
    this._build();
    if (this._hass) this._update();
  }

  set hass(hass) {
    this._hass = hass;
    this._boilerFromIntegration();
    this._update();
  }

  // Inline custom properties on the host beat the :host defaults.
  _applyColors(colors) {
    Object.keys(colors).forEach((k) => {
      if (!COLORS[k])
        console.warn(`heating-control-card: unknown colors key "${k}". Known: ${Object.keys(COLORS).join(", ")}`);
    });
    Object.entries(COLORS).forEach(([k, [v]]) => {
      const val = cssColor(colors[k]);
      if (val) this.style.setProperty(v, val);
      else this.style.removeProperty(v);
    });
  }

  getCardSize() {
    return 2 + this._rooms().length;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  _build() {
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div id="fault"><ha-icon icon="mdi:alert-octagon"></ha-icon><div>Boiler fault<small>The boiler reports a fault. Check its display; heating may not work.</small></div></div>
        <div class="head">
          <button class="icon" id="icon" title="Boiler"><ha-icon id="flame" icon="mdi:fire-off"></ha-icon><span id="drip"></span></button>
          <div class="htext" id="htext">
            <div class="title" id="title"></div>
            <div class="winner" id="winner"></div>
            <div class="sub" id="sub"></div>
            <div class="flowline" id="flowline"><ha-icon id="drop" icon="mdi:water"></ha-icon><span id="flowText"></span></div>
          </div>
          <button class="mode" id="hmode"><ha-icon id="hmicon" icon="mdi:radiator-off"></ha-icon></button>
        </div>
        <div class="pills" id="pills">
          <button class="pill" id="spill"><ha-icon icon="mdi:clock-outline"></ha-icon><span id="spillText">Schedule</span></button>
          <button class="pill" id="gpill"><ha-icon icon="mdi:account-plus-outline"></ha-icon><span id="gpillText">Guest mode</span></button>
        </div>
        <div class="note shadown" id="shadown" role="button"><ha-icon icon="mdi:eye-outline"></ha-icon><span id="shadownText"></span></div>
        <div class="note" id="nosched"><ha-icon icon="mdi:alert"></ha-icon><span id="noschedText"></span></div>
        <div class="note" id="sched"><ha-icon icon="mdi:calendar-clock"></ha-icon><span>Central heating switch is off</span></div>
        <div class="note" id="warn"><ha-icon icon="mdi:alert"></ha-icon><span id="warnText"></span></div>
        <div class="tabs" id="tabs" role="tablist">
          ${TABS.map(([v, name]) => `<button role="tab" class="tab${v === "rooms" ? " on" : ""}" data-v="${v}">${name}</button>`).join("")}
        </div>
        <div class="rooms" id="rooms"></div>
        <div class="todayv" id="todayv"></div>
        <div class="weekv" id="weekv"></div>
        <div class="shadowv" id="shadowv"></div>
        <div class="learnv" id="learnv"></div>
        <div class="boilv" id="boilv"></div>
      </ha-card>`;
    const $ = (id) => this.shadowRoot.getElementById(id);
    this._el = {
      card: this.shadowRoot.querySelector("ha-card"),
      title: $("title"),
      winner: $("winner"),
      sub: $("sub"),
      flame: $("flame"),
      hmode: $("hmode"),
      hmicon: $("hmicon"),
      flowline: $("flowline"),
      flowText: $("flowText"),
      sched: $("sched"),
      warn: $("warn"),
      warnText: $("warnText"),
      rooms: $("rooms"),
      pills: $("pills"),
      spill: $("spill"),
      spillText: $("spillText"),
      gpill: $("gpill"),
      gpillText: $("gpillText"),
      nosched: $("nosched"),
      noschedText: $("noschedText"),
      tabs: $("tabs"),
      weekv: $("weekv"),
      todayv: $("todayv"),
      learnv: $("learnv"),
      boilv: $("boilv"),
      shadowv: $("shadowv"),
      shadown: $("shadown"),
      shadownText: $("shadownText"),
    };
    this._view = "rooms";
    this.shadowRoot.querySelectorAll(".tab").forEach((t) =>
      t.addEventListener("click", () => {
        this._view = t.dataset.v;
        this._update();
      }),
    );
    this._bindHead($);
  }

  // Taps on the header, pills and notes.
  _bindHead($) {
    $("spill").addEventListener("click", () => this._suspendTap());
    $("gpill").addEventListener("click", () => this._guestDialog());
    $("nosched").addEventListener("click", () => this._noSchedDialog());
    $("shadown").addEventListener("click", () => {
      this._view = "shadow";
      this._update();
    });
    $("icon").addEventListener("click", () => this._moreInfo(this._iconTarget));
    $("htext").addEventListener("click", () =>
      this._moreInfo(this._flowHead ? this._config.water_flow : this._winnerEntity),
    );
    $("fault").addEventListener("click", () => this._moreInfo(this._config.fault));
    $("hmode").addEventListener("click", () => this._single && this._modeTap(this._single));
    $("flowline").addEventListener("click", (ev) => {
      ev.stopPropagation();
      this._moreInfo(this._config.water_flow);
    });
    $("sched").addEventListener("click", () => this._moreInfo(this._config.ch_enabled));
    $("warn").addEventListener("click", () => this._moreInfo(this._config.pressure));
  }

  _state(id) {
    return id && this._hass ? this._hass.states[id] : undefined;
  }

  _on(id) {
    const s = this._state(id);
    return !!s && s.state === "on";
  }

  // Why a room is held off: "window", "away", "manual" or null.
  _pauseReason(room) {
    const s = this._state(room.entity);
    const reason = s && s.attributes.paused_reason;
    return reason ? String(reason) : null;
  }

  // The integration's role for a room, or null (unknown value, or a climate
  // listed by hand that is not an integration room): then the card works the
  // role out itself.
  _roleOf(room) {
    const s = this._state(room.entity);
    const role = s && s.attributes.role;
    return ROLES.includes(role) ? role : null;
  }

  // A room climate of the Cloudless Multiroom Thermostat integration.
  _isIntegration(entityId) {
    const ent = this._hass.entities && this._hass.entities[entityId];
    return !!ent && ent.platform === INTEGRATION;
  }

  // Configured rooms, else every room of the integration sorted by name.
  _rooms() {
    const c = this._config;
    if (!c || !this._hass) return [];
    let list;
    if (c.thermostats) {
      list = c.thermostats.map((t) => (typeof t === "string" ? { entity: t } : { ...t })).filter((t) => t.entity);
    } else {
      list = Object.keys(this._hass.states)
        .filter((id) => id.startsWith("climate.") && this._isIntegration(id))
        .map((entity) => ({ entity }));
    }
    list.forEach((t) => {
      const s = this._state(t.entity);
      // Named after the room itself (the climate's name), unless set here.
      t.label = t.name || (s && s.attributes.friendly_name) || t.entity;
    });
    if (!c.thermostats) list.sort((a, b) => a.label.localeCompare(b.label));
    return list;
  }

  // The header speaks for the whole house: it reads every room of the
  // integration, also the ones a `thermostats` list leaves
  // out, so a card that shows only the living room still says the boiler is
  // heating for the bedroom. The rows stay the listed rooms.
  _houseRooms(rooms) {
    if (!this._config.thermostats) return rooms;
    const listed = new Set(rooms.map((r) => r.entity));
    const extra = Object.keys(this._hass.states)
      .filter((id) => id.startsWith("climate.") && !listed.has(id) && this._isIntegration(id))
      .map((entity) => {
        const s = this._state(entity);
        const label = (s && s.attributes.friendly_name) || entity;
        return { entity, label };
      });
    return rooms.concat(extra);
  }

  // The rooms say themselves which one wins (is_winner).
  _winnerInfo(rooms) {
    const win = rooms.find((r) => {
      const s = this._state(r.entity);
      return s && s.attributes.is_winner === true;
    });
    if (!win) return { area: null, entity: null };
    const a = this._state(win.entity).attributes;
    return {
      area: win.label,
      entity: win.entity,
      target: num(a.effective_target ?? a.temperature),
      curr: num(a.current_temperature),
    };
  }

  _update() {
    if (!this._el || !this._hass) return;
    const rooms = this._rooms();
    const house = this._houseRooms(rooms);
    const b = this._boilerStatus();
    const w = this._winnerInfo(house);
    this._winnerEntity = w.entity;
    const h = this._houseStatus(house, b.chDisabled);

    this._el.title.textContent = this._config.title || "";
    this._headline(b, h, w);
    const flowing = this._flowStatus(b, w);
    const icon = this._headerIcon(b, flowing);
    this._el.flame.setAttribute("icon", icon);
    const coldIcon = icon === "mdi:water-pump";
    this._iconTarget = this._iconTargetFor(b, coldIcon);

    const scheduled = this._updatePills(house);
    this._updateViews(house, scheduled);
    this._updateNoSchedule(scheduled);
    this._updateWarnings(b, h.chOff);
    this._updateCardClasses(b, coldIcon);
    this._updateRooms(rooms, b);
  }

  // Boiler state from the configured entities.
  _boilerStatus() {
    const c = this._config;
    const x = this._burner();
    return {
      ...x,
      // On a combi a hot water run wins: the flame is then for the tap.
      heating: x.chActive && x.firing && !x.dhw,
      pumping: x.chActive && !x.firing && !x.dhw,
      mod: this._modulation(x.firing),
      chDisabled: isOffState(this._state(c.ch_enabled)),
      ...this._pressure(),
      fault: !x.offline && this._on(c.fault),
    };
  }

  _burner() {
    const c = this._config;
    const boilerState = this._state(c.boiler);
    const flameState = this._state(c.flame);
    const offline = isBad(boilerState) || isBad(flameState);
    const chActive = !offline && isOnState(boilerState);
    const dhw = !offline && this._on(c.hot_water);
    // Burner firing: the flame entity when there is one, else CH active.
    const firing = !offline && (flameState ? isOnState(flameState) : chActive || dhw);
    return { offline, chActive, dhw, firing, flameState };
  }

  _modulation(firing) {
    const modState = this._state(this._config.modulation);
    return firing && modState ? num(modState.state) : null;
  }

  // CH pressure and whether it is outside the configured range.
  _pressure() {
    const c = this._config;
    const pState = this._state(c.pressure);
    const p = pState ? parseFloat(pState.state) : NaN;
    return {
      p,
      lowP: !isNaN(p) && p < Number(c.pressure_min),
      highP: !isNaN(p) && c.pressure_max != null && p > Number(c.pressure_max),
    };
  }

  // What the rooms of the house ask for.
  _houseStatus(house, chDisabled) {
    const inHeat = house.filter((r) => {
      const s = this._state(r.entity);
      return s && s.state !== "off" && !BAD.includes(s.state);
    });
    const anyHeat = inHeat.length > 0;
    // Every room in heat held off by the integration (window, away, manual)
    const allPaused = anyHeat && inHeat.every((r) => this._pauseReason(r));
    // The integration turns the central heating enable switch off itself while
    // no room that drives the heat source is heating (all paused, or only rooms
    // that heat along). Only a switch that is off while such a room is heating
    // was turned off by something else, so only then say so.
    const drives = (r) => {
      const a = this._attrs(r.entity);
      return !(a.drives_heat_source === false || a.role === "waiting");
    };
    return {
      anyHeat,
      allPaused,
      awayAll: allPaused && inHeat.every((r) => this._pauseReason(r) === "away"),
      chOff: chDisabled && inHeat.some((r) => !this._pauseReason(r) && drives(r)),
      // Integration roles: a calling room asks for the heat source, a waiting
      // room does not (it only heats along), so only the first counts as demand.
      calling: inHeat.filter((r) => this._roleOf(r) === "calls_for_heat"),
      waiting: inHeat.filter((r) => this._roleOf(r) === "waiting"),
    };
  }

  // A room's attributes, {} when it has no state.
  _attrs(entityId) {
    const s = this._state(entityId);
    return s ? s.attributes : {};
  }

  // What the boiler is doing, for the status line.
  _activity(b) {
    const modText = b.mod !== null ? ` · ${Math.round(b.mod)}%` : "";
    if (b.offline) return "thermostat offline";
    if (b.heating) return `boiler heating${modText}`;
    if (b.pumping) return "boiler pumping";
    if (b.dhw) return `boiler on for hot water${b.firing ? modText : ""}`;
    return "boiler idle";
  }

  // The header's two lines: who calls for heat and what the boiler does.
  _headline(b, h, w) {
    const e = this._el;
    const activity = this._activity(b);
    if (b.fault) {
      e.winner.textContent = "Boiler fault";
      e.sub.textContent = w.area ? `Heating for ${w.area} may not work` : "Heating may not work";
    } else if (b.offline) {
      e.winner.textContent = "Thermostat offline";
      e.sub.textContent = w.area ? `${w.area} calls for heat · boiler status unknown` : "Boiler status unknown";
    } else if (w.area) {
      e.winner.textContent = w.area;
      const temps = w.curr !== null && w.target !== null ? `${fmt(w.curr)}° → ${fmt(w.target)}°` : "";
      e.sub.textContent = [temps, activity].filter(Boolean).join(" · ");
    } else {
      // No winner: either nothing is set to heat, or every room is at target.
      e.winner.textContent = idleHeadline(b, h);
      e.sub.textContent = idleSub(h, activity);
    }
  }

  // Water flow: nothing at 0, unavailable or without the option. Returns whether water flows.
  _flowStatus(b, w) {
    const e = this._el;
    const flowState = this._state(this._config.water_flow);
    const flow = flowState ? num(flowState.state) : null;
    const flowing = flow !== null && flow > 0;
    // Hot during a hot water run, else cold; offline we cannot tell. With no
    // winning room (and no offline or fault text) the flow takes the status
    // line, else it is a small line under the temperatures.
    const flowText = flowing ? `${waterKind(b)} at ${flow.toFixed(1)} L/min` : "";
    // The flow takes the status line only when nothing else says something there
    this._flowHead = flowing && !(b.offline || b.fault || w.area);
    if (this._flowHead) e.winner.textContent = flowText;
    this._flowLine(flowing && !this._flowHead, b.dhw, flowText);
    return flowing;
  }

  // The small flow line under the temperatures.
  _flowLine(show, hot, text) {
    const e = this._el;
    e.flowline.classList.toggle("show", show);
    e.flowline.classList.toggle("hot", show && hot);
    e.flowText.textContent = show ? text : "";
  }

  _headerIcon(b, flowing) {
    const icons = [
      [b.offline, "mdi:lan-disconnect"],
      [b.fault, "mdi:alert-octagon"],
      [b.lowP || b.highP, "mdi:fire-alert"],
      [b.heating, "mdi:fire"],
      [b.pumping, "mdi:pump"],
      [b.dhw, "mdi:shower-head"],
      [flowing, "mdi:water-pump"],
    ];
    const hit = icons.find(([when]) => when);
    return hit ? hit[1] : "mdi:fire-off";
  }

  // The entity the header icon opens.
  _iconTargetFor(b, coldIcon) {
    const c = this._config;
    if (b.offline) return c.boiler;
    if (b.fault) return c.fault;
    if (b.dhw) return c.hot_water;
    if (coldIcon) return c.water_flow;
    return c.flame && b.flameState ? c.flame : c.boiler;
  }

  // Schedule and guest pills. Returns the rooms with a schedule state.
  _updatePills(house) {
    const e = this._el;
    const scheduled = house.filter((r) => this._attrs(r.entity).schedule_state !== undefined);
    const suspended = scheduled.some((r) => this._attrs(r.entity).schedules_suspended === true);
    e.spill.style.display = scheduled.length ? "" : "none";
    e.spill.classList.toggle("susp", suspended);
    e.spill.querySelector("ha-icon").setAttribute("icon", suspended ? "mdi:pause" : "mdi:clock-outline");
    e.spillText.textContent = suspended ? "Suspended" : "Schedule";
    e.spill.setAttribute(
      "aria-label",
      suspended ? "Schedules suspended, tap to resume" : "Schedules on, tap to suspend",
    );
    this._guest = this._guestEntity();
    const gs = this._state(this._guest);
    e.gpill.style.display = gs ? "" : "none";
    const guestOn = !!gs && gs.state === "on";
    e.gpill.classList.toggle("on", guestOn);
    e.gpillText.textContent = this._guestText(gs, guestOn);
    e.pills.style.display = scheduled.length || gs ? "" : "none";
    return scheduled;
  }

  _guestText(gs, guestOn) {
    if (!guestOn) return "Guest mode";
    return gs.attributes.until ? `Guest · until ${this._when(gs.attributes.until)}` : "Guest · on";
  }

  // Views: Rooms, Week and Today once a room has schedules, Learning with the learning features on.
  _updateViews(house, scheduled) {
    const e = this._el;
    const learn = this._learningEntities();
    const shadow = this._shadowEntity();
    this._updateShadowNote(shadow);
    const shown = {
      rooms: true,
      shadow: !!shadow,
      today: !!scheduled.length,
      week: !!scheduled.length,
      learning: !!learn.progress,
      boiler: this._boilerEntities().length > 0,
    };
    e.tabs.style.display = shown.shadow || shown.today || shown.learning || shown.boiler ? "" : "none";
    if (!shown[this._view]) this._view = "rooms";
    this.shadowRoot.querySelectorAll(".tab").forEach((t) => {
      t.style.display = shown[t.dataset.v] ? "" : "none";
      t.classList.toggle("on", t.dataset.v === this._view);
      t.setAttribute("aria-selected", t.dataset.v === this._view ? "true" : "false");
    });
    const boxes = {
      rooms: e.rooms,
      shadow: e.shadowv,
      today: e.todayv,
      week: e.weekv,
      learning: e.learnv,
      boiler: e.boilv,
    };
    Object.entries(boxes).forEach(([v, box]) => (box.style.display = this._view === v ? "" : "none"));
    const renders = {
      shadow: () => this._renderShadow(shadow),
      learning: () => this._renderLearning(learn),
      boiler: () => this._renderBoiler(),
      week: () => this._renderWeek(scheduled),
      today: () =>
        this._renderToday(
          house.filter((r) => this._state(r.entity) && this._state(r.entity).attributes.schedule_state !== undefined),
        ),
    };
    if (renders[this._view]) renders[this._view]();
  }

  _updateNoSchedule(scheduled) {
    const e = this._el;
    const none = scheduled.filter((r) => this._state(r.entity).attributes.schedule_state === "none");
    e.nosched.classList.toggle("show", none.length > 0);
    e.noschedText.textContent = none.length
      ? `${none.length === 1 ? "1 room" : `${none.length} rooms`} without a schedule · holds ${fmt(num(this._state(none[0].entity).attributes.temperature) ?? 15, 0)}°`
      : "";
  }

  _updateWarnings(b, chOff) {
    const e = this._el;
    const c = this._config;
    e.sched.classList.toggle("show", chOff);
    e.warn.classList.toggle("show", b.lowP || b.highP);
    e.warnText.textContent = b.lowP
      ? `Low CH pressure: ${fmt(b.p)} bar (min ${fmt(c.pressure_min)})`
      : b.highP
        ? `High CH pressure: ${fmt(b.p)} bar (max ${fmt(c.pressure_max)})`
        : "";
  }

  _updateCardClasses(b, coldIcon) {
    const cls = this._el.card.classList;
    cls.toggle("burning", b.heating);
    cls.toggle("dhw", b.dhw);
    cls.toggle("pumping", b.pumping);
    cls.toggle("alert", b.lowP || b.highP);
    cls.toggle("offline", b.offline);
    cls.toggle("fault", b.fault);
    cls.toggle("flowhead", this._flowHead);
    cls.toggle("coldwater", coldIcon);
  }

  // Rows: rebuild only when the set of rooms changes, else update in place.
  _updateRooms(rooms, b) {
    const visible = rooms.filter((r) => {
      if (this._config.show_off !== false) return true;
      const s = this._state(r.entity);
      return !s || s.state !== "off" || r.entity === this._winnerEntity;
    });
    const key = visible.map((r) => `${r.entity}|${r.label}`).join(",");
    if (key !== this._rowKey) this._buildRows(visible, key);
    const ctx = { heating: b.heating, pumping: b.pumping, offline: b.offline, winner: this._winnerEntity };
    visible.forEach((r) => this._updateRow(r, ctx));
    this._single = visible.length === 1 ? visible[0].entity : null;
    this._el.card.classList.toggle("single", !!this._single);
    if (this._single) this._mirrorSingle();
  }

  // One room: mirror its Heat/Off button into the header.
  _mirrorSingle() {
    const e = this._el;
    const f = this._rows.get(this._single).refs;
    e.hmicon.setAttribute("icon", f.micon.getAttribute("icon"));
    e.hmode.title = f.mode.title;
    e.hmode.disabled = f.mode.disabled;
    e.hmode.classList.toggle("heat", f.row.classList.contains("heat"));
    e.hmode.classList.toggle("paused", f.row.classList.contains("paused"));
    e.hmode.classList.toggle("follows", f.row.classList.contains("follows"));
  }

  _buildRows(rooms, key) {
    const box = this._el.rooms;
    const keep = new Set(rooms.map((r) => r.entity));
    this._rows.forEach((r, id) => {
      if (!keep.has(id)) {
        clearTimeout(r.timer);
        clearTimeout(r.clear);
        this._rows.delete(id);
      }
    });
    box.innerHTML = rooms.length ? "" : `<div class="empty">No rooms found</div>`;
    rooms.forEach((room) => {
      const row = document.createElement("div");
      row.className = "row";
      row.innerHTML = `
        <div class="rgrid">
          <div class="rinfo">
            <div class="rname">${esc(room.label)}</div>
            <div class="rrole"><ha-icon class="ricon" icon="mdi:fire"></ha-icon><span class="rtext"></span></div>
            <div class="rsched"><ha-icon class="sicon" icon="mdi:clock-outline"></ha-icon><span class="stext"></span></div>
          </div>
          <div class="rcur" title="Room temperature"><ha-icon icon="mdi:thermometer"></ha-icon><span class="rcurv"></span></div>
          <div class="set">
            <button class="adj down" title="Lower"><ha-icon icon="mdi:minus"></ha-icon></button>
            <div class="rtgt"></div>
            <button class="adj up" title="Raise"><ha-icon icon="mdi:plus"></ha-icon></button>
          </div>
          <button class="mode"><ha-icon class="micon" icon="mdi:radiator-off"></ha-icon></button>
        </div>
        <div class="strip"></div>
        <div class="nsbox">
          <p>Targets can't be changed until this room has a schedule, or you take it over yourself.</p>
          <div class="nsbtns"><button class="btn primary make">Make schedule</button><button class="btn mine">Scheduling off</button></div>
        </div>`;
      const q = (s) => row.querySelector(s);
      const refs = {
        row,
        ricon: q(".ricon"),
        rtext: q(".rtext"),
        cur: q(".rcurv"),
        tgt: q(".rtgt"),
        up: q(".up"),
        down: q(".down"),
        mode: q(".mode"),
        micon: q(".micon"),
        sched: q(".rsched"),
        sicon: q(".sicon"),
        stext: q(".stext"),
        strip: q(".strip"),
      };
      const prev = this._rows.get(room.entity);
      const state = {
        refs,
        pending: prev ? prev.pending : null,
        timer: prev ? prev.timer : null,
        clear: prev ? prev.clear : null,
        room,
      };
      this._rows.set(room.entity, state);
      q(".rinfo").addEventListener("click", () => this._moreInfo(room.entity));
      holdRepeat(refs.up, () => this._adjust(room.entity, 1));
      holdRepeat(refs.down, () => this._adjust(room.entity, -1));
      refs.mode.addEventListener("click", () => this._modeTap(room.entity));
      refs.tgt.addEventListener("click", () => this._targetTap(room.entity));
      refs.sched.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const a = (this._state(room.entity) || {}).attributes || {};
        if (["active", "suspended", "off"].includes(a.schedule_state) && a.schedule) this._editor(room.entity);
      });
      q(".make").addEventListener("click", () => this._makeDialog(room.entity));
      q(".mine").addEventListener("click", () =>
        this._call(INTEGRATION, "set_schedule", { entity_id: room.entity, scheduling: "off" }),
      );
      box.appendChild(row);
    });
    this._rowKey = key;
  }

  _updateRow(room, ctx) {
    const r = this._rows.get(room.entity);
    if (!r) return;
    r.room = room;
    const st = this._rowState(r, room, ctx);
    const { role, icon, along } = rowRole(st, ctx);
    // Heats along only: on, but it never starts the boiler itself
    const shown = st.follows && role === "Reached" ? "Reached · heats along only" : role;
    this._rowText(r.refs, st, shown, icon);
    this._rowSchedule(r.refs, st);
    this._rowButtons(r.refs, st);
    this._rowClasses(r, st, { along, waiting: role === "Waiting for heat" });
  }

  // Everything a room row shows, worked out from the room's state.
  _rowState(r, room, ctx) {
    const s = this._state(room.entity);
    const unavailable = isBad(s) || !s;
    const a = s ? s.attributes : {};
    const isOff = !unavailable && s.state === "off";
    // A paused room stays editable: the integration keeps its target.
    const reason = this._pauseReason(room);
    const paused = !!reason && !isOff;
    settlePending(r, a);
    return {
      a,
      unavailable,
      isOff,
      reason,
      paused,
      target: this._rowTarget(r, a, isOff),
      ...tempRange(a),
      below: isBelow(a),
      isWinner: ctx.winner === room.entity,
      // The integration's role when it sends one, else worked out here.
      own: this._roleOf(room),
      follows: !unavailable && !isOff && !paused && a.drives_heat_source === false,
    };
  }

  // An off room shows where + starts: its room temperature, or with a schedule what that says.
  _rowTarget(r, a, isOff) {
    if (r.pending !== null) return r.pending;
    return isOff ? this._offTarget(r.room, a) : a.temperature;
  }

  _rowText(f, st, role, icon) {
    f.rtext.textContent = role;
    f.ricon.setAttribute("icon", icon);
    f.cur.textContent = `${fmt(st.a.current_temperature)}°`;
    f.tgt.textContent = `${fmt(st.target)}°`;
    f.micon.setAttribute("icon", st.isOff ? "mdi:radiator-off" : "mdi:radiator");
    f.mode.title = st.isOff
      ? "Turn heating on"
      : st.follows
        ? "Heats along only: never starts the boiler. Tap to turn heating off"
        : "Turn heating off";
  }

  _rowSchedule(f, st) {
    const a = st.a;
    const sched = decisionLine(a) || this._schedLine(a, !st.isOff);
    f.sched.classList.toggle("show", !!sched);
    f.sched.className = `rsched${sched ? ` show ${sched.cls}` : ""}`;
    f.stext.textContent = sched ? sched.text : "";
    f.sicon.setAttribute("icon", sched ? sched.icon : "mdi:clock-outline");
    this._strip(f.strip, a);
    const noSchedule = ["none", "blocked"].includes(a.schedule_state);
    const scheduledRoom = a.schedule_state === "active" || a.schedule_state === "suspended";
    f.tgt.classList.toggle("tap", !noSchedule && !st.unavailable);
    f.tgt.title = noSchedule ? "" : scheduledRoom ? "Keep this until…" : "Set the temperature and for how long";
  }

  // An off room can always be raised: above the room temperature turns it on
  _rowButtons(f, st) {
    const locked = st.unavailable || ["none", "blocked"].includes(st.a.schedule_state);
    const target = num(st.target);
    f.down.disabled = locked || st.isOff || target === null || target <= st.min;
    f.up.disabled = locked || target === null || target >= st.max;
    f.mode.disabled = st.unavailable;
  }

  _rowClasses(r, st, { along, waiting }) {
    const cls = r.refs.row.classList;
    const on = !st.isOff && !st.unavailable;
    cls.toggle("win", st.isWinner && !st.paused && on);
    cls.toggle("along", along);
    cls.toggle("waiting", waiting);
    cls.toggle("heat", on);
    cls.toggle("follows", st.follows);
    cls.toggle("off", st.isOff);
    cls.toggle("paused", st.paused);
    cls.toggle("away", st.paused && st.reason === "away");
    cls.toggle("pending", r.pending !== null);
    cls.toggle("unavailable", st.unavailable);
    cls.toggle("nosched", st.a.schedule_state === "none");
    cls.toggle("manual", !!st.a.override || !!st.a.manual);
  }

  // The schedule line under a room's role: { text, icon, cls } or null (a room without schedules).
  _schedLine(a, on = true) {
    const st = a.schedule_state;
    if (st === undefined) return null;
    const P = presetMap(a);
    const name = (id) => (P[id] ? P[id].name : id);
    if (st === "none") return { text: `No schedule · holds ${degrees(a.temperature)}`, icon: "mdi:alert", cls: "none" };
    if (st === "blocked")
      return { text: `Schedules can't be read · holds ${degrees(a.temperature)}`, icon: "mdi:alert", cls: "none" };
    if (st === "off") return this._manualLine(a.manual, on, name);
    if (st === "suspended")
      return { text: `Suspended · holds ${degrees(a.temperature)}`, icon: "mdi:pause", cls: "susp" };
    if (a.override) return this._overrideLine(a.override, name);
    if (a.sun_assist) return sunLine(a, name);
    return presetLine(a, P, name);
  }

  // Scheduling off: the room is the user's, maybe with a change by hand that ends.
  _manualLine(m, on, name) {
    if (!m) return { text: "Scheduling off · you control it", icon: "mdi:account-cog-outline", cls: "mine" };
    // A change by hand ends and the room goes back to how it was
    // Short enough for a phone row: the hand icon says by hand, the target shows the value
    const back = m.restore.on ? (m.restore.preset ? name(m.restore.preset) : degrees(m.restore.target)) : "Off";
    const text = m.until
      ? `${on ? "Until" : "Off until"} ${this._when(m.until)}, then ${back}`
      : `${on ? "By hand" : "Off"} until you change it`;
    return { text, icon: "mdi:hand-back-right-outline", cls: "manual" };
  }

  _overrideLine(o, name) {
    const what = o.preset ? name(o.preset) : `Manual ${degrees(o.target)}`;
    const until = o.until ? `until ${this._when(o.until)}` : "until you change it";
    return {
      text: `${what} ${until}${o.keep_when_away ? " · stays when away" : ""}`,
      icon: "mdi:hand-back-right-outline",
      cls: "manual",
    };
  }

  // Today strip: the schedule's blocks in preset colours, the change by hand
  // (hatched) and the sun assist wait on top, and a now marker.
  _strip(el, a) {
    const blocks = a.schedule_state ? todayBlocks(a.schedule) : [];
    el.classList.toggle("show", blocks.length > 0);
    if (!blocks.length) {
      el.innerHTML = "";
      return;
    }
    const P = presetMap(a);
    const now = new Date();
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const pct = (m) => `${(Math.max(0, Math.min(1440, m)) / 1440) * 100}%`;
    const box = (from, to, cls, bg = "") =>
      `<i class="${cls}" style="left:${pct(from)};width:${pct(to - from)}${bg ? `;background:${bg}` : ""}"></i>`;
    let html = blocks
      .map(([from, to, p]) => {
        // A preset the room doesn't use means Off there
        const notUsed = p !== "off" && P[p] && P[p].temperature === null;
        return box(from, to, "blk", esc(notUsed ? P.off.color : (P[p] || P.off).color));
      })
      .join("");
    const untilMin = (iso) => {
      if (!iso) return 1440;
      const d = new Date(iso);
      return d.toDateString() === now.toDateString() ? d.getHours() * 60 + d.getMinutes() : 1440;
    };
    if (a.override) html += box(nowMin, untilMin(a.override.until), "over");
    else if (a.sun_assist) html += box(nowMin, untilMin(a.sun_assist.check_at), "sunwait");
    html += `<i class="now" style="left:${pct(nowMin)}"></i>`;
    el.innerHTML = html;
  }

  _when(iso) {
    const d = new Date(iso);
    if (isNaN(d.getTime())) return "";
    const today = new Date();
    if (d.toDateString() === today.toDateString()) return hhmm(iso);
    return `${d.toLocaleDateString(undefined, { weekday: "short" })} ${hhmm(iso)}`;
  }

  // The integration's guest mode switch (only there with the Guest mode feature on).
  _guestEntity() {
    const ents = this._hass.entities || {};
    const id = Object.keys(ents).find(
      (k) => k.startsWith("switch.") && ents[k].platform === INTEGRATION && ents[k].translation_key === "guest_mode",
    );
    return id || null;
  }

  // A service call whose refusal (a room without a schedule, say) is shown.
  // True when it went through.
  async _call(domain, service, data) {
    try {
      await this._hass.callService(domain, service, data);
      return true;
    } catch (err) {
      const ev = new Event("hass-notification", { bubbles: true, composed: true });
      ev.detail = { message: (err && err.message) || String(err) };
      this.dispatchEvent(ev);
      return false;
    }
  }

  _suspendTap() {
    const anyRoom = this._houseRooms(this._rooms()).find((r) => {
      const s = this._state(r.entity);
      return s && s.attributes.schedule_state !== undefined;
    });
    const susp = !!anyRoom && this._state(anyRoom.entity).attributes.schedules_suspended === true;
    this._call(INTEGRATION, susp ? "resume_schedules" : "suspend_schedules", {});
  }

  // ------------------------------------------------------- learning view
  // The integration's learning entities by LEARN_KEYS name (none without the learning features).
  // The Shadow report sensor: only there in shadow mode (#282).
  _shadowEntity() {
    const ents = this._hass.entities || {};
    return (
      Object.keys(ents).find(
        (k) => ents[k].platform === INTEGRATION && ents[k].translation_key === "shadow_report" && this._state(k),
      ) || null
    );
  }

  _updateShadowNote(entityId) {
    const s = entityId && this._state(entityId);
    const e = this._el;
    e.shadown.classList.toggle("show", !!s);
    e.shadownText.textContent = s
      ? `Shadow mode, day ${s.state} of your trial: nothing is controlled. Tap for the report.`
      : "";
  }

  _renderShadow(entityId) {
    const s = this._state(entityId);
    const key = JSON.stringify(s && [s.state, s.attributes]);
    if (key === this._shadowKey) return;
    this._shadowKey = key;
    this._el.shadowv.innerHTML = this._shadowReport(s.attributes);
    this._el.shadowv
      .querySelectorAll("[data-e]")
      .forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
  }

  // Minutes as "1 h 05 min".
  _dur(m) {
    const v = Math.round(num(m) || 0);
    return v >= 60 ? `${Math.floor(v / 60)} h ${pad(v % 60)} min` : `${v} min`;
  }

  // A difference in minutes as "would start 40 min earlier".
  _diffText(m, verb) {
    if (m === null || m === undefined) return null;
    if (m === 0) return `would ${verb} at the same time`;
    return `would ${verb} ${this._dur(Math.abs(m))} ${m < 0 ? "earlier" : "later"}`;
  }

  _whenRange(f) {
    const d = new Date(f.start);
    const day = isNaN(d.getTime())
      ? ""
      : d.toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
    return `${day} ${f.start.slice(11, 16)} to ${f.end.slice(11, 16)}`;
  }

  _shadowRoom(r) {
    const measured = [];
    if (r.miss_min) measured.push(`${this._dur(r.miss_min)} below target`);
    if (r.over_min) measured.push(`${this._dur(r.over_min)} over target, up to ${fmt(r.over_max)}°`);
    if (r.off_heat_min) measured.push(`${this._dur(r.off_heat_min)} heated while off`);
    const compared = r.trv_diff_min
      ? `TRV target different for ${this._dur(r.trv_diff_min)}`
      : "TRV targets as it would set them";
    return `<div class="srow"><b>${esc(r.name)}</b><span>${esc(measured.join(" · ") || "No comfort misses or overshoot")}<small>${esc(compared)}</small></span></div>`;
  }

  _shadowHouse(house, from, estimates) {
    if (!from)
      return `<div class="srow"><b>House</b><span>No sensor says when your heating is on, so only room temperatures are compared.<small>Add a flame or CH active sensor on the learning page, or use a thermostat that reports when it heats.</small></span></div>`;
    const parts = [`Heating on ${this._dur(house.actual_min)}, it would have asked for ${this._dur(house.shadow_min)}`];
    if (house.starts_per_hour !== null && house.starts_per_hour !== undefined)
      parts.push(`${house.starts} burner starts, ${fmt(house.starts_per_hour)} an hour`);
    const sub = [];
    if (house.closed_valves_min) sub.push(`${this._dur(house.closed_valves_min)} into closed valves`);
    if (house.nobody_home_min) sub.push(`${this._dur(house.nobody_home_min)} with nobody home`);
    const timing = [this._diffText(house.start_diff_min, "start"), this._diffText(house.stop_diff_min, "stop")].filter(
      Boolean,
    );
    if (timing.length) sub.push(`On average it ${timing.join(" and ")}`);
    sub.push(this._shadowEstimate(house.estimate, estimates));
    return `<div class="srow"><b>House</b><span>${esc(parts.join(" · "))}${sub.length ? `<small>${esc(sub.join(" · "))}</small>` : ""}</span></div>`;
  }

  // Level 3, always called an estimate: only once gas per degree-day is proven.
  _shadowEstimate(est, ready) {
    if (!ready) return "Gas estimate once gas per degree-day is proven";
    if (!est) return "Gas estimate after an hour of heating with a gas meter";
    const d = num(est.difference_m3) || 0;
    const what = d === 0 ? "the same gas" : `${fmt(Math.abs(d))} m³ ${d < 0 ? "less" : "more"} gas`;
    return `Estimate: about ${what}, from your ${fmt(est.m3_per_hour, 2)} m³ per hour of heating`;
  }

  // Today per quarter of an hour: what it would heat on top, what your heating heated below.
  _shadowToday(today, names) {
    const keys = Object.keys(today || {});
    if (!keys.length) return "";
    const order = ["_house", ...keys.filter((k) => k !== "_house")].filter((k) => today[k]);
    const row = (k) => {
      const cells = today[k]
        .map(([would, did], i) =>
          [
            would
              ? `<rect class="sw" x="${i}" y="0" width="1" height="4" opacity="${fmt(Math.min(would / 15, 1), 2)}"/>`
              : "",
            did
              ? `<rect class="sd" x="${i}" y="5" width="1" height="4" opacity="${fmt(Math.min(did / 15, 1), 2)}"/>`
              : "",
          ].join(""),
        )
        .join("");
      const name = k === "_house" ? "House" : names[k] || k;
      return `<div class="srow"><b>${esc(name)}</b><svg class="sstrip" viewBox="0 0 96 9" preserveAspectRatio="none">${cells}</svg></div>`;
    };
    return `<div class="lsec"><h4>Today</h4>${order.map(row).join("")}<div class="srow"><b></b><small class="snote"><span class="skey sw"></span>would heat <span class="skey sd"></span>your heating heated</small></div></div>`;
  }

  _shadowWould(list) {
    const would = (list || []).slice(-8).reverse();
    if (!would.length) return `<div class="srow"><b></b><span>Nothing yet</span></div>`;
    return would
      .map(
        (x) =>
          `<div class="srow" role="button" data-e="${esc(x.entity_id)}"><b>${esc(hhmm(x.at))}</b><span>${esc(x.entity_id)} · ${esc(String(x.value))}</span></div>`,
      )
      .join("");
  }

  // Before Control: what is still missing, or ready (#312)
  _shadowReadiness(r) {
    if (!r) return "";
    const texts = {
      no_heating_sensor:
        "Nothing says when your heating is on: add a CH active or burner flame sensor on the learning page",
      learning_off: "The learning features are off: switch them on, so warm-ups are learned",
    };
    if (r.ready) {
      return `<div class="lsec"><h4>Ready for Control</h4><div class="srow"><b></b><span>Every room has learned its warm-up. Switch to Control in the Repairs of Home Assistant, or in the system's options.</span></div></div>`;
    }
    const rows = [
      ...(r.missing || []).map((k) => `<div class="srow"><b></b><span>${esc(texts[k] || k)}</span></div>`),
      ...(r.rooms || []).map(
        (x) =>
          `<div class="srow"><b>${esc(x.room)}</b><span>${x.warm_ups} of ${r.needed} warm-ups learned</span></div>`,
      ),
    ].join("");
    return `<div class="lsec"><h4>Before Control</h4>${rows}</div>`;
  }

  _shadowReport(a) {
    const week = a.week || { house: {}, rooms: {} };
    const house = week.house || {};
    const rooms = Object.values(week.rooms || {});
    const flags = (a.flags || []).slice(-5).reverse();
    const flagRows = flags
      .map(
        (f) =>
          `<div class="srow"><b>${esc(this._whenRange(f))}</b><span>${esc(SHADOW_FLAGS[f.kind] || f.kind)}</span></div>`,
      )
      .join("");
    const wouldRows = this._shadowWould(a.would);
    const names = Object.fromEntries(Object.entries(week.rooms || {}).map(([k, r]) => [k, r.name]));
    return `
      <div class="lsec"><h4>Last ${house.days || 0} ${house.days === 1 ? "day" : "days"}, measured</h4>
        ${this._shadowHouse(house, a.heating_from, a.estimates)}${rooms.map((r) => this._shadowRoom(r)).join("")}</div>
      ${this._shadowReadiness(a.readiness)}
      ${this._shadowToday(a.today, names)}
      ${flags.length ? `<div class="lsec"><h4>Flags</h4>${flagRows}</div>` : ""}
      <div class="lsec"><h4>What it would have sent</h4>${wouldRows}</div>
      <div class="lsec"><small class="snote">Measured: what your current heating did. Nothing is sent while in shadow mode; switch to Control in the system's options.</small></div>`;
  }

  _learningEntities() {
    const ents = this._hass.entities || {};
    const out = {};
    Object.keys(ents).forEach((k) => {
      const key = ents[k].platform === INTEGRATION && LEARN_KEYS[ents[k].translation_key];
      if (key && k.startsWith(key === "events" ? "event." : "sensor.")) out[key] = k;
    });
    return out;
  }

  // The heating system's config entry, from the device of one of its entities (null: ask for the only one).
  _entryOf(entityId) {
    const ent = (this._hass.entities || {})[entityId];
    const dev = ent && ent.device_id && this._hass.devices && this._hass.devices[ent.device_id];
    const entries = (dev && dev.config_entries) || [];
    return entries.length === 1 ? entries[0] : null;
  }

  // The warm-ups of the last days, through get_learning_history. Fetched again after every learning
  // event and every change of the warm-up sensor, so a finished warm-up shows up.
  async _fetchHistory(L) {
    const data = { kind: "warm_ups", days: HISTORY_DAYS };
    const entry = this._entryOf(L.progress);
    if (entry) data.config_entry_id = entry;
    try {
      const res = await this._hass.callWS({
        type: "call_service",
        domain: INTEGRATION,
        service: "get_learning_history",
        service_data: data,
        return_response: true,
      });
      this._history = { records: (res && res.response && res.response.records) || [] };
    } catch (err) {
      this._history = { error: (err && err.message) || String(err) };
    }
    this._learnKey = null;
    if (this._view === "learning") this._renderLearning(this._learningEntities());
  }

  // Flow, return and flow setpoint the integration knows (the learning page, Flow from the integration),
  // for the options the card config leaves out; the card options still win (#343).
  _boilerFromIntegration() {
    if (!this._config || !this._hass) return;
    const ents = this._hass.entities || {};
    const winner = Object.keys(ents).find(
      (k) => ents[k].platform === INTEGRATION && ents[k].translation_key === "winner" && k.startsWith("sensor."),
    );
    const known = (winner && this._state(winner) && this._state(winner).attributes.boiler_entities) || {};
    BOILER_FROM_INTEGRATION.forEach((k) => {
      if (this._own[k] === undefined) this._config[k] = known[k] || DEFAULTS[k];
    });
  }

  // The boiler entities the Boiler view draws, that exist in Home Assistant (none: no Boiler view).
  _boilerEntities() {
    const c = this._config;
    if (!(num(c.history_hours) > 0)) return [];
    const keys = ["boiler", "flame", "hot_water", "flow_temp", "return_temp", "flow_setpoint", "modulation"];
    return [...new Set(keys.map((k) => c[k]).filter((id) => id && this._state(id)))];
  }

  // Hours shown: the period picked in the view, else history_hours.
  _boilerHours() {
    return this._boilerPick || num(this._config.history_hours);
  }

  // The boiler entities over the period, from the recorder. Fetched when the view opens, when the period
  // changes and every few minutes while it stays open.
  async _fetchBoiler(ids) {
    const end = Date.now();
    const start = end - this._boilerHours() * 3600000;
    this._boilerAt = end;
    const ask = (entityIds, attributes) =>
      entityIds.length
        ? this._hass.callWS({
            type: "history/history_during_period",
            start_time: new Date(start).toISOString(),
            end_time: new Date(end).toISOString(),
            entity_ids: entityIds,
            minimal_response: !attributes,
            no_attributes: !attributes,
            significant_changes_only: false,
          })
        : Promise.resolve({});
    // The rooms with their attributes: the role (drives, calls for heat, heats along) is one.
    const rooms = this._rooms().map((r) => r.entity);
    try {
      const [res, roomRes] = await Promise.all([ask(ids, false), ask(rooms, true)]);
      this._boilerHist = { start, end, data: res || {}, rooms: roomRes || {} };
    } catch (err) {
      this._boilerHist = { error: (err && err.message) || String(err) };
    }
    this._boilerKey = null;
    if (this._view === "boiler") this._renderBoiler();
  }

  _renderBoiler() {
    const ids = this._boilerEntities();
    const idsKey = JSON.stringify([ids, this._rooms().map((r) => r.entity), this._boilerHours()]);
    if (idsKey !== this._boilerIds || !this._boilerAt || Date.now() - this._boilerAt > BOILER_REFRESH_MS) {
      if (idsKey !== this._boilerIds) {
        this._boilerHist = null;
        this._boilerView = null;
      }
      this._boilerIds = idsKey;
      this._fetchBoiler(ids);
    }
    const key = JSON.stringify([
      idsKey,
      this._boilerHist && (this._boilerHist.end || this._boilerHist.error),
      this._boilerView,
    ]);
    if (key === this._boilerKey) return;
    this._boilerKey = key;
    const box = this._el.boilv;
    this._boilerHide = this._boilerHide || new Set();
    box.innerHTML = this._boilerPeriods() + this._boilerHtml();
    box
      .querySelectorAll("[data-e]:not(.bchart)")
      .forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
    this._bindBoilerCharts(box);
    box
      .querySelectorAll("[data-z]")
      .forEach((el) => el.addEventListener("click", () => this._boilerZoom(el.dataset.z)));
    box.querySelectorAll(".lg").forEach((el) =>
      el.addEventListener("click", () => {
        const k = el.dataset.k;
        if (this._boilerHide.has(k)) this._boilerHide.delete(k);
        else this._boilerHide.add(k);
        this._applyBoilerHide();
      }),
    );
    this._applyBoilerHide();
    box.querySelectorAll("[data-h]").forEach((el) =>
      el.addEventListener("click", () => {
        this._boilerPick = Number(el.dataset.h);
        this._boilerView = null;
        this._renderBoiler();
      }),
    );
  }

  _boilerPeriods() {
    const cur = this._boilerHours();
    const hours = [...new Set([...BOILER_PERIODS, num(this._config.history_hours)])].sort((a, b) => a - b);
    const name = (h) => (h % 24 === 0 && h > 24 ? `${h / 24} days` : `${h} h`);
    return `<div class="chips">${hours.map((h) => `<button class="chip${h === cur ? " on" : ""}" data-h="${h}">${name(h)}</button>`).join("")}</div>`;
  }

  _boilerHtml() {
    const h = this._boilerHist;
    if (!h) return `<div class="hint">Loading…</div>`;
    if (h.error) return `<div class="hint">Couldn't load the boiler history: ${esc(h.error)}</div>`;
    const c = this._config;
    const { start: p0, end: p1, data } = h;
    // Zoomed: everything below, the numbers too, is about the window shown.
    const [t0, t1] = this._boilerView || [p0, p1];
    const pts = {};
    const sp = {};
    ["boiler", "flame", "hot_water", "flow_temp", "return_temp", "flow_setpoint", "modulation"].forEach((k) => {
      pts[k] = c[k] && data[c[k]] ? histPoints(data[c[k]]) : [];
      sp[k] = histSpans(pts[k], t0, t1);
    });
    const stats = boilerStats(sp, t0, t1);
    const lanes = this._roomLanes(h.rooms || {}, t0, t1);
    const temps = [pts.flow_temp, pts.return_temp, pts.flow_setpoint];
    const vals = temps
      .flat()
      .map(([, s]) => num(s))
      .filter((v) => v !== null && v > 0);
    const lo = vals.length ? Math.floor(Math.min(...vals) / 10) * 10 : 10;
    const hi = Math.max(vals.length ? Math.ceil(Math.max(...vals) / 10) * 10 : 60, lo + 20);
    const parts = [
      this._boilerZoomBar(t0, t1, p1),
      this._boilerFacts(stats, pts, lanes),
      this._chart(
        [
          ["set", pts.flow_setpoint],
          ["flow", pts.flow_temp],
          ["ret", pts.return_temp],
        ],
        t0,
        t1,
        lo,
        hi,
        "°",
        this._boilerBands(stats, t0, t1) + this._condLine(lo, hi, pts.return_temp.length),
        c.flow_temp || c.flame || c.boiler,
      ),
    ];
    if (pts.modulation.length)
      parts.push(this._chart([["mod", pts.modulation]], t0, t1, 0, 100, "%", "", c.modulation, true));
    parts.push(this._roomLanesHtml(lanes, t0, t1));
    parts.push(this._boilerTicks(t0, t1, p1));
    parts.push(this._boilerLegend(pts, lanes.length > 0));
    return parts.join("");
  }

  // Time axis: hours, or day and hour over more than a day; "now" at the end when it reaches now.
  _boilerTicks(t0, t1, p1) {
    const at = (t) => {
      const iso = new Date(t).toISOString();
      return t1 - t0 > 86400000 ? dayTime(iso) : hhmm(iso);
    };
    return `<div class="ticks"><span>${at(t0)}</span><span>${at(t0 + (t1 - t0) / 2)}</span><span>${t1 >= p1 ? "now" : at(t1)}</span></div>`;
  }

  // Zoomed: the window shown, pan left and right, zoom out, back to the whole period. Else how to zoom.
  _boilerZoomBar(t0, t1, p1) {
    if (!this._boilerView) return `<div class="hint">Drag across the chart to zoom in, or ctrl + scroll.</div>`;
    const at = (t) => (p1 - t0 > 86400000 ? dayTime(new Date(t).toISOString()) : hhmm(new Date(t).toISOString()));
    const btn = (z, icon, label) =>
      `<button class="zb" data-z="${z}" title="${label}" aria-label="${label}"><ha-icon icon="${icon}"></ha-icon></button>`;
    return `<div class="bzoom"><span>${esc(at(t0))} – ${esc(t1 >= p1 ? "now" : at(t1))}</span>${btn("left", "mdi:chevron-left", "Earlier")}${btn("right", "mdi:chevron-right", "Later")}${btn("out", "mdi:magnify-minus-outline", "Zoom out")}${btn("reset", "mdi:arrow-expand-horizontal", "Whole period")}</div>`;
  }

  // Zoom and pan over the fetched period; no new fetch, the numbers follow the window.
  _boilerZoom(z) {
    const h = this._boilerHist;
    const [a, b] = this._boilerView || [h.start, h.end];
    const w = b - a;
    const moves = {
      left: [a - w / 2, b - w / 2],
      right: [a + w / 2, b + w / 2],
      out: [a - w / 2, b + w / 2],
    };
    this._setBoilerView(z === "reset" ? null : moves[z]);
  }

  _setBoilerView(win) {
    const h = this._boilerHist;
    this._boilerView = win && clampView(win[0], win[1], h.start, h.end);
    this._boilerKey = null;
    this._renderBoiler();
  }

  // On a chart: drag across to zoom to that stretch (a short tap opens the entity), ctrl + scroll zooms
  // around the pointer.
  _bindBoilerCharts(box) {
    const h = this._boilerHist;
    if (!h || !h.end) return;
    const [t0, t1] = this._boilerView || [h.start, h.end];
    const timeAt = (el, x) => {
      const r = el.getBoundingClientRect();
      return t0 + (r.width ? Math.min(1, Math.max(0, (x - r.left) / r.width)) : 0) * (t1 - t0);
    };
    box.querySelectorAll(".bchart").forEach((el) => {
      let start = null;
      const sel = document.createElement("div");
      sel.className = "bsel";
      el.addEventListener("pointerdown", (ev) => {
        start = ev.clientX;
        if (el.setPointerCapture && ev.pointerId !== undefined) el.setPointerCapture(ev.pointerId);
      });
      el.addEventListener("pointermove", (ev) => {
        if (start === null) return;
        const r = el.getBoundingClientRect();
        sel.style.left = `${Math.min(start, ev.clientX) - r.left}px`;
        sel.style.width = `${Math.abs(ev.clientX - start)}px`;
        if (!sel.parentNode) el.appendChild(sel);
      });
      el.addEventListener("pointerup", (ev) => {
        if (start === null) return;
        const x0 = start;
        start = null;
        sel.remove();
        if (Math.abs(ev.clientX - x0) < 8) this._moreInfo(el.dataset.e);
        else this._setBoilerView([timeAt(el, Math.min(x0, ev.clientX)), timeAt(el, Math.max(x0, ev.clientX))]);
      });
      el.addEventListener("pointercancel", () => {
        start = null;
        sel.remove();
      });
      el.addEventListener("wheel", (ev) => {
        if (!ev.ctrlKey && !ev.metaKey) return;
        ev.preventDefault();
        const at = timeAt(el, ev.clientX);
        const f = ev.deltaY > 0 ? BOILER_WHEEL_ZOOM : 1 / BOILER_WHEEL_ZOOM;
        this._setBoilerView([at - (at - t0) * f, at + (t1 - at) * f]);
      });
    });
  }

  // The numbers that say how the boiler runs: burner time and starts (short cycling), the time it
  // condenses, and the spread between flow and return.
  _boilerFacts(st, pts, lanes) {
    const flame = pts.flame.length > 0;
    const rooms = this._roomFacts(lanes);
    if (!flame && !pts.boiler.length)
      return `<div class="lsec"><div class="hint">No burner history in the recorder.</div>${rooms}</div>`;
    return `<div class="lsec">${this._burnFact(st, flame)}${this._condFact(st)}${this._spreadFact(st)}${rooms}</div>`;
  }

  // Per room, over the period: its role as merged spans, from the room climate's role attribute.
  _roomLanes(data, t0, t1) {
    return this._rooms()
      .map((r) => {
        const pts = histPoints(data[r.entity], (p) => (p.a && p.a.role) || "");
        return { entity: r.entity, label: r.label, roles: spansByValue(histSpans(pts, t0, t1)) };
      })
      .filter((l) => ROOM_LANES.some(([role]) => l.roles[role]));
  }

  // Who the boiler ran for: the time each room drove it, and the time rooms heated along.
  _roomFacts(lanes) {
    const list = (role) =>
      lanes
        .map((l) => [l, spanMs(l.roles[role])])
        .filter(([, ms]) => ms >= 60000)
        .sort((x, y) => y[1] - x[1])
        .map(([l, ms]) => `${l.label} ${duration(ms)}`)
        .join(", ");
    const drove = list("winner");
    const along = list("passenger");
    if (!drove && !along) return "";
    const first = lanes[0].entity;
    return this._learnLine(
      first,
      "mdi:home-thermometer",
      drove ? `Drove the boiler: ${drove}` : "No room drove the boiler",
      along ? `Heated along: ${along}` : "",
    );
  }

  // A lane per room under the chart: driving the boiler, calling for heat, heating along.
  _roomLanesHtml(lanes, t0, t1) {
    if (!lanes.length) return "";
    const pct = (t) => ((t - t0) / (t1 - t0)) * 100;
    const rows = lanes.map((l) => {
      const bars = ROOM_LANES.flatMap(([role]) =>
        (l.roles[role] || []).map(
          ([a, b]) =>
            `<i class="${role}" data-s="${role}" style="left:${pct(a).toFixed(2)}%;width:${(pct(b) - pct(a)).toFixed(2)}%"></i>`,
        ),
      ).join("");
      return `<div class="rlane" role="button" data-e="${esc(l.entity)}">${bars}<span>${esc(l.label)}</span></div>`;
    });
    return `<div class="rlanes">${rows.join("")}</div>`;
  }

  _burnFact(st, flame) {
    const c = this._config;
    const avg = st.starts ? st.burnMs / st.starts / 60000 : null;
    const sub = avg === null ? "" : `On average ${fmt(avg, 0)} min a burn`;
    const short = st.starts >= SHORT_CYCLE_STARTS && avg !== null && avg < SHORT_BURN_MIN;
    return this._learnLine(
      flame ? c.flame : c.boiler,
      short ? "mdi:alert" : "mdi:fire",
      `${flame ? "Burner on" : "Central heating on"} ${duration(st.burnMs)} · ${plural(st.starts, "start")}`,
      short ? `${sub}: short cycling. A lower flow limit can help.` : sub,
    );
  }

  _condFact(st) {
    if (!st.retMs) return "";
    const share = Math.round((st.condMs / st.retMs) * 100);
    return this._learnLine(
      this._config.return_temp,
      "mdi:water-thermometer",
      `Condensing ${share} % of the heating time`,
      `Return below ${CONDENSING_RETURN}°${share < 100 ? ": cooler water saves gas" : ""}`,
    );
  }

  _spreadFact(st) {
    if (!st.dtMs) return "";
    const dt = st.dtSum / st.dtMs;
    return this._learnLine(
      this._config.flow_temp,
      "mdi:thermometer-lines",
      `Flow ${fmt(dt)}° above return while heating`,
      dt < 5 ? "A small spread: the water flows fast or the radiators take little heat" : "",
    );
  }

  // Behind the lines: demand (central heating active) shaded, and along the bottom the flame,
  // amber while it fires for hot water.
  _boilerBands(st, t0, t1) {
    const pct = (t) => ((t - t0) / (t1 - t0)) * 100;
    const bars = (cls, spans) =>
      spans.map(
        ([a, b]) =>
          `<i class="${cls}" data-s="${cls}" style="left:${pct(a).toFixed(2)}%;width:${(pct(b) - pct(a)).toFixed(2)}%"></i>`,
      );
    return [...bars("dem", st.dem), ...bars("fire", st.burn), ...bars("dhw", st.dhw)].join("");
  }

  // The condensing limit as a dotted line, when it falls inside the scale.
  _condLine(lo, hi, hasReturn) {
    if (!hasReturn || CONDENSING_RETURN <= lo || CONDENSING_RETURN >= hi) return "";
    return `<b class="cond" data-s="cond" style="top:${(((hi - CONDENSING_RETURN) / (hi - lo)) * 100).toFixed(2)}%"></b>`;
  }

  _chart(series, t0, t1, lo, hi, unit, bands, entity, small = false) {
    const H = 100;
    const paths = series
      .filter(([, p]) => p.length)
      .map(
        ([cls, p]) =>
          `<path class="${cls}" data-s="${cls}" d="${linePath(p, t0, t1, lo, hi, H, cls === "set")}"></path>`,
      )
      .join("");
    const mid = Math.round((lo + hi) / 2);
    return `<div class="blane"${small ? ` data-s="${series[0][0]}"` : ""}><div class="baxis"><span>${hi}${unit}</span><span>${mid}${unit}</span><span>${lo}${unit}</span></div><div class="bchart${small ? " small" : ""}" role="button" data-e="${esc(entity || "")}">${bands}<svg viewBox="0 0 100 ${H}" preserveAspectRatio="none">${paths}</svg></div></div>`;
  }

  // The legend, each item a toggle: one tap hides or shows that line, band or room role.
  _boilerLegend(pts, rooms) {
    const rows = [
      ["flow", "Flow", "flow_temp"],
      ["ret", "Return", "return_temp"],
      ["set", "Flow asked", "flow_setpoint"],
      ["fire", "Flame", pts.flame.length ? "flame" : "boiler"],
      ["dhw", "Hot water", "hot_water"],
      ["dem", "Demand", "boiler"],
      ["mod", "Modulation", "modulation"],
      ["cond", `Condensing below ${CONDENSING_RETURN}°`, "return_temp"],
    ]
      .filter(([, , k]) => pts[k].length)
      .concat(rooms ? ROOM_LANES.map(([role, text]) => [role, text]) : []);
    const hide = this._boilerHide;
    const items = rows.map(
      ([k, text]) =>
        `<button class="lg${hide.has(k) ? " off" : ""}" data-k="${k}" aria-pressed="${!hide.has(k)}"><i class="${k}"></i>${esc(text)}</button>`,
    );
    return `<div class="blegend">${items.join("")}</div>`;
  }

  _applyBoilerHide() {
    const box = this._el.boilv;
    BOILER_SERIES.forEach((k) => box.classList.toggle(`off-${k}`, this._boilerHide.has(k)));
    box.querySelectorAll(".lg").forEach((el) => {
      const off = this._boilerHide.has(el.dataset.k);
      el.classList.toggle("off", off);
      el.setAttribute("aria-pressed", String(!off));
    });
  }

  _renderLearning(L) {
    const S = (k) => this._state(L[k]);
    const histKey = JSON.stringify([S("events") && S("events").state, S("warm_up") && S("warm_up").state]);
    if (histKey !== this._histKey) {
      this._histKey = histKey;
      this._fetchHistory(L);
    }
    const key = JSON.stringify([
      Object.keys(LEARN_KEYS).map((t) => {
        const s = S(LEARN_KEYS[t]);
        return s ? [s.state, s.attributes] : null;
      }),
      this._history,
    ]);
    if (key === this._learnKey) return;
    this._learnKey = key;
    const box = this._el.learnv;
    box.innerHTML = `
      <div class="lsec"><h4>Now</h4>${this._learnNow(L)}</div>
      <div class="lsec"><h4>Progress</h4>${this._learnProgress(L)}</div>
      <div class="lsec"><h4>Warm-ups, last ${HISTORY_DAYS} days</h4>${this._learnHistory()}</div>
      ${this._learnModels(L)}`;
    box.querySelectorAll("[data-e]").forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
  }

  _learnLine(entityId, icon, main, sub) {
    return `<div class="litem" role="button" data-e="${esc(entityId)}"><ha-icon icon="${icon}"></ha-icon><span>${esc(main)}${sub ? `<small>${esc(sub)}</small>` : ""}</span></div>`;
  }

  _learnNow(L) {
    const lines = [];
    const wu = this._state(L.warm_up);
    if (wu) {
      const a = wu.attributes;
      let text = "No warm-up right now";
      if (wu.state === "warming_up")
        text = `${a.room} warming up from ${fmt(a.start_temperature)}° to ${fmt(a.target)}° since ${hhmm(a.start)}`;
      else if (wu.state === "watching") text = `${a.room} on target, watching the overshoot`;
      lines.push(this._learnLine(L.warm_up, "mdi:radiator", text));
    }
    const adv = this._state(L.advice);
    if (adv) {
      const check = adv.attributes.check;
      lines.push(this._learnLine(L.advice, "mdi:tune-variant", `PID advice: ${adv.state}`, check ? String(check) : ""));
    }
    const night = this._state(L.night);
    if (night) {
      const err = num(night.attributes.last_error);
      const sub =
        err === null ? "" : `Last night ended ${fmt(Math.abs(err))}° ${err >= 0 ? "above" : "below"} the prediction`;
      const main = /^\d\d:\d\d$/.test(night.state)
        ? `Night model: start the morning warm-up at ${night.state}`
        : `Night model: ${night.state}`;
      lines.push(this._learnLine(L.night, "mdi:weather-night", main, sub));
    }
    return lines.join("");
  }

  _learnProgress(L) {
    const pr = this._state(L.progress);
    const a = pr ? pr.attributes : {};
    return LEARN_FEATURES.filter(([k]) => a[k])
      .map(([k, name]) => {
        const f = a[k];
        return `<div class="litem${f.proven ? " proven" : ""}" role="button" data-e="${esc(L.progress)}"><ha-icon icon="${f.proven ? "mdi:check-circle" : "mdi:progress-clock"}"></ha-icon><span>${esc(name)} · ${f.proven ? "proven" : "learning"}${f.text ? `<small>${esc(f.text)}</small>` : ""}</span></div>`;
      })
      .join("");
  }

  _learnHistory() {
    const h = this._history;
    if (!h) return `<div class="hint">Loading…</div>`;
    if (h.error) return `<div class="hint">Couldn't load the warm-ups: ${esc(h.error)}</div>`;
    if (!h.records.length) return `<div class="hint">No warm-ups recorded yet.</div>`;
    const recs = h.records;
    const topUps = recs.filter(isTopUp).length;
    const used = recs.filter((r) => r.valid && !isTopUp(r)).length;
    const head = `<div class="dsub">${plural(recs.length - topUps, "warm-up")} (${used} used for the advice), ${plural(topUps, "top-up")}</div>`;
    const rows = recs
      .slice(-HISTORY_ROWS)
      .reverse()
      .map((r) => {
        const kind = isTopUp(r) ? "Top-up" : "Warm-up";
        let detail;
        if (!r.valid) detail = skipDetail(r.invalid_reasons || []);
        else {
          const over = num(r.overshoot);
          let text = `${fmt(r.start_temp)}° to ${fmt(r.target)}° in ${r.rise_min} min`;
          if (over !== null) text += ` · overshoot ${over >= 0 ? "+" : ""}${fmt(over)}°`;
          detail = `<small>${esc(text)}</small>`;
        }
        return `<div class="wrow${r.valid ? "" : " skip"}"><b>${esc(dayTime(r.start))}</b><span>${esc(r.area || "")} · ${kind}${detail}</span></div>`;
      })
      .join("");
    return head + rows;
  }

  _learnModels(L) {
    const lines = [
      ["heatup", "mdi:chart-bell-curve-cumulative", "text"],
      ["hold", "mdi:chart-timeline-variant", "text"],
      ["curve", "mdi:chart-line", "text"],
      ["minpower", "mdi:fire-circle", "text"],
    ]
      .map(([k, icon, attr]) => {
        const s = this._state(L[k]);
        const text = s && s.attributes[attr];
        return text ? this._learnLine(L[k], icon, String(text).replace(/^- /, "")) : "";
      })
      .join("");
    return lines ? `<div class="lsec"><h4>What it learned</h4>${lines}</div>` : "";
  }

  // ------------------------------------------------------------ week view
  _presetColor(P, p) {
    const notUsed = p !== "off" && P[p] && P[p].temperature === null;
    return notUsed || !P[p] ? P.off.color : P[p].color;
  }

  _bars(blocks, P, label = true) {
    return blocks
      .map(([a, e, p], i) => {
        const lab = label && e - a >= 120 && P[p] ? esc(P[p].name) : "";
        return `<b data-i="${i}" style="left:${(a / 1440) * 100}%;width:${((e - a) / 1440) * 100}%;background:${esc(this._presetColor(P, p))};color:${p === "off" ? "#c8c8c8" : "#1c1c1c"}">${lab}</b>`;
      })
      .join("");
  }

  _renderWeek(scheduled) {
    const box = this._el.weekv;
    const withWeek = scheduled.filter((r) => Array.isArray(this._state(r.entity).attributes.schedule));
    if (!withWeek.some((r) => r.entity === this._weekRoom))
      this._weekRoom = withWeek.length ? withWeek[0].entity : null;
    if (!this._weekRoom) {
      box.innerHTML = `<div class="empty">No room has a schedule yet: Make schedule on a room first.</div>`;
      return;
    }
    const a = this._state(this._weekRoom).attributes;
    const P = presetMap(a);
    const days = weekBlocks(a.schedule);
    const today = (new Date().getDay() + 6) % 7;
    const used = new Set(days.flat().map((b) => b[2]));
    const key = JSON.stringify([
      this._weekRoom,
      a.schedule,
      a.presets,
      today,
      withWeek.map((r) => r.entity),
      a.schedule_state,
      a.drives_heat_source,
    ]);
    if (key === this._weekKey) return;
    this._weekKey = key;
    box.innerHTML = `
      <div class="chips">${withWeek.map((r) => `<button class="chip${r.entity === this._weekRoom ? " on" : ""}" data-e="${esc(r.entity)}">${esc(r.label)}</button>`).join("")}</div>
      <div class="legend">${[...used].map((p) => `<span><i style="background:${esc(this._presetColor(P, p))}"></i>${esc(P[p] ? P[p].name : p)}${P[p] && P[p].temperature !== null && p !== "off" ? ` ${fmt(P[p].temperature)}°` : ""}</span>`).join("")}</div>
      <div class="ticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div>
      <div class="lanes">${days.map((b, d) => `<div class="lane${d === today ? " today" : ""}" data-d="${d}"><span>${DAY_NAMES[d]}</span><div class="bar" role="button" aria-label="Edit ${DAY_NAMES[d]}">${this._bars(b, P)}</div></div>`).join("")}</div>
      ${a.drives_heat_source === false ? `<div class="hint along"><ha-icon icon="mdi:radiator" style="--mdc-icon-size:14px;vertical-align:-2px"></ha-icon> ${esc(ALONG_TEXT)}</div>` : ""}
      <div class="hint">Tap a day to edit it. Away and open windows still win over the schedule.</div>
      <div class="dbtns"><button class="btn presets">Presets</button><button class="btn copy">Copy to room…</button>${
        a.schedule_state === "off"
          ? `<button class="btn on">Turn schedule on</button>`
          : `<button class="btn off">Turn off schedule</button>`
      }</div>`;
    box.querySelectorAll(".chip").forEach((c) =>
      c.addEventListener("click", () => {
        this._weekRoom = c.dataset.e;
        this._weekKey = null;
        this._update();
      }),
    );
    box
      .querySelectorAll(".lane")
      .forEach((l) => l.addEventListener("click", () => this._editor(this._weekRoom, Number(l.dataset.d))));
    box.querySelector(".copy").addEventListener("click", () => this._copyDialog(this._weekRoom));
    box.querySelector(".presets").addEventListener("click", () => this._presetsDialog());
    const off = box.querySelector(".off");
    if (off)
      off.addEventListener("click", () =>
        this._call(INTEGRATION, "set_schedule", { entity_id: this._weekRoom, scheduling: "off" }),
      );
    const on = box.querySelector(".on");
    if (on)
      on.addEventListener("click", () =>
        this._call(INTEGRATION, "set_schedule", { entity_id: this._weekRoom, scheduling: "on" }),
      );
  }

  // ----------------------------------------------------------- today view
  // Every room on one timeline for today, and the changes still to come.
  _renderToday(rooms) {
    const box = this._el.todayv;
    const now = new Date();
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const key = JSON.stringify([
      rooms.map((r) => [
        r.entity,
        this._state(r.entity).attributes.schedule,
        this._state(r.entity).attributes.override,
        this._state(r.entity).attributes.schedule_state,
      ]),
      Math.floor(nowMin / 5),
    ]);
    if (key === this._todayKey) return;
    this._todayKey = key;
    const coming = [];
    const lanes = rooms.map((r) => this._todayLane(r, now, coming));
    const days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
    box.innerHTML = `
      <div class="dsub">Today · ${days[now.getDay()]}</div>
      <div class="ticks tticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div>
      <div class="lanes">${lanes.join("")}</div>
      <div class="coming"><h4>Coming up</h4>${comingHtml(coming)}</div>`;
    // Tap a room: its schedule opens on today
    box.querySelectorAll(".tlane[data-e]").forEach((l) =>
      l.addEventListener("click", () => {
        if (l.dataset.act === "make") this._makeDialog(l.dataset.e);
        else this._editor(l.dataset.e, (new Date().getDay() + 6) % 7);
      }),
    );
  }

  // One room's lane in the Today view; its changes still to come go to `coming`.
  _todayLane(r, now, coming) {
    const a = this._state(r.entity).attributes;
    if (a.schedule_state === "none" || a.schedule_state === "blocked") {
      return `<div class="tlane" role="button" data-e="${esc(r.entity)}" data-act="make"><span>${esc(r.label)}</span><div class="tbar"><div class="nosch">No schedule · holds ${fmt(a.temperature)}°</div></div></div>`;
    }
    if (a.schedule_state === "off" || !Array.isArray(a.schedule)) {
      return `<div class="tlane"><span>${esc(r.label)}</span><div class="tbar"><div class="nosch" style="color:var(--secondary-text-color);background:none">Scheduling off</div></div></div>`;
    }
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const P = presetMap(a);
    const blocks = todayBlocks(a.schedule, now);
    if (a.schedule_state === "active") coming.push(...this._todayChanges(blocks, nowMin, r.label, P));
    const over = a.override ? this._todayOverride(a.override, r.label, now, coming) : "";
    const bars = blocks
      .map(
        ([a1, e1, p]) =>
          `<b style="left:${dayPct(a1)};width:${dayPct(e1 - a1)};background:${esc(this._presetColor(P, p))}"></b>`,
      )
      .join("");
    return `<div class="tlane" role="button" aria-label="Edit ${esc(r.label)}" data-e="${esc(r.entity)}" data-act="edit"><span>${esc(r.label)}</span><div class="tbar">${bars}${over}<div class="now" style="left:${dayPct(nowMin)}"></div></div></div>`;
  }

  // The switches still to come today.
  _todayChanges(blocks, nowMin, room, P) {
    const name = (p) => (P[p] ? P[p].name : p);
    const label = (p) =>
      `${name(p)}${P[p] && P[p].temperature !== null && p !== "off" ? ` ${fmt(P[p].temperature)}°` : ""}`;
    return blocks
      .map(([from, , p], i) => ({ from, p, i }))
      .filter(({ from, i }) => from > nowMin && i > 0)
      .map(({ from, p, i }) => ({
        at: from,
        room,
        text: `${name(blocks[i - 1][2])} → ${label(p)}`,
        color: this._presetColor(P, p),
      }));
  }

  // The hatched change by hand from now; its end today goes to `coming`.
  _todayOverride(override, room, now, coming) {
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const until = override.until ? new Date(override.until) : null;
    const today = until && until.toDateString() === now.toDateString();
    const end = today ? until.getHours() * 60 + until.getMinutes() : 1440;
    if (until && end < 1440) coming.push({ at: end, room, text: "Change by hand ends", color: "var(--hc-override)" });
    return `<div class="over" style="left:${dayPct(nowMin)};width:${dayPct(end - nowMin)}"></div>`;
  }

  // -------------------------------------------------------- presets dialog
  // Rooms by presets: a temperature per room or not used (Off there); add,
  // rename, colour and remove presets. Saved with set_presets.
  _presetsDialog() {
    const rooms = this._houseRooms(this._rooms()).filter((r) => {
      const s = this._state(r.entity);
      return s && Array.isArray(s.attributes.presets);
    });
    if (!rooms.length) return;
    const first = this._state(rooms[0].entity).attributes;
    const st = {
      rooms,
      presets: first.presets.map((p, i) => ({
        id: p.id,
        name: p.name,
        color: p.color || PRESET_COLORS[p.id] || PALETTE[(i - 2 + PALETTE.length) % PALETTE.length],
      })),
      temps: Object.fromEntries(
        rooms.map((r) => [
          r.entity,
          Object.fromEntries(this._state(r.entity).attributes.presets.map((p) => [p.id, p.temperature])),
        ]),
      ),
      cell: null,
      head: null,
    };
    this._pd = st;
    this._renderPresets();
  }

  _renderPresets() {
    const st = this._pd;
    const rooms = st.rooms;
    const editor = st.head !== null ? presetHeadEditor(st.presets[st.head]) : st.cell ? presetCellEditor(st) : "";
    const html = `${this._head("Presets", "Heating system")}
        <div class="pgrid" style="grid-template-columns: minmax(90px,1.4fr) repeat(${st.presets.length}, minmax(64px,1fr))">
          <span></span>${st.presets.map((p, i) => `<button class="ph" data-h="${i}"><i style="background:${esc(p.color)}"></i>${esc(p.name)}</button>`).join("")}
          ${rooms.map((r) => `<span class="rn">${esc(r.label)}</span>${st.presets.map((p) => presetCell(st, r, p)).join("")}`).join("")}
        </div>
        <div class="hint">Tap a temperature to change it, or a preset to rename it, pick its colour or remove it. Not used means Off in that room.</div>
        ${editor}
        <div class="opt" style="cursor:default"><span><b>Off</b><small>uses the system off temperature for every room</small></span></div>
        <div class="dbtns"><button class="btn addp"${st.presets.length >= 10 ? " disabled" : ""}>+ Add preset</button><button class="btn primary save">Save</button></div>`;
    this._openDialog(html, (d) => this._wirePresets(d));
  }

  _wirePresets(d) {
    const st = this._pd;
    d.querySelectorAll(".cell").forEach((c) =>
      c.addEventListener("click", () => {
        st.cell = [c.dataset.e, c.dataset.p];
        st.head = null;
        this._renderPresets();
      }),
    );
    d.querySelectorAll(".ph").forEach((c) =>
      c.addEventListener("click", () => {
        st.head = Number(c.dataset.h);
        st.cell = null;
        this._renderPresets();
      }),
    );
    this._wirePresetCell(d);
    this._wirePresetHead(d);
    d.querySelector(".addp").addEventListener("click", () => this._addPreset());
    d.querySelector(".save").addEventListener("click", () => this._savePresets());
  }

  // Clamp to the room's range and snap to its step
  _presetClamp(e, v) {
    const s = this._state(e).attributes;
    const inc = s.target_temp_step || 0.5;
    const snapped = Math.round(v / inc) * inc;
    return Math.round(Math.min(s.max_temp ?? 30, Math.max(s.min_temp ?? 5, snapped)) * 100) / 100;
  }

  // The selected cell's editor: step, type, or not used.
  _wirePresetCell(d) {
    const st = this._pd;
    // Update the value in place, so a held button keeps its pointer
    const paint = () => {
      const [e, pid] = st.cell;
      const v = st.temps[e][pid];
      const inp = d.querySelector(".cval input");
      if (inp) inp.value = fmt(v);
      d.querySelectorAll(".cell.sel").forEach((c) => {
        c.textContent = `${fmt(v)}°`;
      });
    };
    const step = (dir) => {
      const [e, pid] = st.cell;
      const s = this._state(e).attributes;
      st.temps[e][pid] = this._presetClamp(e, st.temps[e][pid] + dir * (s.target_temp_step || 0.5));
      paint();
    };
    holdRepeat(d.querySelector(".cdown"), () => step(-1));
    holdRepeat(d.querySelector(".cup"), () => step(1));
    const typed = d.querySelector(".cval input");
    if (typed) {
      typed.addEventListener("focus", () => typed.select());
      typed.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") typed.blur();
      });
      typed.addEventListener("change", () => {
        const [e, pid] = st.cell;
        const v = typedTemp(typed.value);
        if (v !== null) st.temps[e][pid] = this._presetClamp(e, v);
        paint();
      });
    }
    const nu = d.querySelector(".cedit .nu");
    if (nu)
      nu.addEventListener("click", () => {
        const [e, pid] = st.cell;
        st.temps[e][pid] =
          st.temps[e][pid] === null
            ? (num(this._state(e).attributes.presets.find((p) => p.id === "eco").temperature) ?? 18)
            : null;
        this._renderPresets();
      });
  }

  // The selected preset's editor: name, colour, remove.
  _wirePresetHead(d) {
    const st = this._pd;
    const name = d.querySelector(".pname");
    if (name)
      name.addEventListener("change", () => {
        st.presets[st.head].name = name.value.trim() || st.presets[st.head].name;
        this._renderPresets();
      });
    const color = d.querySelector(".pcolor");
    if (color)
      color.addEventListener("change", () => {
        st.presets[st.head].color = color.value;
        this._renderPresets();
      });
    const rm = d.querySelector(".premove");
    if (rm)
      rm.addEventListener("click", () => {
        const p = st.presets.splice(st.head, 1)[0];
        Object.values(st.temps).forEach((t) => delete t[p.key || p.id]);
        st.head = null;
        this._renderPresets();
      });
  }

  _addPreset() {
    const st = this._pd;
    const key = `new${Date.now()}`;
    st.presets.push({
      key,
      name: `Preset ${st.presets.length + 1}`,
      color: PALETTE[st.presets.length % PALETTE.length],
    });
    Object.values(st.temps).forEach((t) => {
      t[key] = null;
    });
    st.head = st.presets.length - 1;
    st.cell = null;
    this._renderPresets();
  }

  async _savePresets() {
    const st = this._pd;
    // A new preset gets its id here (as the integration would from its name), so its
    // temperatures go in the same call
    const ids = newPresetIds(st.presets);
    const presets = st.presets.map((p) => ({ id: p.key ? ids[p.key] : p.id, name: p.name, color: p.color }));
    const temperatures = Object.fromEntries(
      Object.entries(st.temps).map(([e, t]) => [
        e,
        Object.fromEntries(Object.entries(t).map(([k, v]) => [ids[k] || k, v])),
      ]),
    );
    if (!(await this._call(INTEGRATION, "set_presets", { presets, temperatures }))) return;
    this._closeDialog();
  }

  // --------------------------------------------------------------- editor
  // Wide screens: the week as a grid (drag, palette, side panel). Phones and
  // narrow cards: one day as a list of switch points with time fields.
  // A room without a week (no schedule yet, or scheduling off from the start)
  // opens on the default week, unsaved; Save turns its schedule on.
  _editor(entityId, day = null) {
    const s = this._state(entityId);
    if (!editable(s)) return;
    const a = s.attributes;
    const r = this._rows.get(entityId);
    const label = r ? r.room.label : this._roomLabel(entityId);
    const fresh = !Array.isArray(a.schedule);
    const days = weekBlocks(fresh ? defaultWeek() : a.schedule);
    const wide = (window.innerWidth || 1024) >= 900;
    const first = day ?? (new Date().getDay() + 6) % 7;
    this._ed = {
      entity: entityId,
      label,
      days,
      orig: fresh ? "" : JSON.stringify(toWeek(days)),
      P: presetMap(a),
      sel: [first, 0],
      tool: null,
      day: first,
      also: new Set(),
      wide,
      switchTo: null,
      fresh,
      wasOff: a.schedule_state === "off",
      empty: fresh || ["off", "none"].includes(a.schedule_state),
    };
    this._renderEd();
  }

  _renderEd() {
    if (this._ed.empty) this._renderEmpty();
    else if (this._ed.wide) this._renderWide();
    else this._renderList();
  }

  // Undo and redo: every render that changed the week is one step,
  // so a whole drag is one step. Only the week, not the selection.
  _record() {
    const ed = this._ed;
    const now = JSON.stringify(ed.days);
    if (!ed.hist) {
      ed.hist = [now];
      ed.hpos = 0;
      return;
    }
    if (ed.hist[ed.hpos] === now) return;
    ed.hist = ed.hist.slice(0, ed.hpos + 1);
    ed.hist.push(now);
    if (ed.hist.length > 100) ed.hist.shift();
    ed.hpos = ed.hist.length - 1;
  }

  _undo(step) {
    const ed = this._ed;
    const to = ed.hpos + step;
    if (!ed.hist || to < 0 || to >= ed.hist.length) return;
    ed.hpos = to;
    ed.days = JSON.parse(ed.hist[to]);
    ed.also = new Set();
    ed.before = {};
    this._renderEd();
  }

  _undoHtml() {
    const ed = this._ed;
    return `<button class="btn undo" style="flex:none" aria-label="Undo (Ctrl+Z)"${ed.hpos > 0 ? "" : " disabled"}><ha-icon icon="mdi:undo"></ha-icon> Undo</button><button class="btn redo" style="flex:none" aria-label="Redo (Ctrl+Y)"${ed.hist && ed.hpos < ed.hist.length - 1 ? "" : " disabled"}><ha-icon icon="mdi:redo"></ha-icon> Redo</button>`;
  }

  _wireUndo(d) {
    d.querySelector(".undo").addEventListener("click", () => this._undo(-1));
    d.querySelector(".redo").addEventListener("click", () => this._undo(1));
    d.addEventListener("keydown", (ev) => {
      if (!(ev.ctrlKey || ev.metaKey) || ev.target.tagName === "INPUT") return;
      const k = ev.key.toLowerCase();
      if (k === "z" && !ev.shiftKey) {
        ev.preventDefault();
        this._undo(-1);
      } else if (k === "y" || (k === "z" && ev.shiftKey)) {
        ev.preventDefault();
        this._undo(1);
      }
    });
  }

  // A room without a schedule (none yet, or scheduling off) shows none: no
  // grid until you choose to make one, so a default week is never mistaken
  // for the room's schedule.
  _renderEmpty() {
    const ed = this._ed;
    const kept = !ed.fresh;
    const html = `${this._head("Edit schedule", ed.label)}
      <div>${this._roomChipsHtml()}</div>
      <div class="panel" style="align-items:flex-start">
        <div class="dtitle" style="font-size:16px">${esc(ed.label)} has no schedule</div>
        <div class="hint">${kept ? "Scheduling is off: the room keeps the temperature you set. Its last week is kept; turn scheduling on with it, or start over from the default week." : "The room keeps the temperature you set. Make a schedule to start from the default week (Warm 07:00 to 22:00, Eco the rest of the day)."} Nothing changes until you save.</div>
        <div class="dbtns" style="flex-wrap:wrap">${kept ? `<button class="btn primary mklast">Use its last week</button><button class="btn mkdef">Start from the default week</button>` : `<button class="btn primary mkdef">Make schedule</button>`}</div>
      </div>
      <div class="dbtns"><button class="btn cancel">Close</button></div>`;
    this._openDialog(html, (d) => {
      if (ed.wide) d.querySelector(".dbox").classList.add("wide");
      this._wireRoomChips(d);
      const open = (week) => {
        ed.days = weekBlocks(week);
        ed.empty = false;
        this._renderEd();
      };
      const last = d.querySelector(".mklast");
      if (last) last.addEventListener("click", () => open(this._state(ed.entity).attributes.schedule));
      d.querySelector(".mkdef").addEventListener("click", () => {
        if (kept) ed.orig = "";
        open(defaultWeek());
      });
      d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
    });
  }

  // Rooms the editor can switch to: the ones with a schedule.
  // Every room of the integration, also with scheduling off or no schedule
  // yet, and also the ones a `thermostats` list leaves out.
  _edRooms() {
    return this._houseRooms(this._rooms()).filter((r) => {
      const t = this._state(r.entity);
      return t && t.attributes.schedule_state !== undefined && t.attributes.schedule_state !== "blocked";
    });
  }

  _edDirty() {
    return JSON.stringify(toWeek(this._ed.days)) !== this._ed.orig;
  }

  _roomChipsHtml() {
    const ed = this._ed;
    const rooms = this._edRooms();
    const why = (id) => {
      const at = this._state(id).attributes;
      const st = at.schedule_state;
      const along = at.drives_heat_source === false ? " · heats along only" : "";
      return (st === "off" ? " · scheduling off" : st === "none" ? " · no schedule" : "") + along;
    };
    const cur = this._state(ed.entity);
    const along =
      cur && cur.attributes.drives_heat_source === false
        ? `<div class="hint along" style="margin-top:6px"><ha-icon icon="mdi:radiator" style="--mdc-icon-size:14px;vertical-align:-2px"></ha-icon> ${esc(ALONG_TEXT)}</div>`
        : "";
    const note =
      along +
      (ed.fresh
        ? `<div class="hint" style="margin-top:6px">${esc(ed.label)} has no schedule yet: this is the default week. Save starts it.</div>`
        : ed.wasOff
          ? `<div class="hint" style="margin-top:6px">Scheduling is off for ${esc(ed.label)}: Save turns it on with this week.</div>`
          : "");
    const ask = ed.switchTo
      ? `<div class="warnline" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px">Unsaved changes in ${esc(ed.label)}.
        <button class="btn swsave" style="flex:none">Save and switch</button><button class="btn swdrop" style="flex:none">Discard</button><button class="btn swstay" style="flex:none">Stay</button></div>`
      : "";
    const pick =
      rooms.length < 2
        ? ""
        : `<select class="edroom" aria-label="Room">${rooms.map((r) => `<option value="${esc(r.entity)}"${r.entity === ed.entity ? " selected" : ""}>${esc(r.label)}${why(r.entity)}</option>`).join("")}</select>`;
    return `${pick}${ask}${note}`;
  }

  _wireRoomChips(d) {
    const ed = this._ed;
    const go = (id) => this._editor(id, ed.wide ? ed.sel[0] : ed.day);
    const pick = d.querySelector(".edroom");
    if (pick)
      pick.addEventListener("change", () => {
        const id = pick.value;
        if (id === ed.entity) return;
        if (this._edDirty()) {
          ed.switchTo = id;
          this._renderEd();
        } else go(id);
      });
    const save = d.querySelector(".swsave");
    if (save)
      save.addEventListener("click", async () => {
        const to = ed.switchTo;
        if (this._tooMany()) return;
        const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: ed.entity, week: toWeek(ed.days) });
        if (ok) go(to);
      });
    const drop = d.querySelector(".swdrop");
    if (drop) drop.addEventListener("click", () => go(ed.switchTo));
    const stay = d.querySelector(".swstay");
    if (stay)
      stay.addEventListener("click", () => {
        ed.switchTo = null;
        this._renderEd();
      });
  }

  // Merge the selected day and keep the selection on the same block, after a
  // drag or step that may have shrunk a neighbour to nothing.
  _normalizeSel() {
    const ed = this._ed;
    const [sd, si] = ed.sel;
    const b = ed.days[sd][si];
    const mid = b ? (b[0] + b[1]) / 2 : 0;
    ed.days[sd] = merge(ed.days[sd]);
    ed.sel = [
      sd,
      Math.max(
        0,
        ed.days[sd].findIndex(([a, e]) => a <= mid && mid < e),
      ),
    ];
  }

  _choicesHtml(current) {
    const P = this._ed.P;
    return Object.entries(P)
      .filter(([id]) => id !== "off")
      .concat([["off", P.off]])
      .map(([id, p]) => {
        const notUsed = id !== "off" && p.temperature === null;
        const t = id === "off" ? "Off" : notUsed ? "not used · Off" : `${fmt(p.temperature)}°`;
        const bg =
          id === current
            ? `background:${esc(this._presetColor(P, id))};color:${id === "off" ? "#c8c8c8" : "#1c1c1c"}`
            : "";
        return `<button class="choice" data-p="${esc(id)}" style="${bg}">${esc(p.name)}<small>${t}</small></button>`;
      })
      .join("");
  }

  _tooMany() {
    const bad = this._ed.days.map((b, d) => (merge(b).length > MAX_POINTS ? DAY_NAMES[d] : null)).filter(Boolean);
    return bad.length ? `At most ${MAX_POINTS} switch points per day: ${bad.join(", ")}` : "";
  }

  _renderWide() {
    const ed = this._ed;
    this._normalizeSel();
    this._record();
    // Copies belong to the day they came from: another day selected starts a new pick
    if (ed.alsoFrom !== undefined && ed.alsoFrom !== ed.sel[0]) {
      ed.also = new Set();
      ed.before = {};
      ed.alsoFrom = undefined;
    }
    const [sd, si] = ed.sel;
    const palette = Object.keys(ed.P)
      .filter((k) => k !== "off")
      .concat(["off"]);
    const html = `${this._head("Edit schedule", ed.label)}
      <div style="display:flex;gap:10px;align-items:flex-start;margin-top:-6px"><div style="flex:1">${this._roomChipsHtml()}</div>${this._undoHtml()}<button class="btn openpresets" style="flex:none">Presets</button></div>
      <div class="edgrid">
        ${this._wideWeekHtml(palette)}
        ${this._widePanelHtml(sd, si)}
      </div>`;
    const keepCopy =
      this._dlg && this._dlg.querySelector(".copyto") && this._dlg.querySelector(".copyto").style.display !== "none";
    this._openDialog(html, (d) => {
      d.querySelector(".dbox").classList.add("wide");
      if (keepCopy) d.querySelector(".copyto").style.display = "";
      this._wireWideDrag(d);
      this._wireWideBlock(d, sd, si, palette);
      this._wireCopyDay(d, sd);
      this._wireRoomChips(d);
      d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
      d.querySelector(".save").addEventListener("click", () => this._saveWeek());
      d.querySelector(".openpresets").addEventListener("click", () => this._presetsDialog());
      this._wireUndo(d);
    });
  }

  // The palette and the week's lanes.
  _wideWeekHtml(palette) {
    const ed = this._ed;
    const P = ed.P;
    const hint = ed.tool
      ? `Painting ${esc(P[ed.tool].name)}: drag over a day, or down over more days`
      : "Drag a preset onto a day, or tap it and drag over the days";
    return `<div>
          <div class="chips" style="margin-bottom:10px"><span class="hint" style="align-self:center">${hint}</span>
            ${palette.map((k) => `<button class="chip${ed.tool === k ? " pick" : ""}" data-tool="${esc(k)}" aria-pressed="${ed.tool === k}"><i style="display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;background:${esc(this._presetColor(P, k))}"></i>${esc(P[k].name)}</button>`).join("")}</div>
          <div class="ticks"><span>00</span><span>03</span><span>06</span><span>09</span><span>12</span><span>15</span><span>18</span><span>21</span><span>24</span></div>
          <div class="lanes">${ed.days.map((blocks, d) => `<div class="lane" data-d="${d}"><span class="dl" data-d="${d}" title="Drag onto other days to copy">${DAY_NAMES[d]}</span><div class="bar ed" data-d="${d}">${this._edBar(blocks, d)}</div></div>`).join("")}</div>
          <div class="hint" style="margin-top:8px">Drag a white switch point to change its time, or drag a block to move it. Tap a block to select it; tap it again to split it there. Drag a day's name onto other days to copy it. Everything snaps to 15 minutes.</div>
        </div>`;
  }

  // The side panel of the selected block.
  _widePanelHtml(sd, si) {
    const ed = this._ed;
    const day = ed.days[sd];
    const b = day[si] || day[0];
    const tooMany = this._tooMany();
    return `<div class="panel">
          <div class="dsub">Selected block</div>
          <div class="dtitle" style="font-size:16px">${DAY_NAMES[sd]} · ${hm(b[0])} to ${hm(b[1])}</div>
          ${blockTimesHtml(b, si === 0, si === day.length - 1, day.length === 1)}
          <div class="choices">${this._choicesHtml(b[2])}</div>
          ${byHtml(b)}
          <div class="dbtns"><button class="btn split"${b[1] - b[0] < 2 * SNAP ? " disabled" : ""}>Split block</button><button class="btn rmblock"${day.length < 2 ? " disabled" : ""}>Remove block</button></div>
          <div class="dbtns"><button class="btn copyday">Copy day to…</button></div>
          <div class="chips copyto" style="display:none">${DAY_NAMES.map((n, d) => (d === sd ? "" : `<button class="chip${ed.also.has(d) ? " pick" : ""}" data-also="${d}">${n}</button>`)).join("")}</div>
          ${tooMany ? `<div class="warnline">${esc(tooMany)}</div>` : ""}
          <div class="dbtns" style="margin-top:auto"><button class="btn cancel">Cancel</button><button class="btn primary save"${tooMany ? " disabled" : ""}>Save</button></div>
        </div>`;
  }

  // Drag a preset, a day's name or a bar.
  _wireWideDrag(d) {
    const ed = this._ed;
    d.querySelectorAll("[data-tool], .choice").forEach((c) => {
      c.addEventListener("pointerdown", (ev) => this._presetDown(ev, c, c.dataset.tool || c.dataset.p));
    });
    d.querySelectorAll(".lane .dl").forEach((lab) => {
      lab.addEventListener("pointerdown", (ev) => this._dayDown(ev, lab, Number(lab.dataset.d)));
    });
    d.querySelectorAll(".bar.ed").forEach((bar) => {
      bar.addEventListener("pointerdown", (ev) => this._barDown(ev, bar, Number(bar.dataset.d)));
    });
    d.querySelectorAll("[data-tool]").forEach((c) =>
      c.addEventListener("click", () => {
        if (this._dragged()) return;
        ed.tool = ed.tool === c.dataset.tool ? null : c.dataset.tool;
        this._renderWide();
      }),
    );
  }

  // The selected block's times, preset, split and remove.
  _wireWideBlock(d, sd, si, palette) {
    const ed = this._ed;
    d.querySelectorAll(".trow .adj").forEach((btn) =>
      btn.addEventListener("click", () => {
        this._shift(Number(btn.dataset.t), Number(btn.dataset.d) * SNAP);
        this._renderWide();
      }),
    );
    d.querySelectorAll(".choice").forEach((c) =>
      c.addEventListener("click", () => {
        if (this._dragged()) return;
        ed.days[sd][si][2] = c.dataset.p;
        if (c.dataset.p === "off") ed.days[sd][si].length = 3;
        ed.days[sd] = merge(ed.days[sd]);
        ed.sel = [sd, Math.min(si, ed.days[sd].length - 1)];
        this._renderWide();
      }),
    );
    wireBy(d, ed.days[sd][si], () => this._renderWide());
    d.querySelector(".split").addEventListener("click", () => {
      const bl = ed.days[sd];
      const [a, e, p] = bl[si];
      const at = Math.min(e - SNAP, Math.max(a + SNAP, snap((a + e) / 2)));
      const other = palette.find((k) => k !== p && k !== "off") || "off";
      ed.days[sd] = splitAt(bl, si, (a + e) / 2, other);
      ed.sel = [sd, ed.days[sd].findIndex(([x, y]) => x <= at && at < y)];
      this._renderWide();
    });
    d.querySelector(".rmblock").addEventListener("click", () => {
      const bl = ed.days[sd];
      bl[si][2] = si > 0 ? bl[si - 1][2] : bl[si + 1][2];
      bl[si].length = 3;
      ed.days[sd] = merge(bl);
      ed.sel = [sd, Math.max(0, si - 1)];
      this._renderWide();
    });
  }

  // Copy day to: tap a day to copy, tap it again to undo that copy
  _wireCopyDay(d, sd) {
    const ed = this._ed;
    d.querySelector(".copyday").addEventListener("click", () => {
      const box = d.querySelector(".copyto");
      box.style.display = box.style.display === "none" ? "" : "none";
    });
    d.querySelectorAll("[data-also]").forEach((c) =>
      c.addEventListener("click", () => {
        const day = Number(c.dataset.also);
        ed.before = ed.before || {};
        if (ed.also.has(day)) {
          if (ed.before[day]) ed.days[day] = ed.before[day];
          delete ed.before[day];
          ed.also.delete(day);
        } else {
          ed.before[day] = ed.days[day].map((x) => x.slice());
          ed.days[day] = ed.days[sd].map((x) => x.slice());
          ed.also.add(day);
        }
        ed.alsoFrom = sd;
        this._renderWide();
      }),
    );
  }

  _minuteAt(bar, x) {
    const rect = bar.getBoundingClientRect();
    const w = rect.width || 1;
    return Math.max(0, Math.min(1439, ((x - rect.left) / w) * 1440));
  }

  // Move the selected block's start (edge 0) or end (edge 1), snapped. The
  // block keeps at least 15 minutes; a neighbour can shrink to nothing and is
  // then dropped, so a block can be dragged to 00:00 or 24:00.
  _shift(edge, delta, to = null) {
    const ed = this._ed;
    const [sd, si] = ed.sel;
    const bl = ed.days[sd];
    const b = bl[si];
    if (edge === 0 && si > 0) {
      const v = Math.min(Math.max(to === null ? b[0] + delta : to, bl[si - 1][0]), b[1] - SNAP);
      b[0] = v;
      bl[si - 1][1] = v;
    }
    if (edge === 1 && si < bl.length - 1) {
      const v = Math.min(Math.max(to === null ? b[1] + delta : to, b[0] + SNAP), bl[si + 1][1]);
      b[1] = v;
      bl[si + 1][0] = v;
    }
  }

  // A day's blocks with a white grip on every switch point; the selected
  // block outlined.
  _edBar(blocks, day) {
    const ed = this._ed;
    const sel = ed.sel[0] === day ? ed.sel[1] : -1;
    const bars = this._bars(blocks, ed.P).replace(/<b data-i="(\d+)"/g, (all, i) =>
      Number(i) === sel ? `<b class="sel" data-i="${i}"` : all,
    );
    const grips = blocks
      .slice(1)
      .map(([a], k) => `<i class="g" data-k="${k + 1}" style="left:${(a / 1440) * 100}%"></i>`)
      .join("");
    return bars + grips;
  }

  // One pointer model for the week grid: press near a switch point drags it,
  // press on a block and move drags the block, press and release taps
  // (select, or split a block that is already selected). A palette preset
  // tapped first makes a tap add an hour of it.
  _barDown(ev, bar, day) {
    if (ev.button !== undefined && ev.button > 0) return;
    const ed = this._ed;
    const perPx = 1440 / (bar.getBoundingClientRect().width || 1);
    const m0 = this._minuteAt(bar, ev.clientX);
    const start = ed.days[day].map((b) => b.slice());
    // Nearest switch point within reach (16 px either side)
    const k = nearestPoint(start, m0, 16 * perPx);
    const g = {
      bar,
      day,
      m0,
      start,
      k,
      i0: Math.max(
        0,
        start.findIndex(([a, e]) => a <= m0 && m0 < e),
      ),
      mode: ed.tool ? "tool" : k > 0 ? "point" : "block",
      x0: ev.clientX,
      y0: ev.clientY || 0,
      all: ed.days.map((bl) => bl.map((b) => b.slice())),
      lanes: this._dlg ? [...this._dlg.querySelectorAll(".bar.ed")] : [bar],
      moved: false,
    };
    if (ev.preventDefault) ev.preventDefault();
    capturePointer(bar, ev);
    const move = (e) => this._barMove(g, e);
    const up = (e) => {
      bar.removeEventListener("pointermove", move);
      bar.removeEventListener("pointerup", up);
      bar.removeEventListener("pointercancel", up);
      bar.classList.remove("dragging");
      if (!g.moved && e.type === "pointerup") this._barTap(day, m0, g.i0);
      else if (g.moved && g.mode === "tool") ed.tool = null; // one stroke per tap on a preset
      this._renderWide();
    };
    bar.addEventListener("pointermove", move);
    bar.addEventListener("pointerup", up);
    bar.addEventListener("pointercancel", up);
  }

  _barMove(g, e) {
    if (!g.moved && Math.abs(e.clientX - g.x0) < 6 && Math.abs((e.clientY || 0) - g.y0) < 6) return;
    g.moved = true;
    g.bar.classList.add("dragging");
    const m = this._minuteAt(g.bar, e.clientX);
    if (g.mode === "tool") this._dragPaint(g, m, e.clientY || 0);
    else if (g.mode === "point") this._dragPoint(g, m);
    else this._dragBlock(g, m);
  }

  // Paint the range under the pointer, on every day from the first to this one
  _dragPaint(g, m, y) {
    const ed = this._ed;
    const lo = snap(Math.min(g.m0, m));
    const hi = Math.max(lo + SNAP, snap(Math.max(g.m0, m)));
    const d1 = laneIndexAt(g.lanes, y, g.day);
    const [da, db] = [Math.min(g.day, d1), Math.max(g.day, d1)];
    g.all.forEach((bl, d) => {
      ed.days[d] = d >= da && d <= db ? paint(bl, lo, Math.min(hi, 1440), ed.tool) : bl.map((b) => b.slice());
      if (g.lanes[d] && d !== g.day) g.lanes[d].innerHTML = this._edBar(ed.days[d], d);
    });
    ed.sel = [
      g.day,
      Math.max(
        0,
        ed.days[g.day].findIndex(([a, x]) => a <= lo && lo < x),
      ),
    ];
    this._dragShow(g, m < g.m0 || Math.abs(m - g.m0) < 1 ? lo : hi);
  }

  _dragPoint(g, m) {
    const v = snap(m);
    this._ed.days[g.day] = moveBoundary(g.start, g.k, v);
    this._dragShow(g, Math.min(Math.max(v, g.start[g.k - 1][0]), g.start[g.k][1]));
  }

  _dragBlock(g, m) {
    const ed = this._ed;
    const [a, e, p] = g.start[g.i0];
    const to = Math.min(Math.max(snap(a + (m - g.m0)), 0), 1440 - (e - a));
    ed.days[g.day] = moveBlock(g.start, g.i0, to);
    ed.sel = [
      g.day,
      Math.max(
        0,
        ed.days[g.day].findIndex(([x, y, q]) => x <= to && to < y && q === p),
      ),
    ];
    this._dragShow(g, to);
  }

  // Redraw the dragged day with a bubble that shows the time.
  _dragShow(g, at) {
    g.bar.innerHTML = this._edBar(this._ed.days[g.day], g.day);
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.style.left = `${(at / 1440) * 100}%`;
    bubble.textContent = hm(at);
    g.bar.appendChild(bubble);
  }

  // A click that ends a preset drag is not a tap.
  _dragged() {
    return Date.now() - (this._dragEnd || 0) < 400;
  }

  // Drag a preset from the palette or the side panel onto a day: an hour of
  // it lands centred on the pointer, shown live while you drag. Dropped
  // outside the days, nothing changes.
  _presetDown(ev, el, preset) {
    if (ev.button !== undefined && ev.button > 0) return;
    const ed = this._ed;
    if (!ed.P[preset]) return;
    const all = ed.days.map((bl) => bl.map((b) => b.slice()));
    const bars = [...this._dlg.querySelectorAll(".bar.ed")];
    const x0 = ev.clientX;
    const y0 = ev.clientY || 0;
    let moved = false;
    let ghost = null;
    let drop = null;
    capturePointer(el, ev);
    const barAt = (x, y) =>
      bars.findIndex((b) => {
        const r = b.getBoundingClientRect();
        return x >= r.left - 8 && x <= r.left + r.width + 8 && y >= r.top - 3 && y <= r.top + r.height + 3;
      });
    const move = (e) => {
      const x = e.clientX;
      const y = e.clientY || 0;
      if (!moved && Math.abs(x - x0) < 6 && Math.abs(y - y0) < 6) return;
      if (!moved) {
        moved = true;
        ghost = document.createElement("div");
        ghost.className = "pghost";
        ghost.style.background = this._presetColor(ed.P, preset);
        ghost.style.color = preset === "off" ? "#c8c8c8" : "#1c1c1c";
        ghost.textContent = ed.P[preset].name;
        this._dlg.appendChild(ghost);
      }
      ghost.style.left = `${x}px`;
      ghost.style.top = `${y}px`;
      const d = barAt(x, y);
      const from = d < 0 ? 0 : Math.min(Math.max(snap(this._minuteAt(bars[d], x) - 30), 0), 1440 - 60);
      drop = d < 0 ? null : [d, from];
      bars.forEach((b, i) => {
        ed.days[i] = i === d ? paint(all[i], from, from + 60, preset) : all[i].map((q) => q.slice());
        b.innerHTML = this._edBar(ed.days[i], i);
      });
      if (d >= 0) {
        const bubble = document.createElement("div");
        bubble.className = "bubble";
        bubble.style.left = `${(from / 1440) * 100}%`;
        bubble.textContent = `${hm(from)} to ${hm(from + 60)}`;
        bars[d].appendChild(bubble);
      }
    };
    const up = (e) => {
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", up);
      if (ghost) ghost.remove();
      if (!moved) return; // a tap: the click handler picks or sets the preset
      this._dragEnd = Date.now();
      if (e.type === "pointercancel" || !drop) ed.days = all;
      else
        ed.sel = [
          drop[0],
          Math.max(
            0,
            ed.days[drop[0]].findIndex(([a, x]) => a <= drop[1] && drop[1] < x),
          ),
        ];
      ed.tool = null;
      this._renderWide();
    };
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
  }

  // Drag a day's name onto other days: every day passed gets a copy.
  _dayDown(ev, lab, day) {
    if (ev.button !== undefined && ev.button > 0) return;
    const ed = this._ed;
    const all = ed.days.map((bl) => bl.map((b) => b.slice()));
    const lanes = [...this._dlg.querySelectorAll(".lane")];
    const y0 = ev.clientY || 0;
    let moved = false;
    if (ev.preventDefault) ev.preventDefault();
    capturePointer(lab, ev);
    const laneAt = (y) => laneIndexAt(lanes, y, day);
    const move = (e) => {
      if (!moved && Math.abs((e.clientY || 0) - y0) < 6) return;
      moved = true;
      const d1 = laneAt(e.clientY || 0);
      const [da, db] = [Math.min(day, d1), Math.max(day, d1)];
      lanes.forEach((l, d) => {
        const on = d !== day && d >= da && d <= db;
        ed.days[d] = on ? all[day].map((b) => b.slice()) : all[d].map((b) => b.slice());
        l.classList.toggle("copysrc", d === day);
        l.classList.toggle("copydst", on);
        const bar = l.querySelector(".bar");
        if (bar) bar.innerHTML = this._edBar(ed.days[d], d);
      });
    };
    const up = (e) => {
      lab.removeEventListener("pointermove", move);
      lab.removeEventListener("pointerup", up);
      lab.removeEventListener("pointercancel", up);
      if (!moved && e.type === "pointerup") ed.sel = [day, 0];
      if (e.type === "pointercancel") ed.days = all;
      this._renderWide();
    };
    lab.addEventListener("pointermove", move);
    lab.addEventListener("pointerup", up);
    lab.addEventListener("pointercancel", up);
  }

  _barTap(day, m, i) {
    const ed = this._ed;
    const blocks = ed.days[day];
    if (ed.tool) {
      const from = Math.min(snap(m), 1440 - 60);
      ed.days[day] = paint(blocks, from, from + 60, ed.tool);
      ed.sel = [day, ed.days[day].findIndex(([a, e]) => a <= from && from < e)];
      ed.tool = null; // one block per tap on a preset, so the next tap selects again
    } else if (ed.sel[0] === day && ed.sel[1] === i) {
      // A second tap on the selected block splits it there
      const p = blocks[i][2];
      const other =
        Object.keys(ed.P)
          .filter((x) => x !== "off")
          .find((x) => x !== p) || "off";
      ed.days[day] = splitAt(blocks, i, m, other);
      const at = Math.min(blocks[i][1] - SNAP, Math.max(blocks[i][0] + SNAP, snap(m)));
      ed.sel = [
        day,
        Math.max(
          0,
          ed.days[day].findIndex(([a, e]) => a <= at && at < e),
        ),
      ];
    } else {
      ed.sel = [day, i];
    }
  }

  // Phone: one day as a list of switch points.
  _renderList() {
    const ed = this._ed;
    this._record();
    const day = ed.day;
    const P = ed.P;
    const blocks = ed.days[day];
    const options = Object.keys(P)
      .filter((k) => k !== "off")
      .concat(["off"]);
    const tooMany = this._tooMany();
    const html = `${this._head(ed.label, ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"][day])}
      <div style="display:flex;gap:8px;align-items:flex-start;flex-wrap:wrap"><div style="flex:1">${this._roomChipsHtml()}</div>${this._undoHtml()}</div>
      <div class="chips">${DAY_NAMES.map((n, d) => `<button class="chip${d === day ? " on" : ""}" data-day="${d}">${n}</button>`).join("")}</div>
      <div><div class="bar" style="height:22px;cursor:default">${this._bars(blocks, P, false)}</div>
        <div class="ticks" style="margin-left:0"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div></div>
      <fieldset><legend>Switch points</legend><div class="pts">
        ${listPointsHtml(blocks, options, P)}
      </div><button class="btn addpt" style="margin-top:6px">+ Add switch point</button></fieldset>
      <fieldset><legend>Also use for</legend><div class="chips">${DAY_NAMES.map((n, d) => (d === day ? "" : `<button class="chip${ed.also.has(d) ? " pick" : ""}" data-also="${d}">${n}</button>`)).join("")}</div></fieldset>
      ${tooMany ? `<div class="warnline">${esc(tooMany)}</div>` : ""}
      <div class="dbtns"><button class="btn cancel">Cancel</button><button class="btn primary save"${tooMany ? " disabled" : ""}>Save${
        ed.also.size
          ? ` ${[day, ...ed.also]
              .sort()
              .map((d) => DAY_NAMES[d])
              .join(" + ")}`
          : ""
      }</button></div>`;
    this._openDialog(html, (d) => {
      const copyAlso = () => this._copyAlso(day);
      this._wireUndo(d);
      this._wireRoomChips(d);
      d.querySelectorAll("[data-day]").forEach((c) =>
        c.addEventListener("click", () => {
          copyAlso();
          ed.day = Number(c.dataset.day);
          ed.also = new Set();
          this._renderList();
        }),
      );
      this._wireListPoints(d, day, options, copyAlso);
      d.querySelectorAll("[data-also]").forEach((c) =>
        c.addEventListener("click", () => {
          const o = Number(c.dataset.also);
          if (ed.also.has(o)) ed.also.delete(o);
          else ed.also.add(o);
          copyAlso();
          this._renderList();
        }),
      );
      d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
      d.querySelector(".save").addEventListener("click", () => {
        copyAlso();
        this._saveWeek();
      });
    });
  }

  // The switch points of the day: preset, time, remove, add.
  _wireListPoints(d, day, options, copyAlso) {
    const ed = this._ed;
    d.querySelectorAll(".pt").forEach((row) => {
      const i = Number(row.dataset.i);
      row.querySelector("select").addEventListener("change", (ev) => {
        ed.days[day][i][2] = ev.target.value;
        if (ev.target.value === "off") ed.days[day][i].length = 3;
        ed.days[day] = merge(ed.days[day]);
        copyAlso();
        this._renderList();
      });
      row.querySelector(".bychk").addEventListener("change", (ev) => {
        setBy(ed.days[day][i], ev.target.checked);
        copyAlso();
        this._renderList();
      });
      row.querySelector("input[type=time]").addEventListener("change", (ev) => {
        const m = snap(minutes(ev.target.value || "00:00"));
        const bl = ed.days[day];
        const lo = bl[i - 1][0] + SNAP;
        const hi = i + 1 < bl.length ? bl[i + 1][0] - SNAP : 1440 - SNAP;
        const v = Math.min(Math.max(m, lo), hi);
        bl[i][0] = v;
        bl[i - 1][1] = v;
        copyAlso();
        this._renderList();
      });
      row.querySelector(".rm").addEventListener("click", () => {
        const bl = ed.days[day];
        bl[i - 1][1] = bl[i][1];
        bl.splice(i, 1);
        ed.days[day] = merge(bl);
        copyAlso();
        this._renderList();
      });
    });
    d.querySelector(".addpt").addEventListener("click", () => {
      const bl = ed.days[day];
      const last = bl[bl.length - 1];
      const at = Math.min(1440 - SNAP, snap(last[0] + Math.max(SNAP, (last[1] - last[0]) / 2)));
      if (at > last[0]) {
        const other = options.find((k) => k !== last[2]) || last[2];
        ed.days[day] = paint(bl, at, last[1], other);
      }
      copyAlso();
      this._renderList();
    });
  }

  // "Also use for": the other days get a copy of this one.
  _copyAlso(day) {
    const ed = this._ed;
    ed.also.forEach((o) => {
      ed.days[o] = ed.days[day].map((x) => x.slice());
    });
  }

  async _saveWeek() {
    const ed = this._ed;
    if (this._tooMany()) return;
    const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: ed.entity, week: toWeek(ed.days) });
    if (ok) this._closeDialog();
  }

  // Copy a room's week to other rooms; warn first about presets they don't use.
  _copyDialog(entityId) {
    const s = this._state(entityId);
    if (!s) return;
    const week = s.attributes.schedule;
    const P = presetMap(s.attributes);
    const usedIds = new Set(
      weekBlocks(week)
        .flat()
        .map((b) => b[2])
        .filter((p) => p !== "off"),
    );
    const targets = this._houseRooms(this._rooms()).filter((r) => {
      const t = this._state(r.entity);
      return r.entity !== entityId && t && t.attributes.schedule_state !== undefined && t.state !== "unavailable";
    });
    const picked = new Set();
    const render = () => {
      const warn = [...picked]
        .map((id) => {
          const tp = presetMap(this._state(id).attributes);
          const missing = [...usedIds]
            .filter((p) => tp[p] && tp[p].temperature === null)
            .map((p) => (P[p] ? P[p].name : p));
          const name = targets.find((r) => r.entity === id).label;
          return missing.length ? `${name} doesn't use ${missing.join(", ")}: that becomes Off there.` : null;
        })
        .filter(Boolean);
      const html = `${this._head("Copy schedule", `From ${(this._rows.get(entityId) || { room: { label: entityId } }).room.label} to`)}
        <div class="chips">${targets.map((r) => `<button class="chip${picked.has(r.entity) ? " pick" : ""}" data-e="${esc(r.entity)}">${esc(r.label)}</button>`).join("")}</div>
        ${warn.map((w) => `<div class="warnline">${esc(w)}</div>`).join("")}
        <div class="hint">The rooms you pick get this week; their changes by hand end.</div>
        <div class="dbtns"><button class="btn cancel">Cancel</button><button class="btn primary go"${picked.size ? "" : " disabled"}>${warn.length ? "Copy anyway" : "Copy"}</button></div>`;
      this._openDialog(html, (d) => {
        d.querySelectorAll("[data-e]").forEach((c) =>
          c.addEventListener("click", () => {
            if (picked.has(c.dataset.e)) picked.delete(c.dataset.e);
            else picked.add(c.dataset.e);
            render();
          }),
        );
        d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
        d.querySelector(".go").addEventListener("click", async () => {
          for (const id of picked) await this._call(INTEGRATION, "set_schedule", { entity_id: id, week });
          this._closeDialog();
        });
      });
    };
    render();
  }

  // ---------------------------------------------------------------- dialogs
  _openDialog(html, wire) {
    this._closeDialog();
    const d = document.createElement("div");
    d.className = "dlg";
    d.innerHTML = `<div class="dbox" role="dialog" aria-modal="true">${html}</div>`;
    d.addEventListener("click", (ev) => {
      if (ev.target === d) this._closeDialog();
    });
    this.shadowRoot.appendChild(d);
    this._dlg = d;
    const close = d.querySelector(".dclose");
    if (close) close.addEventListener("click", () => this._closeDialog());
    wire(d);
    const first = d.querySelector("input:checked, button.primary");
    if (first && first.focus) first.focus();
  }

  _closeDialog() {
    if (this._dlg) this._dlg.remove();
    this._dlg = null;
  }

  _head(title, sub) {
    return `<div class="dhead"><div><div class="dtitle">${esc(title)}</div><div class="dsub">${esc(sub || "")}</div></div>
      <button class="dclose" aria-label="Close"><ha-icon icon="mdi:close"></ha-icon></button></div>`;
  }

  _opt(name, value, title, small, checked) {
    return `<label class="opt"><input type="radio" name="${name}" value="${esc(value)}"${checked ? " checked" : ""}><span><b>${esc(title)}</b>${small ? `<small>${esc(small)}</small>` : ""}</span></label>`;
  }

  // "Keep this until" (set_override): on a room with a schedule until a
  // schedule change, with scheduling off for the room's own time.
  // Type a value or hold − or +; above the room temperature turns an off room on.
  _targetTap(entityId) {
    const s = this._state(entityId);
    const r = this._rows.get(entityId);
    if (!s || !r || BAD.includes(s.state)) return;
    const a = s.attributes;
    const scheduled = ["active", "suspended"].includes(a.schedule_state);
    const mine = ["off", undefined].includes(a.schedule_state);
    if (!scheduled && !mine) return;
    const isOff = s.state === "off";
    const t = {
      entityId,
      r,
      a,
      isOff,
      step: this._step(r.room, a),
      value: num(this._rowTarget(r, a, isOff)) ?? 20,
      ...tempRange(a),
    };
    const html = scheduled ? this._keepUntilHtml(r, a) : this._keepForHtml(r, a, isOff);
    this._openDialog(html, (d) => this._wireTarget(d, t));
  }

  // A scheduled room: keep the value until the next change, for hours, or until changed.
  _keepUntilHtml(r, a) {
    const P = presetMap(a);
    const nc = a.next_change;
    const past = (h) =>
      nc && new Date(nc.at) < new Date(Date.now() + h * 3600e3) ? `, past the ${hhmm(nc.at)} change` : "";
    const o = a.override;
    const says = nc
      ? `Schedule says ${P[a.preset_mode] ? P[a.preset_mode].name : ""} until ${hhmm(nc.at)}`
      : "Follows its schedule";
    const next = nc ? `${P[nc.preset] ? P[nc.preset].name : nc.preset} at ${hhmm(nc.at)}` : "";
    return `${this._head(r.room.label, says)}${this._dset(a)}
        <fieldset><legend>Keep this until</legend>
          ${this._opt("until", "next_change", "Next schedule change", next, !o || !!o.until)}
          ${this._opt("until", "1", "1 hour", `until ${laterTime(1)}${past(1)}`, false)}
          ${this._opt("until", "3", "3 hours", `until ${laterTime(3)}${past(3)}`, false)}
          ${this._opt("until", "permanent", "Until I change it", "schedule off for this room until Back to schedule", !!o && !o.until)}
        </fieldset>
        <label class="opt"><input type="checkbox" class="keep"${o && o.keep_when_away ? " checked" : ""}><span><b>Keep when everyone is away</b>
          <small>Off: this change ends when the house goes away. On: for a visitor Home Assistant doesn't track.</small></span></label>
        <div class="dbtns"><button class="btn back">Back to schedule</button><button class="btn primary set"></button></div>`;
  }

  // Scheduling off: the change ends after the room's own time, then the room goes back
  _keepForHtml(r, a, isOff) {
    const m = a.manual;
    const own = num(a.manual_change_hours) ?? 3;
    const back = manualBack(m, presetMap(a), isOff, a);
    const sub =
      m && m.until ? `Changed by hand until ${this._when(m.until)}, then ${back}` : "Scheduling off · you control it";
    const choices = own > 0 ? [["next_change", `${hoursText(own)}`, `the room setting · until ${laterTime(own)}`]] : [];
    [1, 3].filter((h) => h !== own).forEach((h) => choices.push([String(h), hoursText(h), `until ${laterTime(h)}`]));
    const untilChanged = !!m && !m.until;
    return `${this._head(r.room.label, sub)}${this._dset(a)}
        <fieldset><legend>Keep this for</legend>
          ${choices.map(([v, t, small], i) => this._opt("until", v, t, small, i === 0 && !untilChanged)).join("")}
          ${this._opt("until", "permanent", "Until I change it", "no end: the room keeps this", own <= 0 || untilChanged)}
        </fieldset>
        <div class="hint">Then the room goes back to ${esc(back)}. Above the room temperature turns the room on.</div>
        <div class="dbtns">${m ? '<button class="btn back">Back now</button>' : ""}<button class="btn primary set"></button></div>`;
  }

  _wireTarget(d, t) {
    const input = d.querySelector(".dv input");
    const clamp = (v) => Math.round(Math.min(t.max, Math.max(t.min, Math.round(v / t.step) * t.step)) * 100) / 100;
    const show = () => {
      if (document.activeElement !== input) input.value = fmt(t.value);
      d.querySelector(".set").textContent =
        t.isOff && t.value > num(t.a.current_temperature) ? `Heat to ${fmt(t.value)}°` : `Set ${fmt(t.value)}°`;
    };
    const move = (dir) => {
      t.value = clamp(t.value + dir * t.step);
      show();
    };
    holdRepeat(d.querySelector(".ddown"), () => move(-1));
    holdRepeat(d.querySelector(".dup"), () => move(1));
    input.addEventListener("focus", () => input.select());
    input.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") input.blur();
    });
    input.addEventListener("change", () => {
      const v = typedTemp(input.value);
      if (v !== null) t.value = clamp(v);
      input.value = fmt(t.value);
      show();
    });
    const back = d.querySelector(".back");
    if (back)
      back.addEventListener("click", () => {
        this._call(INTEGRATION, "resume_schedule", { entity_id: t.entityId });
        this._closeDialog();
      });
    d.querySelector(".set").addEventListener("click", () => {
      const typed = typedTemp(input.value);
      if (typed !== null) t.value = clamp(typed);
      this._setOverride(d, t);
    });
    show();
  }

  _setOverride(d, t) {
    const until = d.querySelector('input[name="until"]:checked').value;
    const data = { entity_id: t.entityId, temperature: t.value };
    const keep = d.querySelector(".keep");
    if (keep) data.keep_when_away = keep.checked;
    if (/^\d+(\.\d+)?$/.test(until)) data.duration = { hours: Number(until) };
    else data.until = until;
    t.r.pending = null;
    this._call(INTEGRATION, "set_override", data);
    this._closeDialog();
  }

  // The value of the target dialog: − or + (hold repeats) around a value you can type
  _dset(a) {
    return `<div class="dset"><button class="adj ddown" aria-label="Lower target"><ha-icon icon="mdi:minus"></ha-icon></button>
      <div class="dval"><label class="dv"><input type="text" inputmode="decimal" enterkeyhint="done" aria-label="Target temperature"><span>°</span></label><small>now ${fmt(a.current_temperature)}°</small></div>
      <button class="adj dup" aria-label="Raise target"><ha-icon icon="mdi:plus"></ha-icon></button></div>`;
  }

  // Every room without a schedule, also the ones this card doesn't list
  // (a card with `thermostats`), each with Make schedule and Scheduling off.
  _noSchedDialog() {
    const rooms = this._houseRooms(this._rooms()).filter((r) => {
      const t = this._state(r.entity);
      return t && t.attributes.schedule_state === "none";
    });
    if (!rooms.length) return this._closeDialog();
    const html = `${this._head("Rooms without a schedule", "Each holds the Temperature without schedule until you choose")}
      <div class="lanes">${rooms
        .map(
          (
            r,
          ) => `<div class="dbtns" style="align-items:center"><span style="flex:1;font-weight:500">${esc(r.label)}</span>
        <button class="btn primary make" data-e="${esc(r.entity)}" style="flex:none">Make schedule</button><button class="btn mine" data-e="${esc(r.entity)}" style="flex:none">Scheduling off</button></div>`,
        )
        .join("")}</div>
      <div class="hint">Make schedule starts with Eco, Warm 07:00 to 22:00, Eco, every day. Scheduling off: the room is yours, with presets and targets set by hand.</div>`;
    this._openDialog(html, (d) => {
      d.querySelectorAll(".make").forEach((b) =>
        b.addEventListener("click", () => this._makeDialog(b.dataset.e, () => this._noSchedDialog())),
      );
      d.querySelectorAll(".mine").forEach((b) =>
        b.addEventListener("click", async () => {
          await this._call(INTEGRATION, "set_schedule", { entity_id: b.dataset.e, scheduling: "off" });
          setTimeout(() => this._noSchedDialog(), 300);
        }),
      );
    });
  }

  _roomLabel(entityId) {
    const r = this._houseRooms(this._rooms()).find((x) => x.entity === entityId);
    const s = this._state(entityId);
    return r ? r.label : (s && s.attributes.friendly_name) || entityId;
  }

  // Make schedule: the default week, every day; save is enough.
  _makeDialog(entityId, after = null) {
    const s = this._state(entityId);
    if (!s) return;
    const r = { room: { label: this._roomLabel(entityId) } };
    const P = presetMap(s.attributes);
    const blocks = weekBlocks(defaultWeek())[0];
    const t = (p) => (P[p] && P[p].temperature !== null ? ` ${fmt(P[p].temperature)}°` : "");
    const html = `${this._head(r.room.label, "Start with this day, every day; change it in the Week view later.")}
      <div><div class="bar" style="height:22px;cursor:default">${this._bars(blocks, P)}</div>
        <div class="ticks" style="margin-left:0"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div></div>
      <div class="hint">${esc(P.eco ? P.eco.name : "Eco")}${t("eco")} until 07:00, ${esc(P.warm ? P.warm.name : "Warm")}${t("warm")} until 22:00, then ${esc(P.eco ? P.eco.name : "Eco")} again.</div>
      <div class="dbtns"><button class="btn cancel">Cancel</button><button class="btn primary save">Save schedule</button></div>`;
    this._openDialog(html, (d) => {
      d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
      d.querySelector(".save").addEventListener("click", async () => {
        const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: entityId, week: defaultWeek() });
        if (after && ok) setTimeout(after, 300);
        else this._closeDialog();
      });
    });
  }

  // Guest mode: someone is home, until switched off or a set time.
  _guestDialog() {
    const id = this._guest;
    const gs = this._state(id);
    if (!gs) return;
    const on = gs.state === "on";
    const end = new Date(Date.now() + 24 * 3600e3);
    const local = `${end.getFullYear()}-${pad(end.getMonth() + 1)}-${pad(end.getDate())}T${pad(end.getHours())}:00`;
    const html = `${this._head("Someone is home", "For visitors Home Assistant doesn't track. Presence is ignored and every room follows its schedule, as if you were home.")}
      <fieldset><legend>Ends</legend>
        ${this._opt("ends", "off", "Until I turn it off", "stays on when you come home and leave again", true)}
        <label class="opt"><input type="radio" name="ends" value="at"><span><b>At a set time</b><input type="datetime-local" class="at" value="${local}"></span></label>
      </fieldset>
      <div class="dbtns">${on ? `<button class="btn stop">Turn off</button>` : ""}<button class="btn primary start">${on ? "Save" : "Start guest mode"}</button></div>`;
    this._openDialog(html, (d) => {
      const stop = d.querySelector(".stop");
      if (stop)
        stop.addEventListener("click", () => {
          this._call(INTEGRATION, "set_guest_mode", { on: false });
          this._closeDialog();
        });
      d.querySelector(".at").addEventListener("focus", () => {
        d.querySelector('input[value="at"]').checked = true;
      });
      d.querySelector(".start").addEventListener("click", () => {
        const data = { on: true };
        if (d.querySelector('input[name="ends"]:checked').value === "at")
          data.until = new Date(d.querySelector(".at").value).toISOString();
        this._call(INTEGRATION, "set_guest_mode", data);
        this._closeDialog();
      });
    });
  }

  _step(room, a) {
    return Number(room.step || this._config.step || a.target_temp_step || 0.5);
  }

  // Where an off room starts: with scheduling off its room temperature
  // on the step (the integration turns a room on there), with a schedule what
  // the schedule says.
  _offTarget(room, a) {
    const cur = num(a.current_temperature);
    if (!["off", undefined].includes(a.schedule_state) || cur === null) return a.temperature;
    const step = this._step(room, a);
    const v = Math.round(cur / step) * step;
    return Math.round(Math.min(a.max_temp ?? 30, Math.max(a.min_temp ?? 5, v)) * 100) / 100;
  }

  _adjust(entityId, dir) {
    const r = this._rows.get(entityId);
    const s = this._state(entityId);
    if (!r || !s) return;
    const a = s.attributes;
    const step = this._step(r.room, a);
    const min = a.min_temp ?? 5;
    const max = a.max_temp ?? 30;
    const start = s.state === "off" ? this._offTarget(r.room, a) : a.temperature;
    const base = Number(r.pending !== null ? r.pending : (start ?? min));
    let v = Math.round((base + dir * step) / step) * step;
    v = Math.round(Math.min(max, Math.max(min, v)) * 100) / 100;
    r.pending = v;

    // One service call after the last tap, so the TRVs are written once.
    clearTimeout(r.timer);
    clearTimeout(r.clear);
    r.timer = setTimeout(() => {
      r.timer = null;
      this._hass.callService("climate", "set_temperature", { entity_id: entityId, temperature: v });
      // Fallback if HA never confirms (rejected call, rounding)
      r.clear = setTimeout(() => {
        r.pending = null;
        this._update();
      }, 5000);
      this._update();
    }, 800);
    this._update();
  }

  _modeTap(entityId) {
    const r = this._rows.get(entityId);
    const s = this._state(entityId);
    if (!s) return;
    const modes = s.attributes.hvac_modes || [];
    const onMode =
      (r && r.room.on_mode) ||
      this._config.on_mode ||
      (modes.includes("heat") ? "heat" : modes.find((m) => m !== "off"));
    this._hass.callService("climate", "set_hvac_mode", {
      entity_id: entityId,
      hvac_mode: s.state === "off" ? onMode : "off",
    });
  }

  _moreInfo(entityId) {
    if (!entityId) return;
    const ev = new Event("hass-more-info", { bubbles: true, composed: true });
    ev.detail = { entityId };
    this.dispatchEvent(ev);
  }
}

/* ---------- Visual editor ---------- */

const SCHEMA = [
  { name: "title", selector: { text: {} } },
  { name: "thermostats", selector: { entity: { domain: "climate", multiple: true } } },
  { name: "show_off", selector: { boolean: {} } },
  { name: "boiler", selector: { entity: { domain: "binary_sensor" } } },
  { name: "hot_water", selector: { entity: { domain: "binary_sensor" } } },
  { name: "flame", selector: { entity: { domain: "binary_sensor" } } },
  { name: "modulation", selector: { entity: { domain: "sensor" } } },
  { name: "ch_enabled", selector: { entity: { domain: ["switch", "input_boolean"] } } },
  { name: "pressure", selector: { entity: { domain: "sensor" } } },
  { name: "fault", selector: { entity: { domain: "binary_sensor" } } },
  { name: "water_flow", selector: { entity: { domain: "sensor" } } },
  { name: "flow_temp", selector: { entity: { domain: "sensor" } } },
  { name: "return_temp", selector: { entity: { domain: "sensor" } } },
  { name: "flow_setpoint", selector: { entity: { domain: ["number", "sensor", "input_number"] } } },
  { name: "history_hours", selector: { number: { min: 0, max: 168, step: 1, mode: "box", unit_of_measurement: "h" } } },
  {
    type: "expandable",
    name: "colors",
    title: "Colors",
    schema: [
      {
        type: "grid",
        name: "",
        schema: Object.keys(COLORS).map((k) => ({ name: k, label: COLOR_LABELS[k], selector: { text: {} } })),
      },
    ],
  },
  {
    type: "grid",
    name: "",
    schema: [
      {
        name: "pressure_min",
        selector: { number: { min: 0, max: 3, step: 0.1, mode: "box", unit_of_measurement: "bar" } },
      },
      {
        name: "pressure_max",
        selector: { number: { min: 0, max: 4, step: 0.1, mode: "box", unit_of_measurement: "bar" } },
      },
      { name: "step", selector: { number: { min: 0.1, max: 1, step: 0.1, mode: "box", unit_of_measurement: "°" } } },
    ],
  },
];

const LABELS = {
  title: "Title",
  thermostats: "Rooms (empty: all rooms of Cloudless Multiroom Thermostat)",
  show_off: "Show rooms that are off",
  boiler: "Central heating active",
  hot_water: "Hot water active",
  flame: "Flame on",
  modulation: "Relative modulation level",
  ch_enabled: "Central heating enabled",
  pressure: "CH water pressure",
  fault: "Boiler fault indication",
  water_flow: "Water flow (L/min, optional)",
  flow_temp: "Flow water temperature (Boiler view)",
  return_temp: "Return water temperature (Boiler view)",
  flow_setpoint: "Flow setpoint (Boiler view, optional)",
  history_hours: "Boiler view: hours of history (0: no Boiler view)",
  pressure_min: "Low pressure threshold",
  pressure_max: "High pressure threshold",
  step: "Setpoint step",
};

async function loadHaForm() {
  if (customElements.get("ha-form")) return;
  const helpers = await window.loadCardHelpers?.();
  if (!helpers) return;
  const card = await helpers.createCardElement({ type: "entities", entities: [] });
  await card.constructor.getConfigElement();
}

class HeatingControlCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  async connectedCallback() {
    await loadHaForm();
    this._render();
  }

  _render() {
    if (!this._hass || !this._config || !customElements.get("ha-form")) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.schema = SCHEMA;
      this._form.computeLabel = (s) => s.label || LABELS[s.name] || s.name;
      this._form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        const cfg = { ...ev.detail.value };
        if (Array.isArray(cfg.thermostats) && !cfg.thermostats.length) delete cfg.thermostats;
        if (cfg.colors) {
          const col = Object.fromEntries(Object.entries(cfg.colors).filter(([, v]) => v !== "" && v != null));
          if (Object.keys(col).length) cfg.colors = col;
          else delete cfg.colors;
        }
        this._config = cfg;
        this.dispatchEvent(
          new CustomEvent("config-changed", {
            detail: { config: this._config },
            bubbles: true,
            composed: true,
          }),
        );
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    // Objects in YAML (entity + name) show as plain entities in the editor.
    const data = { ...this._config };
    if (Array.isArray(data.thermostats))
      data.thermostats = data.thermostats.map((t) => (typeof t === "string" ? t : t.entity));
    this._form.data = data;
  }
}

if (!customElements.get("heating-control-card")) {
  customElements.define("heating-control-card", HeatingControlCard);
}
if (!customElements.get("heating-control-card-editor")) {
  customElements.define("heating-control-card-editor", HeatingControlCardEditor);
}

// Once, also when a separately installed copy of the card loaded first.
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "heating-control-card"))
  window.customCards.push({
    type: "heating-control-card",
    name: "Cloudless Thermostat Card",
    description:
      "Heating control for every room of Cloudless Multiroom Thermostat (formerly Heating Control Card): the room the boiler heats for, boiler status and pressure warning.",
    preview: true,
  });

console.info(`%c HEATING-CONTROL-CARD %c ${VERSION} `, "background:#ff5722;color:#fff", "");
