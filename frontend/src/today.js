import { comingHtml } from "./boiler-model.js";
import { dayPct } from "./room-model.js";
import { ALONG_TEXT, dayNames, daysFull, todayBlocks, weekBlocks } from "./schedule-model.js";
import { tr } from "./i18n.js";
import { INTEGRATION, esc, fmt, presetMap, wall } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const TodayMixin = {
  // ------------------------------------------------------------ week view
  _presetColor(P, p) {
    const notUsed = p !== "off" && P[p] && P[p].temperature === null;
    return notUsed || !P[p] ? P.off.color : P[p].color;
  },

  _bars(blocks, P, label = true) {
    return blocks
      .map(([a, e, p], i) => {
        const lab = label && e - a >= 120 && P[p] ? esc(P[p].name) : "";
        return `<b data-i="${esc(i)}" style="left:${(a / 1440) * 100}%;width:${((e - a) / 1440) * 100}%;background:${esc(this._presetColor(P, p))};color:${p === "off" ? "#c8c8c8" : "#1c1c1c"}">${lab}</b>`;
      })
      .join("");
  },

  _renderWeek(scheduled) {
    const box = this._el.weekv;
    const withWeek = scheduled.filter((r) => Array.isArray(this._state(r.entity).attributes.schedule));
    if (!withWeek.some((r) => r.entity === this._weekRoom))
      this._weekRoom = withWeek.length ? withWeek[0].entity : null;
    if (!this._weekRoom) {
      box.innerHTML = `<div class="empty">${esc(tr("No room has a schedule yet: Make schedule on a room first."))}</div>`;
      return;
    }
    const a = this._state(this._weekRoom).attributes;
    const P = presetMap(a);
    const days = weekBlocks(a.schedule);
    const today = (wall().getDay() + 6) % 7;
    const used = new Set(days.flat().map((b) => b[2]));
    const key = JSON.stringify([
      this._weekRoom,
      a.schedule,
      a.presets,
      today,
      withWeek.map((r) => r.entity),
      a.schedule_state,
      a.drives_heat_source,
    ]);
    if (key === this._weekKey) return;
    this._weekKey = key;
    box.innerHTML = `
      <div class="chips">${withWeek.map((r) => `<button class="chip${r.entity === this._weekRoom ? " on" : ""}" data-e="${esc(r.entity)}">${esc(r.label)}</button>`).join("")}</div>
      <div class="legend">${[...used].map((p) => `<span><i style="background:${esc(this._presetColor(P, p))}"></i>${esc(P[p] ? P[p].name : p)}${P[p] && P[p].temperature !== null && p !== "off" ? ` ${fmt(P[p].temperature)}°` : ""}</span>`).join("")}</div>
      <div class="ticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div>
      <div class="lanes">${days.map((b, d) => `<div class="lane${d === today ? " today" : ""}" data-d="${esc(d)}"><span>${esc(dayNames()[d])}</span><div class="bar" role="button" aria-label="${esc(tr("Edit {name}", { name: dayNames()[d] }))}">${this._bars(b, P)}</div></div>`).join("")}</div>
      ${a.drives_heat_source === false ? `<div class="hint along"><ha-icon icon="mdi:radiator" style="--mdc-icon-size:14px;vertical-align:-2px"></ha-icon> ${esc(tr(ALONG_TEXT))}</div>` : ""}
      <div class="hint">${esc(tr("Tap a day to edit it. Away and open windows still win over the schedule."))}</div>
      <div class="dbtns"><button class="btn presets">${esc(tr("Presets"))}</button><button class="btn copy">${esc(tr("Copy to room…"))}</button>${
        a.schedule_state === "off"
          ? `<button class="btn on">${esc(tr("Turn schedule on"))}</button>`
          : `<button class="btn off">${esc(tr("Turn off schedule"))}</button>`
      }</div>`;
    box.querySelectorAll(".chip").forEach((c) =>
      c.addEventListener("click", () => {
        this._weekRoom = c.dataset.e;
        this._weekKey = null;
        this._update();
      }),
    );
    box
      .querySelectorAll(".lane")
      .forEach((l) => l.addEventListener("click", () => this._editor(this._weekRoom, Number(l.dataset.d))));
    box.querySelector(".copy").addEventListener("click", () => this._copyDialog(this._weekRoom));
    box.querySelector(".presets").addEventListener("click", () => this._presetsDialog());
    const off = box.querySelector(".off");
    if (off)
      off.addEventListener("click", () =>
        this._call(INTEGRATION, "set_schedule", { entity_id: this._weekRoom, scheduling: "off" }),
      );
    const on = box.querySelector(".on");
    if (on)
      on.addEventListener("click", () =>
        this._call(INTEGRATION, "set_schedule", { entity_id: this._weekRoom, scheduling: "on" }),
      );
  },

  // ----------------------------------------------------------- today view
  // Every room on one timeline for today, and the changes still to come.
  _renderToday(rooms) {
    const box = this._el.todayv;
    const now = wall();
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const key = JSON.stringify([
      rooms.map((r) => [
        r.entity,
        this._state(r.entity).attributes.schedule,
        this._state(r.entity).attributes.override,
        this._state(r.entity).attributes.schedule_state,
        this._state(r.entity).attributes.presets,
      ]),
      Math.floor(nowMin / 5),
    ]);
    if (key === this._todayKey) return;
    this._todayKey = key;
    const coming = [];
    const lanes = rooms.map((r) => this._todayLane(r, now, coming));
    box.innerHTML = `
      <div class="dsub">${esc(tr("Today · {day}", { day: daysFull()[(now.getDay() + 6) % 7] }))}</div>
      <div class="ticks tticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div>
      <div class="lanes">${lanes.join("")}</div>
      <div class="coming"><h4>${esc(tr("Coming up"))}</h4>${comingHtml(coming)}</div>`;
    // Tap a room: its schedule opens on today
    box.querySelectorAll(".tlane[data-e]").forEach((l) =>
      l.addEventListener("click", () => {
        if (l.dataset.act === "make") this._makeDialog(l.dataset.e);
        else this._editor(l.dataset.e, (wall().getDay() + 6) % 7);
      }),
    );
  },

  // One room's lane in the Today view; its changes still to come go to `coming`.
  _todayLane(r, now, coming) {
    const a = this._state(r.entity).attributes;
    if (a.schedule_state === "none" || a.schedule_state === "blocked") {
      return `<div class="tlane" role="button" data-e="${esc(r.entity)}" data-act="make"><span>${esc(r.label)}</span><div class="tbar"><div class="nosch">${esc(tr("No schedule · holds {temp}°", { temp: fmt(a.temperature) }))}</div></div></div>`;
    }
    if (a.schedule_state === "off" || !Array.isArray(a.schedule)) {
      return `<div class="tlane"><span>${esc(r.label)}</span><div class="tbar"><div class="nosch" style="color:var(--secondary-text-color);background:none">${esc(tr("Scheduling off"))}</div></div></div>`;
    }
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const P = presetMap(a);
    const blocks = todayBlocks(a.schedule, now);
    if (a.schedule_state === "active") coming.push(...this._todayChanges(blocks, nowMin, r.label, P));
    const over = a.override ? this._todayOverride(a.override, r.label, now, coming) : "";
    const bars = blocks
      .map(
        ([a1, e1, p]) =>
          `<b style="left:${dayPct(a1)};width:${dayPct(e1 - a1)};background:${esc(this._presetColor(P, p))}"></b>`,
      )
      .join("");
    return `<div class="tlane" role="button" aria-label="${esc(tr("Edit {name}", { name: r.label }))}" data-e="${esc(r.entity)}" data-act="edit"><span>${esc(r.label)}</span><div class="tbar">${bars}${over}<div class="now" style="left:${dayPct(nowMin)}"></div></div></div>`;
  },

  // The switches still to come today.
  _todayChanges(blocks, nowMin, room, P) {
    const name = (p) => (P[p] ? P[p].name : p);
    const label = (p) =>
      `${name(p)}${P[p] && P[p].temperature !== null && p !== "off" ? ` ${fmt(P[p].temperature)}°` : ""}`;
    return blocks
      .map(([from, , p], i) => ({ from, p, i }))
      .filter(({ from, i }) => from > nowMin && i > 0)
      .map(({ from, p, i }) => ({
        at: from,
        room,
        text: `${name(blocks[i - 1][2])} → ${label(p)}`,
        color: this._presetColor(P, p),
      }));
  },

  // The hatched change by hand from now; its end today goes to `coming`.
  _todayOverride(override, room, now, coming) {
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const until = override.until ? wall(override.until) : null;
    const today = until && until.toDateString() === now.toDateString();
    const end = today ? until.getHours() * 60 + until.getMinutes() : 1440;
    if (until && end < 1440)
      coming.push({ at: end, room, text: tr("Change by hand ends"), color: "var(--hc-override)" });
    return `<div class="over" style="left:${dayPct(nowMin)};width:${dayPct(end - nowMin)}"></div>`;
  },
};
