import { blockTimesHtml, byHtml, editable } from "./room-model.js";
import {
  ALONG_TEXT,
  dayNames,
  MAX_POINTS,
  SNAP,
  defaultWeek,
  hm,
  merge,
  toWeek,
  weekBlocks,
} from "./schedule-model.js";
import { tr } from "./i18n.js";
import { INTEGRATION, esc, fmt, presetMap } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const ScheduleEditorMixin = {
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
      closing: false,
      fresh,
      wasOff: a.schedule_state === "off",
      empty: fresh || ["off", "none"].includes(a.schedule_state),
    };
    this._renderEd();
  },

  _renderEd() {
    if (this._ed.empty) this._renderEmpty();
    else if (this._ed.wide) this._renderWide();
    else this._renderList();
  },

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
  },

  _undo(step) {
    const ed = this._ed;
    const to = ed.hpos + step;
    if (!ed.hist || to < 0 || to >= ed.hist.length) return;
    ed.hpos = to;
    ed.days = JSON.parse(ed.hist[to]);
    ed.also = new Set();
    ed.before = {};
    this._renderEd();
  },

  _undoHtml() {
    const ed = this._ed;
    return `<button class="btn undo" style="flex:none" aria-label="${esc(tr("Undo (Ctrl+Z)"))}"${ed.hpos > 0 ? "" : " disabled"}><ha-icon icon="mdi:undo"></ha-icon> ${esc(tr("Undo"))}</button><button class="btn redo" style="flex:none" aria-label="${esc(tr("Redo (Ctrl+Y)"))}"${ed.hist && ed.hpos < ed.hist.length - 1 ? "" : " disabled"}><ha-icon icon="mdi:redo"></ha-icon> ${esc(tr("Redo"))}</button>`;
  },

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
  },

  // A room without a schedule (none yet, or scheduling off) shows none: no
  // grid until you choose to make one, so a default week is never mistaken
  // for the room's schedule.
  _renderEmpty() {
    const ed = this._ed;
    const kept = !ed.fresh;
    const html = `${this._head(tr("Edit schedule"), ed.label)}
      <div>${this._roomChipsHtml()}</div>
      <div class="panel" style="align-items:flex-start">
        <div class="dtitle" style="font-size:16px">${esc(tr("{room} has no schedule", { room: ed.label }))}</div>
        <div class="hint">${esc(kept ? tr("Scheduling is off: the room keeps the temperature you set. Its last week is kept; turn scheduling on with it, or start over from the default week.") : tr("The room keeps the temperature you set. Make a schedule to start from the default week (Warm 07:00 to 22:00, Eco the rest of the day)."))} ${esc(tr("Nothing changes until you save."))}</div>
        <div class="dbtns" style="flex-wrap:wrap">${kept ? `<button class="btn primary mklast">${esc(tr("Use its last week"))}</button><button class="btn mkdef">${esc(tr("Start from the default week"))}</button>` : `<button class="btn primary mkdef">${esc(tr("Make schedule"))}</button>`}</div>
      </div>
      <div class="dbtns"><button class="btn cancel">${esc(tr("Close"))}</button></div>`;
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
  },

  // Rooms the editor can switch to: the ones with a schedule.
  // Every room of the integration, also with scheduling off or no schedule
  // yet, and also the ones a `thermostats` list leaves out.
  _edRooms() {
    return this._houseRooms(this._rooms()).filter((r) => {
      const t = this._state(r.entity);
      return t && t.attributes.schedule_state !== undefined && t.attributes.schedule_state !== "blocked";
    });
  },

  // A room shown without a schedule has no grid, so nothing to lose
  _edDirty() {
    if (this._ed.empty) return false;
    return JSON.stringify(toWeek(this._ed.days)) !== this._ed.orig;
  },

  // Closing by a tap beside the window, ✕ or Escape: ask first with unsaved changes. Cancel doesn't.
  _askClose() {
    if (!this._edDirty()) return this._closeDialog();
    this._ed.closing = true;
    this._ed.switchTo = null;
    this._renderEd();
  },

  // Presets opens over the editor and comes back to it, unsaved changes and all
  _editorPresets() {
    const ed = this._ed;
    this._presetsDialog((saved) => {
      this._ed = ed;
      if (saved) this._usePresets(saved);
      this._renderEd();
    });
  },

  // The presets just saved, without waiting for Home Assistant to report them. A removed preset
  // can only be in unsaved blocks (the integration refuses otherwise): those become Eco.
  _usePresets({ presets, temperatures }) {
    const ed = this._ed;
    const mine = temperatures[ed.entity] || {};
    const P = presetMap({ presets: presets.map((p) => ({ ...p, temperature: mine[p.id] ?? null })) });
    if (Object.keys(ed.P).some((id) => !P[id])) {
      ed.days = ed.days.map((blocks) => merge(blocks.map((b) => (P[b[2]] ? b : [b[0], b[1], "eco"]))));
      ed.hist = null;
      ed.also = new Set();
      ed.before = {};
      if (!P[ed.tool]) ed.tool = null;
    }
    ed.P = P;
  },

  _roomChipsHtml() {
    const ed = this._ed;
    const rooms = this._edRooms();
    const why = (id) => {
      const at = this._state(id).attributes;
      const st = at.schedule_state;
      const along = at.drives_heat_source === false ? ` · ${tr("heats along only")}` : "";
      return (st === "off" ? ` · ${tr("scheduling off")}` : st === "none" ? ` · ${tr("no schedule")}` : "") + along;
    };
    const cur = this._state(ed.entity);
    const along =
      cur && cur.attributes.drives_heat_source === false
        ? `<div class="hint along" style="margin-top:6px"><ha-icon icon="mdi:radiator" style="--mdc-icon-size:14px;vertical-align:-2px"></ha-icon> ${esc(tr(ALONG_TEXT))}</div>`
        : "";
    const note =
      along +
      (ed.fresh
        ? `<div class="hint" style="margin-top:6px">${esc(tr("{room} has no schedule yet: this is the default week. Save starts it.", { room: ed.label }))}</div>`
        : ed.wasOff
          ? `<div class="hint" style="margin-top:6px">${esc(tr("Scheduling is off for {room}: Save turns it on with this week.", { room: ed.label }))}</div>`
          : "");
    const ask =
      ed.switchTo || ed.closing
        ? `<div class="warnline" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px">${esc(tr("Unsaved changes in {room}.", { room: ed.label }))}
        <button class="btn primary swsave" style="flex:none">${esc(ed.closing ? tr("Save and close") : tr("Save and switch"))}</button><button class="btn swdrop" style="flex:none">${esc(tr("Discard"))}</button><button class="btn swstay" style="flex:none">${esc(tr("Stay"))}</button></div>`
        : "";
    const pick =
      rooms.length < 2
        ? ""
        : `<select class="edroom" aria-label="${esc(tr("Room"))}">${rooms.map((r) => `<option value="${esc(r.entity)}"${r.entity === ed.entity ? " selected" : ""}>${esc(r.label)}${why(r.entity)}</option>`).join("")}</select>`;
    return `${pick}${ask}${note}`;
  },

  _wireRoomChips(d) {
    const ed = this._ed;
    // Where the question leads: the other room, or closed
    const go = () => (ed.closing ? this._closeDialog() : this._editor(ed.switchTo, ed.wide ? ed.sel[0] : ed.day));
    this._dismiss = () => this._askClose();
    const pick = d.querySelector(".edroom");
    if (pick)
      pick.addEventListener("change", () => {
        const id = pick.value;
        if (id === ed.entity) return;
        ed.switchTo = id;
        ed.closing = false;
        if (this._edDirty()) this._renderEd();
        else go();
      });
    const save = d.querySelector(".swsave");
    if (save)
      save.addEventListener("click", async () => {
        if (this._tooMany()) return;
        const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: ed.entity, week: toWeek(ed.days) });
        if (ok) go();
      });
    const drop = d.querySelector(".swdrop");
    if (drop) drop.addEventListener("click", go);
    const stay = d.querySelector(".swstay");
    if (stay)
      stay.addEventListener("click", () => {
        ed.switchTo = null;
        ed.closing = false;
        this._renderEd();
      });
  },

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
  },

  _choicesHtml(current) {
    const P = this._ed.P;
    return Object.entries(P)
      .filter(([id]) => id !== "off")
      .concat([["off", P.off]])
      .map(([id, p]) => {
        const notUsed = id !== "off" && p.temperature === null;
        const t = id === "off" ? tr("Off") : notUsed ? tr("not used · Off") : `${fmt(p.temperature)}°`;
        const bg =
          id === current
            ? `background:${esc(this._presetColor(P, id))};color:${id === "off" ? "#c8c8c8" : "#1c1c1c"}`
            : "";
        return `<button class="choice" data-p="${esc(id)}" style="${esc(bg)}">${esc(p.name)}<small>${esc(t)}</small></button>`;
      })
      .join("");
  },

  _tooMany() {
    const bad = this._ed.days.map((b, d) => (merge(b).length > MAX_POINTS ? dayNames()[d] : null)).filter(Boolean);
    return bad.length
      ? tr("At most {max} switch points per day: {days}", { max: MAX_POINTS, days: bad.join(", ") })
      : "";
  },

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
    const html = `${this._head(tr("Edit schedule"), ed.label)}
      <div style="display:flex;gap:10px;align-items:flex-start;margin-top:-6px"><div style="flex:1">${this._roomChipsHtml()}</div>${this._undoHtml()}<button class="btn openpresets" style="flex:none">${esc(tr("Presets"))}</button></div>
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
      d.querySelector(".openpresets").addEventListener("click", () => this._editorPresets());
      this._wireUndo(d);
    });
  },

  // The palette and the week's lanes.
  _wideWeekHtml(palette) {
    const ed = this._ed;
    const P = ed.P;
    const hint = ed.tool
      ? tr("Painting {preset}: drag over a day, or down over more days", { preset: P[ed.tool].name })
      : tr("Drag a preset onto a day, or tap it and drag over the days");
    return `<div>
          <div class="chips" style="margin-bottom:10px"><span class="hint" style="align-self:center">${esc(hint)}</span>
            ${palette.map((k) => `<button class="chip${ed.tool === k ? " pick" : ""}" data-tool="${esc(k)}" aria-pressed="${ed.tool === k}"><i style="display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;background:${esc(this._presetColor(P, k))}"></i>${esc(P[k].name)}</button>`).join("")}</div>
          <div class="ticks"><span>00</span><span>03</span><span>06</span><span>09</span><span>12</span><span>15</span><span>18</span><span>21</span><span>24</span></div>
          <div class="lanes">${ed.days.map((blocks, d) => `<div class="lane" data-d="${esc(d)}"><span class="dl" data-d="${esc(d)}" title="${esc(tr("Drag onto other days to copy"))}">${esc(dayNames()[d])}</span><div class="bar ed" data-d="${esc(d)}">${this._edBar(blocks, d)}</div></div>`).join("")}</div>
          <div class="hint" style="margin-top:8px">${esc(tr("Drag a white switch point to change its time, or drag a block to move it. Tap a block to select it; tap it again to split it there. Drag a day's name onto other days to copy it. Everything snaps to 15 minutes."))}</div>
        </div>`;
  },

  // The side panel of the selected block.
  _widePanelHtml(sd, si) {
    const ed = this._ed;
    const day = ed.days[sd];
    const b = day[si] || day[0];
    const tooMany = this._tooMany();
    return `<div class="panel">
          <div class="dsub">${esc(tr("Selected block"))}</div>
          <div class="dtitle" style="font-size:16px">${esc(dayNames()[sd])} · ${esc(tr("{from} to {to}", { from: hm(b[0]), to: hm(b[1]) }))}</div>
          ${blockTimesHtml(b, si === 0, si === day.length - 1, day.length === 1)}
          <div class="choices">${this._choicesHtml(b[2])}</div>
          ${byHtml(b)}
          <div class="dbtns"><button class="btn split"${b[1] - b[0] < 2 * SNAP ? " disabled" : ""}>${esc(tr("Split block"))}</button><button class="btn rmblock"${day.length < 2 ? " disabled" : ""}>${esc(tr("Remove block"))}</button></div>
          <div class="dbtns"><button class="btn copyday">${esc(tr("Copy day to…"))}</button></div>
          <div class="chips copyto" style="display:none">${dayNames()
            .map((n, d) =>
              d === sd
                ? ""
                : `<button class="chip${ed.also.has(d) ? " pick" : ""}" data-also="${esc(d)}">${esc(n)}</button>`,
            )
            .join("")}</div>
          ${tooMany ? `<div class="warnline">${esc(tooMany)}</div>` : ""}
          <div class="dbtns" style="margin-top:auto"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary save"${tooMany ? " disabled" : ""}>${esc(tr("Save"))}</button></div>
        </div>`;
  },
};
