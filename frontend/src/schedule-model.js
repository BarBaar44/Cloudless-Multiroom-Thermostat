import { tr, trMark } from "./i18n.js";
import { fmt, minutes, pad } from "./util.js";

// A room with Drives the heat source off: its schedule only sets what it heats along to
export const ALONG_TEXT = trMark(
  "Heats along only: never starts the boiler. The schedule sets what it heats to while another room heats.",
);

const DAY_NAMES = [
  trMark("Mon"),
  trMark("Tue"),
  trMark("Wed"),
  trMark("Thu"),
  trMark("Fri"),
  trMark("Sat"),
  trMark("Sun"),
];
const DAYS_FULL = [
  trMark("Monday"),
  trMark("Tuesday"),
  trMark("Wednesday"),
  trMark("Thursday"),
  trMark("Friday"),
  trMark("Saturday"),
  trMark("Sunday"),
];
// Monday first, in the card's language.
export const dayNames = () => DAY_NAMES.map((n) => tr(n));
export const daysFull = () => DAYS_FULL.map((n) => tr(n));
export const MAX_POINTS = 12; // switch points per day, as the integration allows
export const SNAP = 15;
export const hm = (m) => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;
export const snap = (m) => Math.round(m / SNAP) * SNAP;

// The preset in force at the start of `day`: the last point of an earlier day.
export function carriedPreset(week, day) {
  for (let back = 1; back <= 7; back++) {
    const pts = (week && week[(day - back + 7) % 7]) || [];
    if (pts.length && pts[pts.length - 1].preset) return pts[pts.length - 1].preset;
  }
  return null;
}

// One day's switch points -> blocks [start, end, preset, by] in minutes, the
// point in force at midnight carried over from earlier days. `by` is set
// for a "warm by" switch point (a comfort time): the room is warm by then.
export function dayBlocks(week, day, fallback) {
  const pts = ((week && week[day]) || []).map((p) => [minutes(p.time), p.preset, p.mode === "by"]);
  if (!pts.length || pts[0][0] > 0) pts.unshift([0, carriedPreset(week, day) || (pts[0] ? pts[0][1] : fallback)]);
  return pts.map(([start, preset, by], i) => {
    const b = [start, i + 1 < pts.length ? pts[i + 1][0] : 1440, preset];
    if (by) b.push(true);
    return b;
  });
}

// A week of switch points -> per day blocks, Eco where nothing is known.
export const weekBlocks = (week) => Array.from({ length: 7 }, (_, day) => merge(dayBlocks(week, day, "eco")));

// Neighbouring blocks with the same preset become one.
export function merge(blocks) {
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

// Paint [from, to) with a preset over a day's blocks; `by` gives it a warm by.
export function paint(blocks, from, to, preset, by = false) {
  const out = [];
  blocks.forEach((b) => {
    const [a, e, p] = b;
    if (e <= from || a >= to) out.push(b.slice());
    else {
      if (a < from) out.push([a, from, ...b.slice(2)]); // keeps its start, so its warm by too
      if (e > to) out.push([to, e, p]);
    }
  });
  out.push(by ? [from, to, preset, true] : [from, to, preset]);
  out.sort((x, y) => x[0] - y[0]);
  return merge(out);
}

// Move switch point k (the start of block k) to minute `to`. It can go as far
// as the far edge of either neighbour; a block that shrinks to nothing goes.
export function moveBoundary(blocks, k, to) {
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
export function moveBlock(blocks, i, start) {
  const [a, e, p, by] = blocks[i];
  const len = e - a;
  const from = Math.min(Math.max(start, 0), 1440 - len);
  const base = blocks.map((b) => b.slice());
  if (base.length > 1) {
    base[i][2] = i > 0 ? base[i - 1][2] : base[i + 1][2];
    base[i].length = 3; // its warm by moves with it
  }
  return paint(merge(base), from, from + len, p, by);
}

// Split block i at minute m: from m on it gets `other`. Both parts keep at least 15 minutes.
export function splitAt(blocks, i, m, other) {
  const [a, e] = blocks[i];
  if (e - a < 2 * SNAP) return blocks.map((b) => b.slice());
  const at = Math.min(e - SNAP, Math.max(a + SNAP, snap(m)));
  return paint(blocks, at, e, other);
}

// The easy start: Eco, Warm 07:00 to 22:00, Eco, every day. Two
// switch points, so the editor has handles to drag right away.
export const DEFAULT_DAY = [
  { time: "00:00", preset: "eco" },
  { time: "07:00", preset: "warm" },
  { time: "22:00", preset: "eco" },
];
export const defaultWeek = () => Array.from({ length: 7 }, () => DEFAULT_DAY.map((p) => ({ ...p })));

// Blocks -> the integration's week: every day starts with an explicit
// 00:00 point, so a day never depends on the one before it.
export const toWeek = (days) =>
  days.map((blocks) =>
    merge(blocks).map(([a, , p, by]) => ({ time: hm(a), preset: p, ...(by ? { mode: "by" } : {}) })),
  );

// Today's blocks [start, end, preset] in minutes from a week (Monday first),
// with the point in force at midnight carried over from earlier days.
export function todayBlocks(week, now = new Date()) {
  if (!Array.isArray(week) || week.length !== 7) return [];
  return dayBlocks(week, (now.getDay() + 6) % 7, undefined);
}

export const degrees = (v) => `${fmt(v, 1).replace(/\.0$/, "")}°`;

export const pick = (choices, fallback) => choices.find((c) => c.when) || fallback;
