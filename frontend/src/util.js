import { tr, trMark } from "./i18n.js";

export const VERSION = "2.7.3";

export const INTEGRATION = "cloudless_multiroom_thermostat";
// The integration's learning entities (translation key: what the Learning view calls it).
export const LEARN_KEYS = {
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
export const LEARN_FEATURES = [
  ["gas", trMark("Gas per degree-day")],
  ["night", trMark("Night cooldown model")],
  ["pid", trMark("PID advice")],
];
// Why a warm-up isn't used for the advice (invalid_reasons), in words
export const SKIP_TEXT = {
  too_short: trMark("too short"),
  other_room: trMark("not the room to follow"),
  winner_changed: trMark("another room took over"),
  target_changed: trMark("target changed by hand"),
  schedule_changed: trMark("schedule changed"),
  garden_doors: trMark("window open"),
  hot_water: trMark("long hot water run"),
  target_not_reached: trMark("target not reached"),
  max_ch_changed: trMark("flow limit changed"),
  heating_stopped: trMark("heating stopped"),
};
// Causes first, consequences (too short, target not reached) last: the first is shown as the main reason
export const SKIP_ORDER = [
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
export const HISTORY_DAYS = 14;
const skipTexts = (reasons) => {
  const rank = (x) => {
    const i = SKIP_ORDER.indexOf(x);
    return i < 0 ? SKIP_ORDER.length : i;
  };
  return [...reasons]
    .sort((a, b) => rank(a) - rank(b))
    .map((x) => (SKIP_TEXT[x] ? tr(SKIP_TEXT[x]) : String(x).replace(/_/g, " ")));
};
/** The main reason a warm-up isn't used, in words (causes before consequences). */
export const mainSkip = (reasons) => skipTexts(reasons)[0] || tr("unknown");
/** Why a warm-up isn't used, in words: the main reason first (causes before consequences). */
export const skipText = (reasons) => {
  const texts = skipTexts(reasons);
  if (texts.length < 2) return tr("Not used: {reason}", { reason: texts[0] || tr("unknown") });
  return `${tr("Not used: {reason} and {n} more", { reason: texts[0], n: texts.length - 1 })} (${texts.join(", ")})`;
};
// The hold profile's time of day blocks (hold_core.BLOCKS), in the order of the day
export const HOLD_BLOCKS = [
  ["0_10", trMark("before 10:00")],
  ["10_13", trMark("10:00 to 13:00")],
  ["13_15", trMark("13:00 to 15:00")],
  ["15_24", trMark("after 15:00")],
];
export const TABS = [
  ["rooms", trMark("Rooms")],
  ["shadow", trMark("Shadow")],
  ["today", trMark("Today")],
  ["week", trMark("Week")],
  ["learning", trMark("Learning")],
  ["boiler", trMark("Boiler")],
];
// Shadow report flags (#282).
export const SHADOW_FLAGS = {
  closed_valves: trMark("heating on while every valve was closed"),
  nobody_home: trMark("heating on with nobody home"),
};

// Room roles the integration sets (attribute `role`).
export const ROLES = ["winner", "passenger", "calls_for_heat", "waiting", "reached", "paused", "off"];

export const DEFAULTS = {
  title: trMark("Heating"),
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
export const BOILER_FROM_INTEGRATION = ["flow_temp", "return_temp", "flow_setpoint"];

// colors key -> CSS variable and default.
export const COLORS = {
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
export const COLOR_LABELS = {
  heating: trMark("Heating"),
  hot_water: trMark("Hot water"),
  pumping: trMark("Pumping"),
  idle: trMark("Idle"),
  offline: trMark("Offline"),
  fault: trMark("Fault"),
  warning: trMark("Pressure warning"),
  room: trMark("Rooms in heat"),
  water: trMark("Water flow"),
  accent: trMark("Accent (buttons, selection)"),
  override: trMark("Change by hand"),
};

// Preset colours when a preset has none of its own (set in the presets dialog).
export const PRESET_COLORS = { eco: "#2f8f83", warm: "#ff8100", off: "#3d3d3d" };
export const PALETTE = ["#9b8bd6", "#5c9ded", "#d6a23a", "#c76fa8", "#6fbf73", "#e07a5f", "#8d99ae", "#4db6ac"];
export const SUN = "#f5c242";

export const cssColor = (v) => {
  if (Array.isArray(v) && v.length === 3 && v.every((n) => num(n) !== null)) return `rgb(${v.map(Number).join(",")})`;
  return typeof v === "string" && v.trim() ? v.trim() : null;
};

export const BAD = ["unknown", "unavailable", "none", ""];
export const num = (v) => (v === undefined || v === null || v === "" || isNaN(Number(v)) ? null : Number(v));
export const fmt = (v, d = 1) => (num(v) === null ? "--" : Number(v).toFixed(d));
export const esc = (s) => String(s).replace(/[&<>"']/g, (ch) => `&#${ch.charCodeAt(0)};`);
export const pad = (n) => String(n).padStart(2, "0");
// The house's time zone (hass.config.time_zone): schedules run on its clock, not the browser's.
let houseClock = null;
let houseZone = null;
export function setTimeZone(zone) {
  if (zone === houseZone) return;
  houseZone = zone;
  houseClock = null;
  try {
    if (zone) {
      const part = "2-digit";
      houseClock = new Intl.DateTimeFormat("en-US", {
        timeZone: zone,
        hourCycle: "h23",
        year: "numeric",
        month: part,
        day: part,
        hour: part,
        minute: part,
        second: part,
      });
    }
  } catch {
    // A zone this browser doesn't know: its own clock then
  }
}

/** A Date whose getHours(), getDate() and so on read the house's clock at that moment. */
export function wall(when = Date.now()) {
  const d = new Date(when);
  if (!houseClock || isNaN(d.getTime())) return d;
  const p = Object.fromEntries(houseClock.formatToParts(d).map((x) => [x.type, Number(x.value)]));
  return new Date(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
}

/** The moment the house's clock shows "YYYY-MM-DDTHH:mm" (a datetime-local value). */
export function fromWall(text) {
  const asBrowser = new Date(text).getTime();
  // Twice: the first guess can sit on the other side of a clock change.
  let at = asBrowser - (wall(asBrowser).getTime() - asBrowser);
  at += asBrowser - wall(at).getTime();
  return new Date(at);
}

// The integration's entities, looked up once per entity registry: Home Assistant hands the card a new
// state object on every change, and searching everything each time is slow.
const ownCache = new WeakMap();
export function ownIds(entities) {
  if (!entities) return [];
  let ids = ownCache.get(entities);
  if (!ids) {
    ids = Object.keys(entities).filter((id) => entities[id].platform === INTEGRATION);
    ownCache.set(entities, ids);
  }
  return ids;
}

// Wall time in the house of an ISO time from the integration, e.g. 17:00
export const hhmm = (iso) => {
  const d = iso ? wall(iso) : null;
  return d && !isNaN(d.getTime()) ? `${pad(d.getHours())}:${pad(d.getMinutes())}` : "";
};
export const minutes = (t) => {
  const [h, m] = String(t).split(":").map(Number);
  return h * 60 + m;
};
// A typed temperature: comma or point, with or without °
export const typedTemp = (text) => num(String(text).replace(",", ".").replace(/[°\s]/g, ""));

// Tap steps once; hold repeats, speeding up the longer it is held
export function holdRepeat(btn, step) {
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
export function presetMap(a) {
  const out = { off: { name: tr("Off"), color: PRESET_COLORS.off, temperature: null } };
  (a.presets || []).forEach((p, i) => {
    out[p.id] = {
      name: p.name,
      color: p.color || PRESET_COLORS[p.id] || PALETTE[(i - 2 + PALETTE.length) % PALETTE.length],
      temperature: p.temperature,
    };
  });
  return out;
}
