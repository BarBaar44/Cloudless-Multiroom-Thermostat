import { isTopUp } from "./boiler-model.js";
import { trMark } from "./i18n.js";
import { num } from "./util.js";

// The numbers behind the Learning view's graphs (#331): plain functions on the records of
// get_learning_history, no HTML.

// Outdoor bands of the integration (tuner_core.BAND_NAMES): key, lower edge (included), upper edge.
/** @type {[string, number, number][]} */
export const OUTDOOR_BANDS = [
  ["below_0", -Infinity, 0],
  ["0_8", 0, 8],
  ["8_15", 8, 15],
  ["above_15", 15, Infinity],
];
export const BAND_LABELS = {
  below_0: trMark("below 0°"),
  "0_8": trMark("0–8°"),
  "8_15": trMark("8–15°"),
  above_15: trMark("above 15°"),
};
// Overshoot counts as steady within this many degrees (PID_STEADY_OVERSHOOT)
export const STEADY_BAND = 0.1;
// The night model's target: the average error stays within this (NIGHT_MEAN_ERROR)
export const NIGHT_TARGET = 0.3;
export const NIGHTS_PROVEN = 30;
// Zoom: the narrowest window, in outdoor °C (warm-ups, heating curve) and in warm-ups or nights (the bar graphs)
export const OUTDOOR_MIN_ZOOM = 2;
export const INDEX_MIN_ZOOM = 5;
// Days asked for the models behind the graphs
export const MODEL_DAYS = 60;
export const NIGHT_DAYS = 120;

const median = (list) => {
  const s = [...list].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

/** The outdoor axis: at least -5 to 15, widened to whole 5s around the data. */
export function outdoorScale(values) {
  const v = values.filter((x) => x !== null);
  const lo = Math.min(-5, ...v.map((x) => Math.floor(x / 5) * 5));
  const hi = Math.max(15, ...v.map((x) => Math.ceil(x / 5) * 5));
  return [lo, hi];
}

/** A scale from the highest value up, in steps of `step` (at least `min`). */
export function niceMax(values, step, min) {
  return Math.max(min, Math.ceil(Math.max(0, ...values) / step) * step);
}

/** Warm-ups (not top-ups) with a rise time and an outdoor temperature, oldest first. */
export function warmUpPoints(records) {
  return records
    .filter((r) => !isTopUp(r) && num(r.rise_min) !== null && num(r.outdoor_avg) !== null)
    .map((r) => ({ r, x: Number(r.outdoor_avg), y: Number(r.rise_min), used: !!r.valid }));
}

/** The heat-up model per outdoor band: the median minutes it predicted. [{band, from, to, y}] */
export function modelLines(heatUp) {
  const by = {};
  heatUp.forEach((rec) => {
    const m = num(rec.prediction && rec.prediction.reach_min);
    if (m !== null && rec.band) (by[rec.band] = by[rec.band] || []).push(m);
  });
  return OUTDOOR_BANDS.filter(([k]) => by[k]).map(([k, from, to]) => ({ band: k, from, to, y: median(by[k]) }));
}

// The record schema of the integration's own PID (SCHEMA_FLOW in learning/tuner_core.py): its output is the flow itself.
const SCHEMA_FLOW = 4;

/**
 * What the PID output (0 to 1) is multiplied by to give the flow request in °C: the same rule as
 * output_scale in learning/progress.py. Flow from the integration: 1; thermostat.yaml (schema 3 on): the
 * flow limit max_ch; otherwise the 0 to 100 range.
 */
export function outputScale(r) {
  const schema = num(r.schema) ?? 1;
  const cap = num(r.max_ch);
  if (schema === SCHEMA_FLOW) return 1;
  return schema >= 3 && cap !== null && cap > 0 ? cap : 100;
}

/** A gain times the output scale: °C of flow request per °C of error. Null when the record has no such gain. */
function effectiveGain(r, key) {
  const v = num(r.params && r.params[key]);
  return v === null ? null : Math.round(v * outputScale(r) * 1e6) / 1e6;
}

/**
 * The overshoot bars: valid warm-ups (not top-ups, not shadow) with an overshoot, oldest first, and
 * the places where the PID changed from one bar to the next: [{at: index, name, from, to}] (Ki, else Kp).
 * A change is a change of effective gains, like pid_changes in the integration: rescaling Kp and Ki along
 * with the PID output (firmware to Flow from the integration) is the same controller. from and to are the
 * stored values.
 */
export function overshootBars(records) {
  const bars = records
    .filter((r) => r.valid && !isTopUp(r) && !r.shadow && num(r.overshoot) !== null)
    .sort((a, b) => String(a.start).localeCompare(String(b.start)));
  const changes = [];
  bars.forEach((r, i) => {
    const p = bars[i - 1];
    if (!p) return;
    for (const [key, name] of [
      ["ki", "Ki"],
      ["kp", "Kp"],
    ]) {
      const a = effectiveGain(p, key);
      const b = effectiveGain(r, key);
      if (a !== null && b !== null && a !== b) {
        changes.push({ at: i, name, from: num(p.params[key]), to: num(r.params[key]) });
        return;
      }
    }
  });
  return { bars, changes };
}

/** Bars from the last PID change on, with their average overshoot and the average before it. */
export function sinceChange(bars, changes) {
  if (!changes.length) return null;
  const at = changes[changes.length - 1].at;
  const avg = (list) => (list.length ? list.reduce((s, r) => s + Number(r.overshoot), 0) / list.length : null);
  const after = bars.slice(at);
  const before = bars.slice(0, at);
  return { n: after.length, avg: avg(after), before: avg(before) };
}

/** The night model's errors: valid nights with a prediction, oldest first, the last NIGHTS_PROVEN. */
export function nightErrors(nights) {
  return nights
    .filter((n) => n.valid && num(n.prediction_error) !== null)
    .sort((a, b) => String(a.start).localeCompare(String(b.start)))
    .slice(-NIGHTS_PROVEN);
}

/** Average and worst absolute error of the nights, or null without nights. */
export function nightStats(nights) {
  if (!nights.length) return null;
  const abs = nights.map((n) => Math.abs(Number(n.prediction_error)));
  return { avg: abs.reduce((s, v) => s + v, 0) / abs.length, worst: Math.max(...abs) };
}

/**
 * The heating curve: measured flow °C (hold_flow) against the outdoor °C of that stretch, which the
 * warm-up records of the same start know. A least-squares line through them (null under 3 points).
 */
export function curvePoints(curve, warmUps) {
  const outdoor = {};
  warmUps.forEach((r) => {
    if (num(r.outdoor_avg) !== null) outdoor[r.start] = Number(r.outdoor_avg);
  });
  const pts = curve
    .filter((r) => num(r.hold_flow) !== null && outdoor[r.start] !== undefined)
    .map((r) => ({ r, x: outdoor[r.start], y: Number(r.hold_flow) }));
  return { pts, line: fitLine(pts) };
}

export function fitLine(pts) {
  const n = pts.length;
  if (n < 3) return null;
  const mx = pts.reduce((s, p) => s + p.x, 0) / n;
  const my = pts.reduce((s, p) => s + p.y, 0) / n;
  const sxx = pts.reduce((s, p) => s + (p.x - mx) ** 2, 0);
  if (sxx < 1) return null;
  const slope = pts.reduce((s, p) => s + (p.x - mx) * (p.y - my), 0) / sxx;
  return { slope, at: (x) => my + slope * (x - mx) };
}

/** "113/365" style progress out of the text of a progress feature; null when the text has no numbers. */
export function progressOf(text, pattern) {
  const m = String(text || "").match(pattern);
  return m ? [Number(m[1]), Number(m[2])] : null;
}
/** A progress bar: how full (0 to 100), the count, and whether it is full without being proven. */
export function barState(f, pattern) {
  const n = progressOf(f.text, pattern);
  const done = n ? Math.min(100, n[1] ? (n[0] / n[1]) * 100 : 0) : f.proven ? 100 : 0;
  return { n, done, stalled: !f.proven && !!n && n[1] > 0 && n[0] >= n[1] };
}
export const PROGRESS_PATTERNS = {
  gas: /(\d+) of (\d+) days/,
  night: /(\d+) of (\d+) predicted nights/,
  pid: /(\d+) of (\d+) outdoor bands/,
};

/** The hold profile's coast per room as table rows: [{room, topUps, rows: [{block, coast, n, within}]}]. */
export function holdTable(rooms, blocks) {
  return (Array.isArray(rooms) ? rooms : [])
    .map((r) => ({
      room: String(r.room || ""),
      topUps: num(r.top_ups) ?? 0,
      rows: blocks
        .filter(([k]) => r.blocks && r.blocks[k])
        .map(([k, label]) => {
          const b = r.blocks[k];
          const errs = (b.errors || []).map((e) => Math.abs(Number(e))).filter((e) => !isNaN(e));
          return {
            label,
            coast: num(b.median),
            n: num(b.coasts) ?? 0,
            within: errs.length ? errs.reduce((s, e) => s + e, 0) / errs.length : null,
          };
        }),
    }))
    .filter((r) => r.rows.length);
}
