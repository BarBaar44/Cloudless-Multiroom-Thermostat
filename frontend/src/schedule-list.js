import { listPointsHtml, setBy } from "./room-model.js";
import { SNAP, dayNames, daysFull, merge, paint, snap, toWeek, weekBlocks } from "./schedule-model.js";
import { tr } from "./i18n.js";
import { INTEGRATION, esc, minutes, presetMap } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const ScheduleListMixin = {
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
    const html = `${this._head(ed.label, daysFull()[day])}
      <div style="display:flex;gap:8px;align-items:flex-start;flex-wrap:wrap"><div style="flex:1">${this._roomChipsHtml()}</div>${this._undoHtml()}</div>
      <div class="chips">${dayNames()
        .map((n, d) => `<button class="chip${d === day ? " on" : ""}" data-day="${esc(d)}">${esc(n)}</button>`)
        .join("")}</div>
      <div><div class="bar" style="height:22px;cursor:default">${this._bars(blocks, P, false)}</div>
        <div class="ticks" style="margin-left:0"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div></div>
      <fieldset><legend>${esc(tr("Switch points"))}</legend><div class="pts">
        ${listPointsHtml(blocks, options, P)}
      </div><button class="btn addpt" style="margin-top:6px">${esc(tr("+ Add switch point"))}</button></fieldset>
      <fieldset><legend>${esc(tr("Also use for"))}</legend><div class="chips">${dayNames()
        .map((n, d) =>
          d === day
            ? ""
            : `<button class="chip${ed.also.has(d) ? " pick" : ""}" data-also="${esc(d)}">${esc(n)}</button>`,
        )
        .join("")}</div></fieldset>
      ${tooMany ? `<div class="warnline">${esc(tooMany)}</div>` : ""}
      <div class="dbtns"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary save"${tooMany ? " disabled" : ""}>${esc(tr("Save"))}${
        ed.also.size
          ? ` ${[day, ...ed.also]
              .sort()
              .map((d) => dayNames()[d])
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
  },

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
  },

  // "Also use for": the other days get a copy of this one.
  _copyAlso(day) {
    const ed = this._ed;
    ed.also.forEach((o) => {
      ed.days[o] = ed.days[day].map((x) => x.slice());
    });
  },

  async _saveWeek() {
    const ed = this._ed;
    if (this._tooMany()) return;
    const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: ed.entity, week: toWeek(ed.days) });
    if (ok) this._closeDialog();
  },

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
          return missing.length
            ? tr("{room} doesn't use {presets}: that becomes Off there.", { room: name, presets: missing.join(", ") })
            : null;
        })
        .filter(Boolean);
      const html = `${this._head(
        tr("Copy schedule"),
        tr("From {room} to", {
          room:
            this._houseRooms(this._rooms()).find((r) => r.entity === entityId)?.label ||
            s.attributes.friendly_name ||
            entityId,
        }),
      )}
        <div class="chips">${targets.map((r) => `<button class="chip${picked.has(r.entity) ? " pick" : ""}" data-e="${esc(r.entity)}">${esc(r.label)}</button>`).join("")}</div>
        ${warn.map((w) => `<div class="warnline">${esc(w)}</div>`).join("")}
        <div class="hint">${esc(tr("The rooms you pick get this week; their changes by hand end."))}</div>
        <div class="dbtns"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary go"${picked.size ? "" : " disabled"}>${esc(warn.length ? tr("Copy anyway") : tr("Copy"))}</button></div>`;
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
  },
};
