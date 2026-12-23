import { tr } from "./i18n.js";
import { esc } from "./util.js";

// Zoom on a chart, shared by the Boiler view (a window of time) and the Learning graphs (a range of
// outdoor °C or of warm-ups): a numeric window [a, b] inside the whole range [lo, hi], never narrower than `min`.

export const WHEEL_ZOOM = 1.25;
// A drag of at least this many pixels zooms; a shorter press is a tap.
export const TAP_PX = 8;

/** A window [a, b] inside [lo, hi], at least `min` wide (null: the whole range). */
export function clampRange(a, b, lo, hi, min) {
  const w = Math.max(b - a, min);
  if (w >= hi - lo) return null;
  const s = Math.min(Math.max(a, lo), hi - w);
  return [s, s + w];
}

/** The window after a zoom bar button: "left" and "right" pan, "out" widens, "reset" shows the whole range. */
export function zoomStep(win, [lo, hi], z) {
  const [a, b] = win || [lo, hi];
  const w = b - a;
  const moves = { left: [a - w / 2, b - w / 2], right: [a + w / 2, b + w / 2], out: [a - w / 2, b + w / 2] };
  return z === "reset" ? null : moves[z];
}

/** The zoom bar: the window as text and the buttons (data-z), `names` for the pan buttons. */
export function zoomBarHtml(text, names, whole) {
  const btn = (z, icon, label) =>
    `<button class="zb" data-z="${esc(z)}" title="${esc(label)}" aria-label="${esc(label)}"><ha-icon icon="${esc(icon)}"></ha-icon></button>`;
  return `<div class="bzoom"><span>${esc(text)}</span>${btn("left", "mdi:chevron-left", names[0])}${btn("right", "mdi:chevron-right", names[1])}${btn("out", "mdi:magnify-minus-outline", tr("Zoom out"))}${btn("reset", "mdi:arrow-expand-horizontal", whole)}</div>`;
}

/**
 * Drag across `el` to zoom to that stretch, ctrl + scroll to zoom around the pointer.
 * `span()` is the window shown now; `onZoom([a, b])` gets the new window; `onTap()` a press shorter than
 * TAP_PX (the chart's own tap).
 * @param {HTMLElement} el
 * @param {{ span: () => number[], onZoom: (win: number[]) => void, onTap?: () => void }} o The pointer is captured only once a drag starts, so a short press still
 * reaches a button inside the chart, and the click that ends a drag is swallowed.
 */
export function bindDragZoom(el, { span, onZoom, onTap }) {
  const valueAt = (x) => {
    const [a, b] = span();
    const r = el.getBoundingClientRect();
    return a + (r.width ? Math.min(1, Math.max(0, (x - r.left) / r.width)) : 0) * (b - a);
  };
  let start = null;
  let dragged = false;
  const sel = document.createElement("div");
  sel.className = "bsel";
  el.addEventListener("pointerdown", (ev) => {
    start = ev.clientX;
    dragged = false;
  });
  el.addEventListener("pointermove", (ev) => {
    if (start === null) return;
    if (!dragged && Math.abs(ev.clientX - start) >= TAP_PX) {
      dragged = true;
      if (el.setPointerCapture && ev.pointerId !== undefined) el.setPointerCapture(ev.pointerId);
    }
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
    if (Math.abs(ev.clientX - x0) < TAP_PX) {
      if (onTap) onTap();
    } else onZoom([valueAt(Math.min(x0, ev.clientX)), valueAt(Math.max(x0, ev.clientX))]);
  });
  el.addEventListener("pointercancel", () => {
    start = null;
    dragged = false;
    sel.remove();
  });
  // After a drag the browser may still click what is under the pointer: not a tap
  el.addEventListener(
    "click",
    (ev) => {
      if (!dragged) return;
      dragged = false;
      ev.stopPropagation();
      ev.preventDefault();
    },
    true,
  );
  el.addEventListener("wheel", (ev) => {
    if (!ev.ctrlKey && !ev.metaKey) return;
    ev.preventDefault();
    const [a, b] = span();
    const at = valueAt(ev.clientX);
    const f = ev.deltaY > 0 ? WHEEL_ZOOM : 1 / WHEEL_ZOOM;
    onZoom([at - (at - a) * f, at + (b - at) * f]);
  });
}
