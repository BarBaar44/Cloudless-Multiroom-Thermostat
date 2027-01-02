import { tr } from "./i18n.js";
import { hoursText, laterTime, manualBack, tempRange } from "./room-model.js";
import { defaultWeek, weekBlocks } from "./schedule-model.js";
import {
  BAD,
  INTEGRATION,
  esc,
  fmt,
  hhmm,
  holdRepeat,
  num,
  pad,
  presetMap,
  typedTemp,
  fromWall,
  wall,
} from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const DialogsMixin = {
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
  },

  _closeDialog() {
    if (this._dlg) this._dlg.remove();
    this._dlg = null;
  },

  _head(title, sub) {
    return `<div class="dhead"><div><div class="dtitle">${esc(title)}</div><div class="dsub">${esc(sub || "")}</div></div>
      <button class="dclose" aria-label="${esc(tr("Close"))}"><ha-icon icon="mdi:close"></ha-icon></button></div>`;
  },

  _opt(name, value, title, small, checked) {
    return `<label class="opt"><input type="radio" name="${esc(name)}" value="${esc(value)}"${checked ? " checked" : ""}><span><b>${esc(title)}</b>${small ? `<small>${esc(small)}</small>` : ""}</span></label>`;
  },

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
  },

  // A scheduled room: keep the value until the next change, for hours, or until changed.
  _keepUntilHtml(r, a) {
    const P = presetMap(a);
    const nc = a.next_change;
    const past = (h) =>
      nc && new Date(nc.at) < new Date(Date.now() + h * 3600e3)
        ? `, ${tr("past the {time} change", { time: hhmm(nc.at) })}`
        : "";
    const o = a.override;
    const says = nc
      ? tr("Schedule says {preset} until {time}", {
          preset: P[a.preset_mode] ? P[a.preset_mode].name : "",
          time: hhmm(nc.at),
        })
      : tr("Follows its schedule");
    const next = nc
      ? tr("{preset} at {time}", { preset: P[nc.preset] ? P[nc.preset].name : nc.preset, time: hhmm(nc.at) })
      : "";
    const until = (h) => tr("until {time}", { time: laterTime(h) }) + past(h);
    return `${this._head(r.room.label, says)}${this._dset(a)}
        <fieldset><legend>${esc(tr("Keep this until"))}</legend>
          ${this._opt("until", "next_change", tr("Next schedule change"), next, !o || !!o.until)}
          ${this._opt("until", "1", tr("{n} hour", { n: 1 }), until(1), false)}
          ${this._opt("until", "3", tr("{n} hours", { n: 3 }), until(3), false)}
          ${this._opt("until", "permanent", tr("Until I change it"), tr("schedule off for this room until Back to schedule"), !!o && !o.until)}
        </fieldset>
        <label class="opt"><input type="checkbox" class="keep"${o && o.keep_when_away ? " checked" : ""}><span><b>${esc(tr("Keep when everyone is away"))}</b>
          <small>${esc(tr("Off: this change ends when the house goes away. On: for a visitor Home Assistant doesn't track."))}</small></span></label>
        <div class="dbtns"><button class="btn back">${esc(tr("Back to schedule"))}</button><button class="btn primary set"></button></div>`;
  },

  // Scheduling off: the change ends after the room's own time, then the room goes back
  _keepForHtml(r, a, isOff) {
    const m = a.manual;
    const own = num(a.manual_change_hours) ?? 3;
    const back = manualBack(m, presetMap(a), isOff, a);
    const sub =
      m && m.until
        ? tr("Changed by hand until {time}, then {back}", { time: this._when(m.until), back })
        : !isOff && a.drives_heat_source === false
          ? tr("Warms up when another room heats the boiler")
          : tr("Scheduling off · you control it");
    const until = (h) => tr("until {time}", { time: laterTime(h) });
    const choices = own > 0 ? [["next_change", hoursText(own), `${tr("the room setting")} · ${until(own)}`]] : [];
    [1, 3].filter((h) => h !== own).forEach((h) => choices.push([String(h), hoursText(h), until(h)]));
    const untilChanged = !!m && !m.until;
    return `${this._head(r.room.label, sub)}${this._dset(a)}
        <fieldset><legend>${esc(tr("Keep this for"))}</legend>
          ${choices.map(([v, t, small], i) => this._opt("until", v, t, small, i === 0 && !untilChanged)).join("")}
          ${this._opt("until", "permanent", tr("Until I change it"), tr("no end: the room keeps this"), own <= 0 || untilChanged)}
        </fieldset>
        <div class="hint">${esc(tr("Then the room goes back to {back}. Above the room temperature turns the room on.", { back }))}</div>
        <div class="dbtns">${m ? `<button class="btn back">${esc(tr("Back now"))}</button>` : ""}<button class="btn primary set"></button></div>`;
  },

  _wireTarget(d, t) {
    const input = d.querySelector(".dv input");
    const clamp = (v) => Math.round(Math.min(t.max, Math.max(t.min, Math.round(v / t.step) * t.step)) * 100) / 100;
    const show = () => {
      if (document.activeElement !== input) input.value = fmt(t.value);
      d.querySelector(".set").textContent =
        t.isOff && t.value > num(t.a.current_temperature)
          ? tr("Heat to {temp}°", { temp: fmt(t.value) })
          : tr("Set {temp}°", { temp: fmt(t.value) });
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
  },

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
  },

  // The value of the target dialog: − or + (hold repeats) around a value you can type
  _dset(a) {
    return `<div class="dset"><button class="adj ddown" aria-label="${esc(tr("Lower target"))}"><ha-icon icon="mdi:minus"></ha-icon></button>
      <div class="dval"><label class="dv"><input type="text" inputmode="decimal" enterkeyhint="done" aria-label="${esc(tr("Target temperature"))}"><span>°</span></label><small>${esc(tr("now {temp}°", { temp: fmt(a.current_temperature) }))}</small></div>
      <button class="adj dup" aria-label="${esc(tr("Raise target"))}"><ha-icon icon="mdi:plus"></ha-icon></button></div>`;
  },

  // Every room without a schedule, also the ones this card doesn't list
  // (a card with `thermostats`), each with Make schedule and Scheduling off.
  _noSchedDialog() {
    const rooms = this._houseRooms(this._rooms()).filter((r) => {
      const t = this._state(r.entity);
      return t && t.attributes.schedule_state === "none";
    });
    if (!rooms.length) return this._closeDialog();
    const html = `${this._head(tr("Rooms without a schedule"), tr("Each holds the Temperature without schedule until you choose"))}
      <div class="lanes">${rooms
        .map(
          (
            r,
          ) => `<div class="dbtns" style="align-items:center"><span style="flex:1;font-weight:500">${esc(r.label)}</span>
        <button class="btn primary make" data-e="${esc(r.entity)}" style="flex:none">${esc(tr("Make schedule"))}</button><button class="btn mine" data-e="${esc(r.entity)}" style="flex:none">${esc(tr("Scheduling off"))}</button></div>`,
        )
        .join("")}</div>
      <div class="hint">${esc(tr("Make schedule starts with Eco, Warm 07:00 to 22:00, Eco, every day. Scheduling off: the room is yours, with presets and targets set by hand."))}</div>`;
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
  },

  _roomLabel(entityId) {
    const r = this._houseRooms(this._rooms()).find((x) => x.entity === entityId);
    const s = this._state(entityId);
    return r ? r.label : (s && s.attributes.friendly_name) || entityId;
  },

  // Make schedule: the default week, every day; save is enough.
  _makeDialog(entityId, after = null) {
    const s = this._state(entityId);
    if (!s) return;
    const r = { room: { label: this._roomLabel(entityId) } };
    const P = presetMap(s.attributes);
    const blocks = weekBlocks(defaultWeek())[0];
    const t = (p) => (P[p] && P[p].temperature !== null ? ` ${fmt(P[p].temperature)}°` : "");
    const html = `${this._head(r.room.label, tr("Start with this day, every day; change it in the Week view later."))}
      <div><div class="bar" style="height:22px;cursor:default">${this._bars(blocks, P)}</div>
        <div class="ticks" style="margin-left:0"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div></div>
      <div class="hint">${esc(
        tr("{eco} until 07:00, {warm} until 22:00, then {eco2} again.", {
          eco: `${P.eco ? P.eco.name : "Eco"}${t("eco")}`,
          warm: `${P.warm ? P.warm.name : "Warm"}${t("warm")}`,
          eco2: P.eco ? P.eco.name : "Eco",
        }),
      )}</div>
      <div class="dbtns"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary save">${esc(tr("Save schedule"))}</button></div>`;
    this._openDialog(html, (d) => {
      d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
      d.querySelector(".save").addEventListener("click", async () => {
        const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: entityId, week: defaultWeek() });
        if (after && ok) setTimeout(after, 300);
        else this._closeDialog();
      });
    });
  },

  // Guest mode: someone is home, until switched off or a set time.
  _guestDialog() {
    const id = this._guest;
    const gs = this._state(id);
    if (!gs) return;
    const on = gs.state === "on";
    const end = wall(Date.now() + 24 * 3600e3);
    const local = `${end.getFullYear()}-${pad(end.getMonth() + 1)}-${pad(end.getDate())}T${pad(end.getHours())}:00`;
    const html = `${this._head(tr("Someone is home"), tr("For visitors Home Assistant doesn't track. Presence is ignored and every room follows its schedule, as if you were home."))}
      <fieldset><legend>${esc(tr("Ends"))}</legend>
        ${this._opt("ends", "off", tr("Until I turn it off"), tr("stays on when you come home and leave again"), true)}
        <label class="opt"><input type="radio" name="ends" value="at"><span><b>${esc(tr("At a set time"))}</b><input type="datetime-local" class="at" value="${esc(local)}"></span></label>
      </fieldset>
      <div class="dbtns">${on ? `<button class="btn stop">${esc(tr("Turn off"))}</button>` : ""}<button class="btn primary start">${esc(on ? tr("Save") : tr("Start guest mode"))}</button></div>`;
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
        if (d.querySelector('input[name="ends"]:checked').value === "at") {
          const at = d.querySelector(".at").value;
          if (!at) return this._notify(tr("Pick the date and time it ends first."));
          data.until = fromWall(at).toISOString();
        }
        this._call(INTEGRATION, "set_guest_mode", data);
        this._closeDialog();
      });
    });
  },

  _step(room, a) {
    return Number(room.step || this._config.step || a.target_temp_step || 0.5);
  },

  // Where an off room starts: with scheduling off its room temperature
  // on the step (the integration turns a room on there), with a schedule what
  // the schedule says.
  _offTarget(room, a) {
    const cur = num(a.current_temperature);
    if (!["off", undefined].includes(a.schedule_state) || cur === null) return a.temperature;
    const step = this._step(room, a);
    const v = Math.round(cur / step) * step;
    return Math.round(Math.min(a.max_temp ?? 30, Math.max(a.min_temp ?? 5, v)) * 100) / 100;
  },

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
      this._sendTarget(r, entityId, v);
      this._update();
    }, 800);
    this._update();
  },

  async _sendTarget(r, entityId, temperature) {
    // Fallback if HA never confirms (rounding)
    const clear = setTimeout(() => {
      r.pending = null;
      this._update();
    }, 5000);
    r.clear = clear;
    const ok = await this._call("climate", "set_temperature", { entity_id: entityId, temperature });
    // Refused: back to the real target at once, unless a newer tap took over
    if (!ok && r.clear === clear && r.timer === null) {
      clearTimeout(clear);
      r.pending = null;
      this._update();
    }
  },

  _modeTap(entityId) {
    const r = this._rows.get(entityId);
    const s = this._state(entityId);
    if (!s) return;
    const modes = s.attributes.hvac_modes || [];
    const onMode =
      (r && r.room.on_mode) ||
      this._config.on_mode ||
      (modes.includes("heat") ? "heat" : modes.find((m) => m !== "off"));
    this._call("climate", "set_hvac_mode", {
      entity_id: entityId,
      hvac_mode: s.state === "off" ? onMode : "off",
    });
  },

  _moreInfo(entityId) {
    if (!entityId) return;
    const ev = new Event("hass-more-info", { bubbles: true, composed: true });
    ev.detail = { entityId };
    this.dispatchEvent(ev);
  },
};
