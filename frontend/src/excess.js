import { tr } from "./i18n.js";
import { degrees } from "./schedule-model.js";
import { INTEGRATION, esc, fmt, num, typedTemp } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

const LOWEST = 5;
const HIGHEST = 35;

/** A room that can take heat for another one: it has a valve or a floor pump that can close. */
const canTake = (a) => {
  const d = a.devices || {};
  return !a.bypass && ((d.trvs || []).length > 0 || !!d.pump);
};

// Where the heat goes that a room can't take from the boiler (#509): the alert, and the window to choose rooms.
/** @satisfies {ThisType<HeatingControlCard>} */
export const ExcessMixin = {
  // The rooms the user should look at: nothing chosen yet, or the chosen rooms can't take it all.
  _excessAlerts(rooms) {
    return rooms.filter((r) => this._attrs(r.entity).excess_alert);
  },

  // From this card to the overview, which shows the room; without that page straight to the choice.
  _excessTap() {
    if (this._hasOverview()) this._goto("/cloudless-overview#excess");
    else this._excessDialog(this._excessAlerts(this._houseRooms(this._rooms()))[0].entity);
  },

  // What is chosen, in a few words, for the room window.
  _excessSummary(a) {
    const c = a.excess_choice;
    if (!c) return tr("not chosen");
    const names = Object.keys(c.rooms).map((id) => this._attrs(id).friendly_name || id);
    return names.join(", ") || tr("no room");
  },

  _excessDialog(entityId) {
    const a = this._attrs(entityId);
    const all = this._houseRooms(this._rooms());
    const lead = (all.find((r) => r.entity === entityId) || {}).label || a.friendly_name;
    const target = num(a.effective_target ?? a.temperature) ?? 20;
    const chosen = a.excess_choice || { rooms: {}, warn: true };
    const rooms = all.filter((r) => r.entity !== entityId && canTake(this._attrs(r.entity)));
    const why =
      a.excess_alert === "not_enough"
        ? tr(
            "The rooms you chose can't take all the heat, so the boiler still switches on and off. Choose more rooms or let them get warmer.",
          )
        : tr(
            "The boiler can't burn low enough for {room} alone, so it can keep switching on and off. Choose the rooms that take the extra heat. They only open when it is needed, and your choice is remembered.",
            { room: lead },
          );
    const html = `${this._head(tr("Excess heat of {room}", { room: lead }), "")}
      <div class="hint">${esc(why)}</div>
      <div class="xrooms">${rooms.map((r) => this._excessRoomHtml(r, chosen.rooms[r.entity], lead, target)).join("")}</div>
      ${rooms.length ? "" : `<div class="hint">${esc(tr("No other room has a valve that can close."))}</div>`}
      <label class="opt"><input type="checkbox" class="xwarn"${chosen.warn ? " checked" : ""}><span><b>${esc(tr("Keep warning me about this room"))}</b>
        <small>${esc(tr("Off: no more alerts, also when no room is chosen."))}</small></span></label>
      <div class="dbtns"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary save">${esc(tr("Save"))}</button></div>`;
    this._openDialog(html, (d) => this._wireExcess(d, entityId, !!a.excess_choice));
  },

  _excessRoomHtml(r, limit, lead, target) {
    const s = this._state(r.entity);
    const now = degrees(this._attrs(r.entity).current_temperature);
    const own = typeof limit === "number";
    const kind = own ? "own" : limit || "same";
    const optHtml = (value, text) =>
      `<option value="${esc(value)}"${value === kind ? " selected" : ""}>${esc(text)}</option>`;
    const small = s && s.state === "off" ? tr("{temp} · off: takes heat only while it is on", { temp: now }) : now;
    const options = [
      optHtml("same", tr("Same as {room} ({temp})", { room: lead, temp: degrees(target) })),
      optHtml("own", tr("A temperature")),
      optHtml("unlimited", tr("No maximum")),
    ];
    return `<div class="xroom" data-x="${esc(r.entity)}">
      <label class="opt"><input type="checkbox" class="xon"${limit === undefined ? "" : " checked"}><span><b>${esc(r.label)}</b><small>${esc(small)}</small></span></label>
      <div class="xmax"><label><span>${esc(tr("Warms to"))}</span><select>${options.join("")}</select></label>
        <label class="xown"><input type="text" inputmode="decimal" aria-label="${esc(tr("Maximum temperature"))}" value="${fmt(own ? limit : target)}"><span>°</span></label></div>
      <div class="hint xhot">${esc(tr("This room keeps warming up for as long as {room} asks for heat.", { room: lead }))}</div>
    </div>`;
  },

  _wireExcess(d, entityId, decided) {
    const rows = [...d.querySelectorAll(".xroom")].map((el) => ({
      el,
      id: el.dataset.x,
      on: el.querySelector(".xon"),
      kind: el.querySelector("select"),
      own: el.querySelector(".xown input"),
    }));
    const warn = d.querySelector(".xwarn");
    const save = d.querySelector(".save");
    const limitOf = (r) => (r.kind.value === "own" ? typedTemp(r.own.value) : r.kind.value);
    const wrong = (v) => v === null || (typeof v === "number" && (v < LOWEST || v > HIGHEST));
    const show = () => {
      rows.forEach((r) => {
        r.el.querySelector(".xmax").hidden = !r.on.checked;
        r.el.querySelector(".xown").hidden = r.kind.value !== "own";
        r.el.querySelector(".xhot").hidden = !r.on.checked || r.kind.value !== "unlimited";
      });
      const picked = rows.filter((r) => r.on.checked);
      // Nothing chosen and still to be warned is no choice, unless it takes an earlier one back
      save.disabled = picked.some((r) => wrong(limitOf(r))) || (!picked.length && warn.checked && !decided);
    };
    d.addEventListener("input", show);
    d.addEventListener("change", show);
    d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
    save.addEventListener("click", () => {
      const rooms = Object.fromEntries(rows.filter((r) => r.on.checked).map((r) => [r.id, limitOf(r)]));
      this._call(INTEGRATION, "set_excess_rooms", { entity_id: entityId, rooms, warn: warn.checked });
      this._closeDialog();
    });
    show();
  },
};
