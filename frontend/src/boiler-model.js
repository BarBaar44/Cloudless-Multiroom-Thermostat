import { dateLocale, tr, trMark } from "./i18n.js";
import { hm } from "./schedule-model.js";
import { clampRange } from "./zoom.js";
import { BAD, esc, hhmm, num, pad } from "./util.js";

/* ---------- Boiler view (#317) ---------- */

// Fetch the boiler history again after this many ms while the Boiler view is open.
export const BOILER_REFRESH_MS = 5 * 60 * 1000;
// Periods offered in the Boiler view, in hours.
export const BOILER_PERIODS = [6, 24, 72, 168];
// Zoom: the shortest window, and what one ctrl+wheel step or the zoom out button does.
export const BOILER_MIN_ZOOM_MS = 10 * 60 * 1000;

// A view window [a, b] inside [t0, t1], at least BOILER_MIN_ZOOM_MS wide (null: the whole period).
export function clampView(a, b, t0, t1) {
  return clampRange(a, b, t0, t1, BOILER_MIN_ZOOM_MS);
}

// A condensing boiler condenses with its return water below about this temperature.
export const CONDENSING_RETURN = 55;
// Burns shorter than this on average, with at least SHORT_CYCLE_STARTS starts, count as short cycling.
export const SHORT_BURN_MIN = 10;
export const SHORT_CYCLE_STARTS = 6;

// Room roles drawn in the Boiler view, with the words for them.
export const ROOM_LANES = [
  ["winner", trMark("Drives the boiler")],
  ["calls_for_heat", trMark("Calls for heat")],
  ["passenger", trMark("Heats along")],
  ["takes_excess_heat", trMark("Takes excess heat")],
];

// What the legend of the Boiler view can hide and show, one tap each.
export const BOILER_SERIES = [
  "flow",
  "ret",
  "set",
  "fire",
  "dhw",
  "dem",
  "pump",
  "mod",
  "cond",
  "winner",
  "calls_for_heat",
  "passenger",
  "takes_excess_heat",
];

// Recorder history (compressed: s = state, a = attributes, lu/lc = seconds) as [ms, value] points,
// oldest first. pick takes the value from a point: the state, or for a room its role.
export function histPoints(list, pick = (p) => p.s) {
  return (list || [])
    .map((p) => [Math.round(Number(p.lu ?? p.lc) * 1000), String(pick(p))])
    .filter(([t]) => !isNaN(t))
    .sort((a, b) => a[0] - b[0]);
}

// The state at every moment of [t0, t1] as [from, to, state] spans.
export function histSpans(points, t0, t1) {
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
export function walkSpans(series, t0, t1, fn) {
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
export function spansByValue(spans) {
  const out = {};
  spans.forEach(([a, b, v]) => addSpan((out[v] = out[v] || []), a, b));
  return out;
}

export const spanMs = (spans) => (spans || []).reduce((sum, [a, b]) => sum + (b - a), 0);

// The time any of the given span lists is on, as merged spans (floor pumps of several rooms: any on).
export function unionSpans(lists) {
  const out = [];
  lists
    .flat()
    .sort((x, y) => x[0] - y[0])
    .forEach(([a, b]) => {
      const last = out[out.length - 1];
      if (last && a <= last[1]) last[1] = Math.max(last[1], b);
      else out.push([a, b]);
    });
  return out;
}

// Add [a, b] to merged spans.
export function addSpan(spans, a, b) {
  const last = spans[spans.length - 1];
  if (last && last[1] === a) last[1] = b;
  else spans.push([a, b]);
}

// "3 h 20 min", "45 min"
export function duration(ms) {
  const m = Math.round(ms / 60000);
  return m >= 60 ? tr("{h} h {m} min", { h: Math.floor(m / 60), m: pad(m % 60) }) : tr("{m} min", { m });
}

// While the burner fires for heating: the time with a known return (and below CONDENSING_RETURN), and
// flow minus return weighted by time.
export function addHeating(st, ms, flow, ret) {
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
export function boilerStats(sp, t0, t1) {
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
export function linePath(points, t0, t1, lo, hi, H, skipZero = false) {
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
export function isTopUp(r) {
  if (r.kind) return r.kind === "top_up";
  return num(r.target) !== null && num(r.start_temp) !== null && r.target - r.start_temp < 0.5;
}

// "Today 06:15", or "Mon 8 06:15" (the history spans two weeks)
export function dayTime(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return "";
  const day =
    d.toDateString() === new Date().toDateString()
      ? tr("Today")
      : `${d.toLocaleDateString(dateLocale(), { weekday: "short" })} ${d.getDate()}`;
  return `${day} ${hhmm(iso)}`;
}

export function comingHtml(coming) {
  coming.sort((x, y) => x.at - y.at);
  const grouped = [];
  coming.forEach((c) => {
    const same = grouped.find((g) => g.at === c.at && g.text === c.text);
    if (same) same.room += `, ${c.room}`;
    else grouped.push({ ...c });
  });
  if (!grouped.length) return `<div class="hint">${esc(tr("Nothing more changes today."))}</div>`;
  return grouped
    .slice(0, 6)
    .map(
      (c) =>
        `<div class="citem"><b>${hm(c.at)}</b><i style="background:${esc(c.color)}"></i><span>${esc(c.room)}<small>${esc(c.text)}</small></span></div>`,
    )
    .join("");
}

export const isOnState = (state) => !!state && state.state === "on";
export const isOffState = (state) => !!state && state.state === "off";

export const isBad = (state) => !!state && BAD.includes(state.state);

// One room or several: two texts, {room} and {n}.
export const roomsText = (list, one, many) =>
  list.length === 1 ? tr(one, { room: list[0].label }) : tr(many, { n: list.length });

// The status line when no room wins: the boiler's activity, and the rooms waiting for heat.
export function idleSub(h, activity) {
  const note =
    !h.chOff && !h.calling.length && h.waiting.length
      ? roomsText(h.waiting, trMark("{room} waiting"), trMark("{n} rooms waiting"))
      : "";
  return [activity.charAt(0).toUpperCase() + activity.slice(1), note].filter(Boolean).join(" · ");
}

// The header line when no room wins: nothing set to heat, or every room at target.
export function idleHeadline(b, h) {
  if (b.dhw) return tr("Hot water");
  if (!h.anyHeat || h.chOff) return tr("Heating off");
  if (h.awayAll) return tr("Heating off · nobody home");
  if (h.allPaused) return tr("Heating paused");
  if (h.calling.length) return roomsText(h.calling, trMark("{room} calls for heat"), trMark("{n} rooms call for heat"));
  // Not at target: without a temperature that is unknown
  if (h.unread.length) return roomsText(h.unread, trMark("{room} has no reading"), trMark("{n} rooms have no reading"));
  // On, but nothing drives the boiler now; off is only for off
  return h.waiting.length ? tr("Not heating") : tr("All rooms at target");
}
