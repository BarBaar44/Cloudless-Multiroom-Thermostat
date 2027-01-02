import { isBad } from "./boiler-model.js";
import { dateLocale, tr, trMark } from "./i18n.js";
import { decisionLine, isBelow, presetLine, rowRole, settlePending, sunLine, tempRange } from "./room-model.js";
import { degrees, todayBlocks } from "./schedule-model.js";
import { INTEGRATION, esc, fmt, hhmm, holdRepeat, num, presetMap, ownIds, wall } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const RowsMixin = {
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
  },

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
  },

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
    box.innerHTML = rooms.length ? "" : `<div class="empty">${esc(tr("No rooms found"))}</div>`;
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
          <div class="rcur" title="${esc(tr("Room temperature"))}"><ha-icon icon="mdi:thermometer"></ha-icon><span class="rcurv"></span></div>
          <div class="set">
            <button class="adj down" title="${esc(tr("Lower"))}"><ha-icon icon="mdi:minus"></ha-icon></button>
            <div class="rtgt"></div>
            <button class="adj up" title="${esc(tr("Raise"))}"><ha-icon icon="mdi:plus"></ha-icon></button>
          </div>
          <button class="mode"><ha-icon class="micon" icon="mdi:radiator-off"></ha-icon></button>
        </div>
        <div class="strip"></div>
        <div class="nsbox">
          <p>${esc(tr("Targets can't be changed until this room has a schedule, or you take it over yourself."))}</p>
          <div class="nsbtns"><button class="btn primary make">${esc(tr("Make schedule"))}</button><button class="btn mine">${esc(tr("Scheduling off"))}</button></div>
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
  },

  _updateRow(room, ctx) {
    const r = this._rows.get(room.entity);
    if (!r) return;
    r.room = room;
    const st = this._rowState(r, room, ctx);
    const { role, icon, along } = rowRole(st, ctx);
    // Heats along only: on, but it never starts the boiler itself
    const shown = st.follows && role === "Reached" ? trMark("Reached · heats along only") : role;
    this._rowText(r.refs, st, tr(shown), icon);
    this._rowSchedule(r.refs, st);
    this._rowButtons(r.refs, st);
    this._rowClasses(r, st, { along, waiting: role === "Waits to heat along" });
  },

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
  },

  // An off room shows where + starts: its room temperature, or with a schedule what that says.
  _rowTarget(r, a, isOff) {
    if (r.pending !== null) return r.pending;
    return isOff ? this._offTarget(r.room, a) : a.temperature;
  },

  _rowText(f, st, role, icon) {
    f.rtext.textContent = role;
    f.ricon.setAttribute("icon", icon);
    f.cur.textContent = `${fmt(st.a.current_temperature)}°`;
    f.tgt.textContent = `${fmt(st.target)}°`;
    f.micon.setAttribute("icon", st.isOff ? "mdi:radiator-off" : "mdi:radiator");
    f.mode.title = st.isOff
      ? tr("Turn heating on")
      : st.follows
        ? tr("Heats along only: never starts the boiler. Tap to turn heating off")
        : tr("Turn heating off");
  },

  _rowSchedule(f, st) {
    const a = st.a;
    const sched = decisionLine(a) || this._schedLine(a, !st.isOff, st.follows);
    f.sched.classList.toggle("show", !!sched);
    f.sched.className = `rsched${sched ? ` show ${sched.cls}` : ""}`;
    f.stext.textContent = sched ? sched.text : "";
    f.sicon.setAttribute("icon", sched ? sched.icon : "mdi:clock-outline");
    this._strip(f.strip, a);
    const noSchedule = ["none", "blocked"].includes(a.schedule_state);
    const scheduledRoom = a.schedule_state === "active" || a.schedule_state === "suspended";
    f.tgt.classList.toggle("tap", !noSchedule && !st.unavailable);
    f.tgt.title = noSchedule ? "" : scheduledRoom ? tr("Keep this until…") : tr("Set the temperature and for how long");
  },

  // An off room can always be raised: above the room temperature turns it on
  _rowButtons(f, st) {
    const locked = st.unavailable || ["none", "blocked"].includes(st.a.schedule_state);
    const target = num(st.target);
    f.down.disabled = locked || st.isOff || target === null || target <= st.min;
    f.up.disabled = locked || target === null || target >= st.max;
    f.mode.disabled = st.unavailable;
  },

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
  },

  // The schedule line under a room's role: { text, icon, cls } or null (a room without schedules).
  _schedLine(a, on = true, follows = false) {
    const st = a.schedule_state;
    if (st === undefined) return null;
    const P = presetMap(a);
    const name = (id) => (P[id] ? P[id].name : id);
    if (st === "none")
      return {
        text: tr("No schedule · holds {temp}", { temp: degrees(a.temperature) }),
        icon: "mdi:alert",
        cls: "none",
      };
    if (st === "blocked")
      return {
        text: tr("Schedules can't be read · holds {temp}", { temp: degrees(a.temperature) }),
        icon: "mdi:alert",
        cls: "none",
      };
    if (st === "off") return this._manualLine(a.manual, on, name, follows);
    if (st === "suspended")
      return { text: tr("Suspended · holds {temp}", { temp: degrees(a.temperature) }), icon: "mdi:pause", cls: "susp" };
    if (a.override) return this._overrideLine(a.override, name);
    if (a.sun_assist) return sunLine(a, name);
    return presetLine(a, P, name);
  },

  // Scheduling off: the room is the user's, maybe with a change by hand that ends. A room that only heats
  // along can't be warmed by hand alone, so it says what it waits for.
  _manualLine(m, on, name, follows) {
    if (!m) {
      const text = follows ? tr("Warms up when another room heats the boiler") : tr("Scheduling off · you control it");
      return { text, icon: "mdi:account-cog-outline", cls: "mine" };
    }
    // A change by hand ends and the room goes back to how it was
    // Short enough for a phone row: the hand icon says by hand, the target shows the value
    const back = m.restore.on ? (m.restore.preset ? name(m.restore.preset) : degrees(m.restore.target)) : tr("Off");
    const text = m.until
      ? on
        ? tr("Until {time}, then {back}", { time: this._when(m.until), back })
        : tr("Off until {time}, then {back}", { time: this._when(m.until), back })
      : on
        ? tr("By hand until you change it")
        : tr("Off until you change it");
    return { text, icon: "mdi:hand-back-right-outline", cls: "manual" };
  },

  _overrideLine(o, name) {
    const what = o.preset ? name(o.preset) : tr("Manual {temp}", { temp: degrees(o.target) });
    const until = o.until ? tr("until {time}", { time: this._when(o.until) }) : tr("until you change it");
    return {
      text: `${what} ${until}${o.keep_when_away ? ` · ${tr("stays when away")}` : ""}`,
      icon: "mdi:hand-back-right-outline",
      cls: "manual",
    };
  },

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
    const now = wall();
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const pct = (m) => `${(Math.max(0, Math.min(1440, m)) / 1440) * 100}%`;
    const box = (from, to, cls, bg = "") =>
      `<i class="${esc(cls)}" style="left:${pct(from)};width:${pct(to - from)}${bg ? `;background:${esc(bg)}` : ""}"></i>`;
    let html = blocks
      .map(([from, to, p]) => {
        // A preset the room doesn't use means Off there
        const notUsed = p !== "off" && P[p] && P[p].temperature === null;
        return box(from, to, "blk", esc(notUsed ? P.off.color : (P[p] || P.off).color));
      })
      .join("");
    const untilMin = (iso) => {
      if (!iso) return 1440;
      const d = wall(iso);
      return d.toDateString() === now.toDateString() ? d.getHours() * 60 + d.getMinutes() : 1440;
    };
    if (a.override) html += box(nowMin, untilMin(a.override.until), "over");
    else if (a.sun_assist) html += box(nowMin, untilMin(a.sun_assist.check_at), "sunwait");
    html += `<i class="now" style="left:${pct(nowMin)}"></i>`;
    el.innerHTML = html;
  },

  _when(iso) {
    const d = wall(iso);
    if (isNaN(d.getTime())) return "";
    const today = wall();
    if (d.toDateString() === today.toDateString()) return hhmm(iso);
    return `${d.toLocaleDateString(dateLocale(), { weekday: "short" })} ${hhmm(iso)}`;
  },

  // The integration's guest mode switch (only there with the Guest mode feature on).
  _guestEntity() {
    const ents = this._hass.entities || {};
    const id = ownIds(ents).find((k) => k.startsWith("switch.") && ents[k].translation_key === "guest_mode");
    return id || null;
  },

  // A service call whose refusal (a room without a schedule, say) is shown.
  // True when it went through.
  async _call(domain, service, data) {
    try {
      await this._hass.callService(domain, service, data);
      return true;
    } catch (err) {
      this._notify((err && err.message) || String(err));
      return false;
    }
  },

  // Home Assistant's message bar.
  _notify(message) {
    const ev = new Event("hass-notification", { bubbles: true, composed: true });
    ev.detail = { message };
    this.dispatchEvent(ev);
  },

  _suspendTap() {
    const anyRoom = this._houseRooms(this._rooms()).find((r) => {
      const s = this._state(r.entity);
      return s && s.attributes.schedule_state !== undefined;
    });
    const susp = !!anyRoom && this._state(anyRoom.entity).attributes.schedules_suspended === true;
    this._call(INTEGRATION, susp ? "resume_schedules" : "suspend_schedules", {});
  },
};
