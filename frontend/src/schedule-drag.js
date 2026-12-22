import { capturePointer, laneIndexAt, nearestPoint, wireBy } from "./room-model.js";
import { SNAP, hm, merge, moveBlock, moveBoundary, paint, snap, splitAt } from "./schedule-model.js";
import { tr } from "./i18n.js";
import { esc } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const ScheduleDragMixin = {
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
  },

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
  },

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
  },

  _minuteAt(bar, x) {
    const rect = bar.getBoundingClientRect();
    const w = rect.width || 1;
    return Math.max(0, Math.min(1439, ((x - rect.left) / w) * 1440));
  },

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
  },

  // A day's blocks with a white grip on every switch point; the selected
  // block outlined.
  _edBar(blocks, day) {
    const ed = this._ed;
    const sel = ed.sel[0] === day ? ed.sel[1] : -1;
    const bars = this._bars(blocks, ed.P).replace(/<b data-i="(\d+)"/g, (all, i) =>
      Number(i) === sel ? `<b class="sel" data-i="${esc(i)}"` : all,
    );
    const grips = blocks
      .slice(1)
      .map(([a], k) => `<i class="g" data-k="${esc(k + 1)}" style="left:${(a / 1440) * 100}%"></i>`)
      .join("");
    return bars + grips;
  },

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
  },

  _barMove(g, e) {
    if (!g.moved && Math.abs(e.clientX - g.x0) < 6 && Math.abs((e.clientY || 0) - g.y0) < 6) return;
    g.moved = true;
    g.bar.classList.add("dragging");
    const m = this._minuteAt(g.bar, e.clientX);
    if (g.mode === "tool") this._dragPaint(g, m, e.clientY || 0);
    else if (g.mode === "point") this._dragPoint(g, m);
    else this._dragBlock(g, m);
  },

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
  },

  _dragPoint(g, m) {
    const v = snap(m);
    this._ed.days[g.day] = moveBoundary(g.start, g.k, v);
    this._dragShow(g, Math.min(Math.max(v, g.start[g.k - 1][0]), g.start[g.k][1]));
  },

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
  },

  // Redraw the dragged day with a bubble that shows the time.
  _dragShow(g, at) {
    g.bar.innerHTML = this._edBar(this._ed.days[g.day], g.day);
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.style.left = `${(at / 1440) * 100}%`;
    bubble.textContent = hm(at);
    g.bar.appendChild(bubble);
  },

  // A click that ends a preset drag is not a tap.
  _dragged() {
    return Date.now() - (this._dragEnd || 0) < 400;
  },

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
        bubble.textContent = tr("{from} to {to}", { from: hm(from), to: hm(from + 60) });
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
  },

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
  },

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
  },
};
