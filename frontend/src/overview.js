/*
 * Overview card (#411): custom:cloudless-overview-card, the whole system on one screen. The boiler on the
 * left, every room with its devices next to it, and a window per room that explains why it is heating.
 * Live state only; history stays in the other card's Boiler view. Made for a dashboard view of type Panel;
 * it also runs without a dashboard, as a panel of Home Assistant (then nobody calls setConfig).
 *
 * It extends the Cloudless Thermostat Card for what both show the same way: finding the rooms, roles, the
 * boiler's state, the status line and the dialogs with the schedule editor.
 */
import { HeatingControlCard } from "./card.js";
import { CONDENSING_RETURN, isBad, isOnState } from "./boiler-model.js";
import { HeatingControlCardEditor, SCHEMA } from "./editor.js";
import { tr, trMark } from "./i18n.js";
import {
  asksForHeat,
  badgeOf,
  deviceIndex,
  gapOf,
  readinessLines,
  readinessOf,
  roomDevices,
  roomSteps,
  roomStory,
  waterFlows,
  repeatsReading,
} from "./overview-model.js";
import { pidChanges, pidGains, pidHtml } from "./overview-pid.js";
import {
  BOILER,
  LAYOUTS,
  floorOf,
  housePlan,
  phoneWide,
  pickLayout,
  placeRooms,
  roomEntities,
} from "./overview-house.js";
import { heatersOf, housePlaces, oneColumn, pipesHtml, tilePlaces, waterShade } from "./overview-pipes.js";
import { OVERVIEW_STYLE } from "./overview-style.js";
import { decisionLine, editable } from "./room-model.js";
import { degrees } from "./schedule-model.js";
import { DEFAULTS, INTEGRATION, esc, fmt, num, presetMap } from "./util.js";

// Options the integration fills in when the card configuration leaves them out (boiler_entities of the
// winning room sensor), and the DIYLess sensors that fill in what is left.
const FROM_INTEGRATION = ["boiler", "hot_water", "flame", "flow_limit", "outdoor"];
const FROM_DIYLESS = {
  modulation: "diyless_modulation",
  pressure: "diyless_pressure",
  fault: "diyless_fault",
};
const FLAME =
  "M24 4 C28 16 40 24 40 40 C40 52 33 58 24 58 C15 58 8 52 8 40 C8 30 14 26 17 18 C19 24 21 24 22 22 C22 14 22 9 24 4 Z";
const DOCS = "https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/docs/overview-card.md";
// Where this device remembers the chosen layout (#479).
const LAYOUT_KEY = "cloudless-overview-layout";
const SOURCES = { switch: trMark("On/off"), otgw: trMark("OpenTherm Gateway") };

const signed = (v) => (v === null ? null : `${v.toFixed(1)}°`);

export class CloudlessOverviewCard extends HeatingControlCard {
  constructor() {
    super();
    this._tiles = new Map(); // entity_id -> element
    this._width = 0; // of the card's contents, for the house layout
    this._phone = false; // that width is a phone's
    // The house divides its rows by width, and the pipes follow the size of every tile
    this._resize = window.ResizeObserver && new ResizeObserver(() => this._resized());
    this.shadowRoot.addEventListener("click", (ev) => this._tap(ev));
    this.shadowRoot.addEventListener("keydown", (ev) => {
      if (/** @type {KeyboardEvent} */ (ev).key === "Escape") this._closeDialog();
    });
  }

  static getConfigElement() {
    return document.createElement("cloudless-overview-card-editor");
  }

  getCardSize() {
    return 12;
  }

  getGridOptions() {
    return /** @type {any} */ ({ columns: "full", rows: "auto" });
  }

  // As a panel of Home Assistant: no setConfig, but panel (with an optional config) and narrow.
  set panel(panel) {
    this.toggleAttribute("panel", !!panel);
    const config = { ...(panel && panel.config) };
    delete config._panel_custom; // Home Assistant's own: where the element is loaded from
    this.setConfig(config);
  }

  set narrow(narrow) {
    this._narrow = !!narrow;
    if (this._config) this._update();
  }

  get hass() {
    return this._hass;
  }

  set hass(hass) {
    if (!this._config) this.setConfig({});
    super.hass = hass;
  }

  _build() {
    this.shadowRoot.innerHTML = `
      <style>${OVERVIEW_STYLE}</style>
      <ha-card class="ov">
        <div id="fault" data-e=""><ha-icon icon="mdi:alert-octagon"></ha-icon><div>${esc(tr("Boiler fault"))}<small>${esc(tr("The boiler reports a fault. Check its display; heating may not work."))}</small></div></div>
        <div class="head ohead">
          <button class="omenu" id="menu" data-act="menu" aria-label="${esc(tr("Menu"))}"><ha-icon icon="mdi:menu"></ha-icon></button>
          <button class="icon" data-act="boiler" title="${esc(tr("Boiler"))}"><ha-icon id="flame" icon="mdi:fire-off"></ha-icon><span id="drip"></span></button>
          <div class="htext" data-act="winner">
            <div class="title" id="title"></div>
            <div class="winner" id="winner"></div>
            <div class="sub" id="sub"></div>
            <div class="flowline" id="flowline"><ha-icon id="drop" icon="mdi:water"></ha-icon><span id="flowText"></span></div>
          </div>
          <div class="ofacts" id="facts"></div>
          <button class="olayout" id="layout" data-act="layout"><ha-icon></ha-icon></button>
        </div>
        <div class="note shadown" id="shadown"><ha-icon icon="mdi:eye-outline"></ha-icon><span>${esc(tr("Shadow mode: this shows what it would do, nothing is controlled."))}</span></div>
        <div class="note" id="sched" data-e=""><ha-icon icon="mdi:calendar-clock"></ha-icon><span>${esc(tr("Central heating switch is off"))}</span></div>
        <div class="note" id="warn" data-e=""><ha-icon icon="mdi:alert"></ha-icon><span id="warnText"></span></div>
        <div class="osys" id="sys">
          <div class="oboiler" id="oboiler">
            <h2>${esc(tr("Boiler"))}<span id="source"></span></h2>
            <div class="oburn">
              <div class="oflame" id="burner" role="img">
                ${this._flameHtml()}
              </div>
              <div class="opump" id="pump" role="img" data-e="">${this._pumpHtml()}</div>
            </div>
            <div class="ostate" id="bstate"></div>
            <div id="blines"></div>
          </div>
          <div class="orooms" id="rooms"></div>
        </div>
        <div class="olegend" id="legend"></div>
        <a class="ohelp" id="help" target="_blank" rel="noreferrer"><ha-icon icon="mdi:help-circle-outline"></ha-icon><span></span></a>
      </ha-card>`;
    const $ = (id) => this.shadowRoot.getElementById(id);
    this._el = /** @type {any} */ ({ card: this.shadowRoot.querySelector("ha-card") });
    for (const id of ["title", "winner", "sub", "flame", "flowline", "flowText", "sched", "warn", "warnText"])
      this._el[id] = $(id);
    for (const id of ["menu", "facts", "shadown", "source", "burner", "pump", "bstate", "blines", "rooms", "fault"])
      this._el[id] = $(id);
    for (const id of ["layout", "sys", "oboiler", "legend", "help"]) this._el[id] = $(id);
    this._planKey = null;
    this._pipes = document.createElement("div");
    this._pipes.className = "opipes";
    this._pipes.setAttribute("aria-hidden", "true"); // each room's window says it in words
    this._tiles.clear();
    this._dlg = this._detail = null;
  }

  _flameHtml() {
    const pathHtml = (cls) => `<path class="${esc(cls)}" d="${esc(FLAME)}"></path>`;
    const inner = [
      `<ellipse class="glow" cx="24" cy="40" rx="22" ry="20"></ellipse>`,
      pathHtml("out"),
      pathHtml("f f1"),
      `<g transform="translate(5 14) scale(.78)">${[pathHtml("f f2")].join("")}</g>`,
      `<g transform="translate(12 30) scale(.5)">${[pathHtml("f f3")].join("")}</g>`,
    ];
    return `<svg viewBox="0 0 48 60" aria-hidden="true">${inner.join("")}</svg>`;
  }

  // A pump as in a piping diagram: the water pipe through a housing with a wheel, which turns while it pumps.
  _pumpHtml() {
    const bladesHtml = [0, 90, 180, 270]
      .map((a) => `<path d="M24 24 C25 17 29 14 33 14" transform="rotate(${fmt(a, 0)} 24 24)"></path>`)
      .join("");
    return `<svg viewBox="0 0 48 48" aria-hidden="true"><path class="pipe" d="M0 24 H7 M41 24 H48"></path><circle class="case" cx="24" cy="24" r="17"></circle><g class="wheel">${[bladesHtml].join("")}</g><circle class="hub" cx="24" cy="24" r="3"></circle></svg>`;
  }

  // What a tap does. Only inside this card and its room window: the schedule editor handles its own taps.
  _tap(ev) {
    const at = (sel) => ev.target.closest(sel);
    if (!at(".ov, .odetail")) return;
    const act = at("[data-act]");
    const entity = at("[data-e]");
    const tile = at("[data-room]");
    const room = tile ? tile.dataset.room : this._detail;
    if (act) this._act(act.dataset.act, room);
    // Anywhere on a tile, its devices too: the room window (never a radiator valve's own thermostat)
    else if (tile) this._openRoom(room);
    else if (entity) this._moreInfo(entity.dataset.e);
  }

  _act(name, room) {
    const acts = {
      menu: () => this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })),
      boiler: () => this._moreInfo(this._iconTarget),
      winner: () => (this._flowHead ? this._moreInfo(this._config.water_flow) : this._openRoom(this._winnerEntity)),
      target: () => this._setTarget(room),
      close: () => this._closeDialog(),
      pid: () => this._openPid(),
      schedule: () => this._editor(room),
      history: () => this._goto(`/history?entity_id=${encodeURIComponent(this._historyIds(room).join(","))}`),
      layout: () => this._switchLayout(),
      areas: () => this._goto("/config/areas/dashboard"),
      edit: () => this._goto(`/config/integrations/integration/${INTEGRATION}`),
      excess: () => this._excessDialog(room),
    };
    acts[name]();
  }

  // The room's target and how long it lasts, as in the Rooms tab. A room that can't take one yet (no
  // schedule, unavailable) opens its window, which says why.
  _setTarget(room) {
    const a = this._attrs(room);
    const locked = isBad(this._state(room)) || ["none", "blocked"].includes(a.schedule_state);
    if (locked) this._openRoom(room);
    else this._targetTap(room);
  }

  _isAdmin() {
    return !!(this._hass.user && this._hass.user.is_admin);
  }

  // The settings of whichever PID runs the boiler. Flow PID: the integration's own settings. Boiler PID: its
  // Kp, Ki and Kd in a window; when the integration doesn't know those numbers, the thermostat's device page.
  _openPid() {
    if (this._pidMode === "flow") return this._goto(`/config/integrations/integration/${INTEGRATION}`);
    const known = this._systemAttrs().boiler_entities || {};
    const gains = pidGains(known, (id) => this._state(id));
    if (gains.length) return this._pidDialog(gains);
    const id = this._source.entity;
    const entry = (this._hass.entities || {})[id];
    if (this._isAdmin() && entry && entry.device_id) return this._goto(`/config/devices/device/${entry.device_id}`);
    return this._moreInfo(id);
  }

  _pidDialog(gains) {
    const html = `${this._head(tr("Boiler PID"), "")}${pidHtml(gains, this._isAdmin())}`;
    this._openDialog(html, (d) => {
      d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
      const save = d.querySelector(".save");
      if (!save) return;
      const inputs = [...d.querySelectorAll("input")];
      const typed = (id) => inputs.find((i) => i.dataset.id === id).value;
      const check = () => (save.disabled = pidChanges(gains, typed) === null);
      inputs.forEach((i) => i.addEventListener("input", check));
      save.addEventListener("click", () => {
        (pidChanges(gains, typed) || []).forEach(({ id, value }) =>
          this._call(id.split(".")[0], "set_value", { entity_id: id, value }),
        );
        this._closeDialog();
      });
    });
  }

  _historyIds(entityId) {
    const d = this._attrs(entityId).devices || {};
    return [entityId, d.sensor, ...(d.trvs || []), d.pump].filter((id) => id && this._state(id));
  }

  // New HTML only when it differs, so nothing flickers and taps are not lost; the focus stays where it was.
  _put(el, html) {
    if (el._html === html) return;
    el._html = html;
    const act = this.shadowRoot.activeElement;
    const sel = act && el.contains(act) && act.id ? `#${act.id}` : null;
    el.innerHTML = html;
    if (sel && el.querySelector(sel)) el.querySelector(sel).focus();
  }

  // Attributes of the integration's winning room sensor (boiler_entities, heat_source).
  _systemAttrs() {
    const id = this._ownEntity("winner");
    return id ? this._attrs(id) : {};
  }

  // An entity of the integration by its translation key, or null.
  _ownEntity(key) {
    const ents = this._hass.entities || {};
    const id = Object.keys(ents).find((k) => ents[k].platform === INTEGRATION && ents[k].translation_key === key);
    return id && this._state(id) ? id : null;
  }

  // Boiler entities the configuration leaves out: from the integration, else the defaults.
  _fillConfig(system) {
    const known = system.boiler_entities || {};
    const open = (k) => this._own[k] === undefined;
    FROM_INTEGRATION.filter(open).forEach((k) => (this._config[k] = known[k] || DEFAULTS[k] || null));
    Object.keys(FROM_DIYLESS)
      .filter(open)
      .forEach((k) => (this._config[k] = this._ownEntity(FROM_DIYLESS[k]) || DEFAULTS[k]));
  }

  // Without a flame or central heating sensor the heat source's own state says whether it is on.
  _burner() {
    const c = this._config;
    this._plain = !this._state(c.boiler) && !this._state(c.flame);
    if (!this._plain) return super._burner();
    const src = this._state(this._source.entity);
    const action = src && src.attributes.hvac_action;
    const on =
      this._source.type === "switch" ? isOnState(src) : action ? action === "heating" : this._anyWinner(this._rooms());
    const offline = !!src && src.state === "unavailable";
    const chActive = on && !offline;
    return { offline, chActive, dhw: this._on(c.hot_water), firing: chActive, flameState: undefined };
  }

  _anyWinner(rooms) {
    return rooms.some((r) => this._attrs(r.entity).is_winner === true);
  }

  _update() {
    if (!this._el || !this._hass) return;
    const e = this._el;
    const system = this._systemAttrs();
    this._source = system.heat_source || {};
    this._fillConfig(system);
    const rooms = this._rooms();
    const house = this._houseRooms(rooms);
    const b = this._boilerStatus();
    const w = this._winnerInfo(house);
    this._winnerEntity = w.entity;
    const h = this._houseStatus(house, b.chDisabled);
    this._headline(b, h, w);
    const flowing = this._flowStatus(b, w);
    const icon = this._headerIcon(b, flowing);
    const cold = icon === "mdi:water-pump";
    e.flame.setAttribute("icon", icon);
    this._iconTarget = this._iconTargetFor(b, cold);
    this._updateWarnings(b, h.chOff);
    this._updateCardClasses(b, cold);
    this._updateHead(house);
    this._put(e.facts, this._factsHtml(house, b));
    this._updateBoiler(b);
    this._updateTiles(rooms, b);
  }

  // Title, menu button, shadow note and what the banners open.
  _updateHead(house) {
    const e = this._el;
    const c = this._config;
    e.title.textContent = this._own.title === undefined ? tr(c.title || "") : c.title || "";
    [
      [e.fault, c.fault],
      [e.sched, c.ch_enabled],
      [e.warn, c.pressure],
    ].forEach(([el, id]) => (el.dataset.e = id || ""));
    e.shadown.classList.toggle(
      "show",
      house.some((r) => this._attrs(r.entity).shadow === true),
    );
    const menu = this.hasAttribute("panel") && (this._narrow || this._hass.dockedSidebar === "always_hidden");
    e.menu.classList.toggle("show", menu);
  }

  // A measured value from an entity's state, or null.
  _value(id) {
    const s = this._state(id);
    return s ? num(s.state) : null;
  }

  // Outdoor temperature: a sensor, or a weather entity's temperature.
  _outdoor() {
    const s = this._state(this._config.outdoor);
    return s ? (num(s.state) ?? num(s.attributes.temperature)) : null;
  }

  _factsHtml(house, b) {
    const c = this._config;
    this._pidMode = this._pidModeOf(house);
    const pid = this._pidMode === "boiler" || (this._pidMode === "flow" && this._isAdmin());
    const fact = (key, label, value, entity, bad) =>
      value === null
        ? ""
        : `<button class="ofact${bad ? " bad" : ""}" id="fact-${esc(key)}"${entity ? ` data-e="${esc(entity)}"` : ""}><b>${esc(value)}</b><span>${esc(label)}</span></button>`;
    const out = this._outdoor();
    const flow = this._value(c.water_flow);
    const asking = house.filter((r) => asksForHeat(this._attrs(r.entity))).length;
    return [
      fact("outdoor", tr("Outdoor"), out === null ? null : `${fmt(out)}°`, c.outdoor),
      fact("pressure", tr("Pressure"), isNaN(b.p) ? null : `${fmt(b.p)} bar`, c.pressure, b.lowP || b.highP),
      fact("tap", tr("Tap water"), flow > 0 ? `${fmt(flow)} L/min` : null, c.water_flow),
      fact("asking", tr("Rooms asking"), tr("{n} of {total}", { n: asking, total: house.length }), null),
      pid
        ? `<button class="ofact" id="fact-mode" data-act="pid" title="${esc(tr("PID settings"))}"><b>${esc(this._controlMode())}<ha-icon icon="mdi:cog"></ha-icon></b><span>${esc(tr("Control"))}</span></button>`
        : fact("mode", tr("Control"), this._controlMode(), null),
    ].join("");
  }

  // Which PID works out how hard the boiler burns: the integration's, the boiler thermostat's, or none.
  _pidModeOf(house) {
    if (house.some((r) => this._attrs(r.entity).flow)) return "flow";
    return ["climate", "otgw"].includes(this._source.type) ? "boiler" : null;
  }

  _controlMode() {
    if (this._pidMode) return this._pidMode === "flow" ? tr("Flow PID") : tr("Boiler PID");
    return this._source.type === "switch" ? tr("On/off") : null;
  }

  // The water at the boiler, null for a sensor that is not there.
  _water() {
    return { flow: this._value(this._config.flow_temp), ret: this._value(this._config.return_temp) };
  }

  _boilerState(b) {
    const states = [
      [b.offline, tr("Offline")],
      [b.fault, tr("Fault")],
      [this._plain, b.firing ? tr("On") : tr("Off")],
      [b.dhw, tr("Hot water")],
      [b.heating, tr("Heating")],
      [b.pumping, tr("Pumping")],
    ];
    const hit = states.find(([when]) => when);
    return hit ? hit[1] : tr("Idle");
  }

  _updateBoiler(b) {
    const e = this._el;
    const on = b.firing && !b.fault;
    // No modulation sensor: a medium flame
    e.burner.style.setProperty("--m", String(b.mod === null ? 0.5 : Math.max(0, Math.min(1, b.mod / 100))));
    e.burner.classList.toggle("on", on);
    e.burner.classList.toggle("dhw", b.dhw);
    e.burner.setAttribute("aria-label", on ? tr("Burner on") : tr("Burner off"));
    this._updatePump(b);
    e.source.textContent = SOURCES[this._source.type] ? tr(SOURCES[this._source.type]) : "";
    e.bstate.textContent = this._boilerState(b);
    this._put(e.blines, this._linesHtml(b));
  }

  // Pumping to the rooms, with or without the burner: the boiler's own central heating signal. While tap
  // water is heated the boiler keeps its water to itself. No icon without that signal: never a guess.
  _updatePump(b) {
    const el = this._el.pump;
    const id = this._config.boiler;
    const signal = this._state(id);
    const known = !!signal && !isBad(signal);
    const on = known && b.chActive && !b.dhw && !b.fault;
    const text = on ? tr("Pumping to the rooms") : tr("Not pumping to the rooms");
    el.style.display = known ? "" : "none";
    el.dataset.e = known ? id : "";
    el.classList.toggle("on", on);
    el.setAttribute("aria-label", text);
    el.title = text;
  }

  _linesHtml(b) {
    const c = this._config;
    const { flow, ret } = this._water();
    const asked = this._flowAsked();
    const spread = flow === null || ret === null ? null : flow - ret;
    const out = [
      b.fault ? "" : this._modulationHtml(b.mod),
      this._lineHtml(tr("Flow"), signed(flow), c.flow_temp, "w-supply"),
      this._lineHtml(tr("Return"), signed(ret), c.return_temp, "w-return"),
      asked ? this._lineHtml(asked.label, degrees(asked.value), asked.entity) : "",
      this._lineHtml(tr("Flow − return"), signed(spread)),
      // Only while it burns: a boiler that is off condenses nothing
      b.firing && !b.fault ? this._condensingHtml(ret) : "",
      this._plain && flow === null ? `<div class="oline">${esc(tr("No flame or temperature sensors"))}</div>` : "",
      this._hotWaterHtml(b.dhw),
    ];
    return out.join("");
  }

  // One line of the boiler block; nothing for a missing value.
  _lineHtml(label, value, entity = null, cls = "") {
    if (value === null) return "";
    return `<div class="oline"${entity ? ` data-e="${esc(entity)}"` : ""}><span>${esc(label)}</span><b class="${esc(cls)}">${esc(value)}</b></div>`;
  }

  _modulationHtml(mod) {
    if (mod === null) return "";
    const width = Math.max(0, Math.min(100, mod));
    return `<div class="omod"><div style="width:${fmt(width, 0)}%"></div></div>${this._lineHtml(tr("Modulation"), `${fmt(mod, 0)} %`, this._config.modulation)}`;
  }

  _condensingHtml(ret) {
    if (ret === null) return "";
    const yes = ret < CONDENSING_RETURN;
    return this._lineHtml(tr("Condensing"), yes ? tr("yes") : tr("no"), this._config.return_temp, yes ? "ok" : "warn");
  }

  _hotWaterHtml(on) {
    const id = this._config.hot_water;
    if (!this._state(id)) return "";
    return `<div class="ohot" data-e="${esc(id)}"><ha-icon icon="mdi:shower-head"></ha-icon>${esc(on ? tr("Hot water running") : tr("Hot water off"))}</div>`;
  }

  // The flow asked for with Flow from the integration; else the boiler's limit, or what the thermostat asks.
  _flowAsked() {
    const c = this._config;
    const asked = { label: tr("Flow asked"), value: this._value(c.flow_setpoint), entity: c.flow_setpoint };
    const limit = { label: tr("Flow limit"), value: this._value(c.flow_limit), entity: c.flow_limit };
    const own = this._rooms().some((r) => this._attrs(r.entity).flow);
    return (own ? [asked, limit] : [limit, asked]).find((x) => x.value > 0) || null;
  }

  // ------------------------------------------------------------------ rooms
  _updateTiles(rooms, b) {
    const box = this._el.rooms;
    const key = rooms.map((r) => r.entity).join();
    if (key !== this._rowKey || !this._tiles.size) {
      this._rowKey = key;
      this._tiles.clear();
      // What the target dialog knows of a room
      this._rows = new Map(rooms.map((r) => [r.entity, { room: r, pending: null, timer: null, clear: null }]));
      box.innerHTML = rooms.length ? "" : `<div class="empty">${esc(tr("No rooms found"))}</div>`;
      rooms.forEach((r) => {
        const el = document.createElement("div");
        el.dataset.room = r.entity;
        this._tiles.set(r.entity, el);
      });
      this._planKey = null;
      this._watchSizes();
    }
    this._arrange(rooms);
    if (this._indexed !== this._hass.entities) {
      this._indexed = this._hass.entities;
      this._index = deviceIndex(this._indexed);
    }
    const hub = { state: (id) => this._state(id), entities: this._hass.entities, index: this._index };
    this._views = new Map(rooms.map((r) => [r.entity, this._roomView(r, b, hub)]));
    this._views.forEach((v, id) => {
      const el = this._tiles.get(id);
      el.className = `otile k-${v.kind}${v.flows ? " flows" : ""}${v.a.excess_alert ? " xwarned" : ""}`;
      this._put(el, this._tileHtml(v));
    });
    this._status = b;
    this._drawPipes();
    this._showAlert();
    this._renderDetail();
  }

  // --------------------------------------------------------------- layout
  _watchSizes() {
    if (!this._resize) return;
    this._resize.disconnect();
    [this._el.sys, this._el.oboiler, ...this._tiles.values()].forEach((el) => this._resize.observe(el));
  }

  _resized() {
    const width = this._el.sys.clientWidth;
    if (!width) return;
    const wider = width !== this._width;
    this._width = width;
    if (!this._views) return;
    if (wider) this._arrange(this._rooms());
    this._places = null;
    this._drawPipes();
  }

  // Puts the boiler and the tiles in the chosen layout. The elements themselves stay the same, so nothing
  // is drawn again; without a change in the layout, the rooms or the floors this does nothing.
  _arrange(rooms) {
    const h = this._hass;
    const placed = placeRooms(
      rooms.map((r) => ({
        entity: r.entity,
        floor: floorOf(h, roomEntities(r.entity, this._attrs(r.entity).devices)),
      })),
      floorOf(h, this._boilerPlace()),
      h.floors || {},
    );
    const width = this._width || this._el.sys.clientWidth;
    if (width) this._phone = phoneWide(width, this._phone);
    this._layout = pickLayout(this._chosen(), this._config.layout, !!placed.floors[0].id, this._phone);
    const house = this._layout === "house" && rooms.length > 0;
    const plan = house ? housePlan(placed, width || 1200) : null;
    const key = JSON.stringify([plan, this._isAdmin()]);
    if (key === this._planKey) return;
    this._planKey = key;
    this._plan = plan;
    this._places = null;
    this._updateSwitch(rooms.length > 0);
    this._updateHelp(house);
    this._el.sys.classList.toggle("house", house);
    if (plan) this._buildHouse(plan);
    else {
      this._el.rooms.append(...this._tiles.values());
      this._el.sys.replaceChildren(this._el.oboiler, this._el.rooms, this._pipes);
    }
  }

  // Where the boiler hangs: the area of the integration's own device first, because the user can set that
  // without touching anything else; then the boiler's sensors and the thermostat it is run by.
  _boilerPlace() {
    const c = this._config;
    return [this._ownEntity("winner"), c.boiler, c.flame, c.flow_temp, this._source.entity];
  }

  _buildHouse(plan) {
    const rowHtml = (row, i) => {
      const cls = `${row.loft ? " loft" : ""}${row.below ? " below" : ""}`;
      const nameHtml = row.name ? `<span class="ofname" title="${esc(row.name)}">${esc(row.name)}</span>` : "";
      return `<div class="ofloor${esc(cls)}" data-row="${fmt(i, 0)}">${[nameHtml].join("")}<div class="orow${row.wide ? " wide" : ""}" style="--n:${fmt(row.cells.length, 0)}"></div></div>`;
    };
    const slabHtml = (row, i) => `<div class="oslab${row.last ? "" : " inner"}" data-slab="${fmt(i, 0)}"></div>`;
    // The ground lies on top of the first floor under it
    const under = plan.rows.findIndex((r) => r.below);
    const ground = `<div class="oground"></div>`;
    const floors = plan.rows
      .flatMap((r, i) => [i && i === under ? ground : "", rowHtml(r, i), slabHtml(r, i)])
      .slice(1);
    if (under < 1) floors.push(ground);
    const box = document.createElement("div");
    box.className = `ohouse${plan.narrow ? " narrow" : ""}`;
    const roofHtml = `<div class="oroof"><i class="ochimney"><i></i><i></i><i></i></i><i class="oedge"></i><i class="oinside"></i><i class="otop"></i></div>`;
    // The roof and the top floor together, because a sloped roof covers both
    box.innerHTML = `<div class="oupper${plan.rows[0].loft ? " sloped" : ""}">${[roofHtml, floors[0]].join("")}</div>${floors.slice(1).join("")}`;
    box.querySelectorAll(".orow").forEach((el, i) => el.append(...plan.rows[i].cells.map((id) => this._cell(id))));
    this._el.sys.replaceChildren(box, ...this._looseBox(plan), this._pipes);
  }

  _cell(id) {
    return id === BOILER ? this._el.oboiler : this._tiles.get(id);
  }

  // Under the house: the rooms Home Assistant has no floor for, or how to get floors at all.
  _looseBox(plan) {
    if (plan.floors && !plan.loose.length) return [];
    const box = document.createElement("div");
    box.className = "oloose";
    const text = plan.floors
      ? tr("Home Assistant doesn't know the floor of these rooms yet.")
      : tr("Home Assistant doesn't know your floors yet, so every room is on one floor.");
    const linkHtml = this._isAdmin()
      ? `<button class="olink" id="act-areas" data-act="areas">${esc(tr("Set areas and floors"))}</button>`
      : "";
    box.innerHTML = `<p><ha-icon icon="mdi:floor-plan"></ha-icon><span>${esc(text)} ${[linkHtml].join("")}</span></p><div class="orooms${plan.looseWide ? " wide" : ""}"></div>`;
    box.querySelector(".orooms").append(...plan.loose.map((id) => this._cell(id)));
    return [box];
  }

  // The button in the header shows the layout it switches to.
  _updateSwitch(show) {
    const el = this._el.layout;
    const text = this._layout === "house" ? tr("Show as tiles") : tr("Show as a house");
    el.style.display = show ? "" : "none";
    el.title = text;
    el.setAttribute("aria-label", text);
    el.firstElementChild.setAttribute("icon", this._layout === "house" ? "mdi:view-grid-outline" : "mdi:home-outline");
  }

  // The link to the documentation under the card. Always there in the house: a room can also be on the wrong floor.
  _updateHelp(house) {
    const el = this._el.help;
    el.href = house ? `${DOCS}#the-house` : DOCS;
    el.lastElementChild.textContent = house
      ? tr("Room on the wrong floor? How to set it up")
      : tr("About this overview");
  }

  _switchLayout() {
    const setting = LAYOUTS.includes(this._config.layout) ? this._config.layout : null;
    this._choice = { layout: this._layout === "house" ? "tiles" : "house", setting };
    try {
      window.localStorage.setItem(LAYOUT_KEY, JSON.stringify(this._choice));
    } catch {
      // No storage (private window): the choice lasts until the page is reloaded
    }
    this._arrange(this._rooms());
    this._drawPipes();
  }

  // ---------------------------------------------------------------- pipes
  // Measured only after something moved or changed size, never on every state: that would make a slow
  // tablet work out the page each time.
  _drawPipes() {
    const any = this._tiles.size > 0;
    const water = this._water();
    // On the card itself: the boiler's numbers and the legend have the same colours
    this._el.card.style.setProperty("--supply-deep", `${waterShade("supply", water.flow)}%`);
    this._el.card.style.setProperty("--return-deep", `${waterShade("return", water.ret)}%`);
    this._put(this._el.legend, any ? this._legendHtml() : "");
    if (!any) return this._put(this._pipes, "");
    const counts = new Map([...this._views].map(([id, v]) => [id, heatersOf(v).length]));
    const key = [...counts.values()].join();
    if (!this._places || !this._resize || key !== this._heaters) this._places = this._measure(counts);
    this._heaters = key;
    const label = (text, v) => (v === null ? "" : `${text} ${Math.round(v)}°`);
    const labels = { supply: label(tr("Flow"), water.flow), back: label(tr("Return"), water.ret) };
    this._put(this._pipes, pipesHtml(this._places, this._views, labels));
  }

  // counts: how many radiators each room has
  _measure(counts) {
    const { sys, rooms, oboiler, bstate } = this._el;
    if (this._plan) return housePlaces(sys, this._plan, BOILER, this._tiles, counts, bstate);
    const single = oneColumn(rooms);
    sys.classList.toggle("single", single);
    return tilePlaces(sys, rooms, this._tiles, counts, oboiler, single);
  }

  // What the colours mean; without a temperature sensor their strength says nothing.
  _legendHtml() {
    const { flow, ret } = this._water();
    const item = (cls, text) => `<span><i class="${esc(cls)}"></i>${esc(text)}</span>`;
    return [
      flow === null ? item("supply", tr("Flow")) : item("supply scale", tr("Flow: hotter is deeper red")),
      ret === null ? item("return", tr("Return")) : item("return scale", tr("Return: cooler is deeper blue")),
      item("on", tr("Stripes: water flows")),
      item("dry", tr("No flow")),
    ].join("");
  }

  // What was chosen on this device, or null.
  _chosen() {
    if (this._choice === undefined) {
      this._choice = null;
      try {
        this._choice = JSON.parse(window.localStorage.getItem(LAYOUT_KEY) || "null");
      } catch {
        // No storage, or something unreadable in it: nothing chosen
      }
    }
    return this._choice;
  }

  // Everything a tile and the room window show of a room.
  _roomView(room, b, hub) {
    // With a fault no room drives the boiler, it only asks
    const runs = !b.fault;
    const ctx = {
      heating: runs && b.heating,
      pumping: runs && b.pumping,
      offline: b.offline,
      winner: this._winnerEntity,
    };
    const st = this._rowState({ pending: null, timer: null, clear: null, room }, room, ctx);
    const devs = roomDevices(st.a.devices, room.label, hub);
    const line = decisionLine(st.a) || this._schedLine(st.a, !st.isOff, st.follows);
    const badge = badgeOf(st, ctx);
    return {
      entity: room.entity,
      label: room.label,
      a: st.a,
      isOff: st.isOff,
      kind: badge.kind,
      badge: badge.text,
      line: line ? line.text : "",
      gap: gapOf(st.a),
      asks: asksForHeat(st.a),
      flows: waterFlows(devs, b),
      onOff: this._source.type === "switch",
      devs,
    };
  }

  _tileHtml(v) {
    const id = v.entity.replace(/\W/g, "-");
    const short = v.isOff || v.gap === null ? 0 : Math.max(0, Math.min(1, v.gap / 2)) * 100;
    return `<div class="oth"><button class="oname" id="name-${esc(id)}">${esc(v.label)}</button>${this._alertHtml(v)}<span class="obadge k-${esc(v.kind)}">${esc(v.badge)}</span></div>
      <button class="otemps" id="temp-${esc(id)}" data-act="target" title="${esc(tr("Set the temperature and for how long"))}"><b>${fmt(v.a.current_temperature)}°</b><span>→ ${esc(v.isOff ? tr("Off") : degrees(v.a.temperature))}</span></button>
      <div class="ogap"><div style="width:${fmt(short, 0)}%"></div></div>
      <div class="owhy">${esc(v.line)}</div>
      <div class="odevs">${this._devicesHtml(v, true)}</div>${this._requestHtml(v.a.flow)}`;
  }

  // Heat this room can't take, and nobody chose yet where it goes (#509): opens that choice.
  _alertHtml(v) {
    if (!v.a.excess_alert) return "";
    const text = tr("Excess heat of {room}: choose where it goes", { room: v.label });
    return `<button class="xalert" id="alert-${esc(v.entity.replace(/\W/g, "-"))}" data-act="excess" title="${esc(text)}" aria-label="${esc(text)}"><ha-icon icon="mdi:exclamation-thick"></ha-icon></button>`;
  }

  // Coming from the alert on the other card: the room that has it into view, once.
  _showAlert() {
    if (window.location.hash !== "#excess") return;
    const id = [...this._views.keys()].find((k) => this._views.get(k).a.excess_alert);
    if (!id) return;
    window.history.replaceState(window.history.state, "", window.location.pathname + window.location.search);
    this._tiles.get(id).scrollIntoView?.({ block: "center" });
  }

  // With Flow from the integration: the water temperature this room asks for.
  _requestHtml(f) {
    if (!f) return "";
    const n = num(f.request) > 0 ? `${Math.round(num(f.request))}°` : "—";
    const text = f.sets_the_flow ? tr("{n} · sets the flow", { n }) : n;
    return `<div class="oreq"><span>${esc(tr("Flow request"))}</span><b class="${f.sets_the_flow ? "sets" : ""}">${esc(text)}</b></div>`;
  }

  _devicesHtml(v, tile = false) {
    const { sensor, trvs, windows, pump } = v.devs;
    // Sensors open their history in the room window; a pump is a switch the integration runs, so it doesn't
    const row = (icon, d, value, warn) =>
      `<div class="odev"${d === pump ? "" : ` data-e="${esc(d.id)}"`}><ha-icon icon="${esc(icon)}"></ha-icon><span class="n">${esc(d.name)}${this._batteryHtml(d)}</span><span class="v${d.gone || warn ? " warn" : ""}">${d.gone ? esc(tr("unavailable")) : esc(value)}</span></div>`;
    const out = tile && repeatsReading(sensor, v.a.current_temperature) ? [] : [this._sensorHtml(sensor, trvs, row)];
    trvs.forEach((t) => out.push(this._trvHtml(t)));
    windows.forEach((x) =>
      out.push(
        row(x.on ? "mdi:window-open-variant" : "mdi:window-closed-variant", x, x.on ? tr("open") : tr("closed"), x.on),
      ),
    );
    if (pump) out.push(row("mdi:pump", pump, pump.on ? tr("running") : tr("off")));
    return out.join("");
  }

  _sensorHtml(sensor, trvs, row) {
    if (sensor) return row("mdi:thermometer", sensor, sensor.temp === null ? "–" : signed(sensor.temp));
    const text = trvs.length ? tr("No room sensor: uses the TRV reading") : tr("No room sensor");
    return `<div class="odev miss"><ha-icon icon="mdi:thermometer-off"></ha-icon><span class="n">${esc(text)}</span></div>`;
  }

  _batteryHtml(d) {
    if (d.battery === null) return "";
    return `<span class="low">${esc(d.battery > 0 ? tr("battery {n}%", { n: Math.round(d.battery) }) : tr("battery low"))}</span>`;
  }

  // A radiator valve: its own reading, and how far it is open (or only open or closed).
  _trvHtml(t) {
    const temp = t.temp === null ? "" : `<span>${fmt(t.temp)}°</span>`;
    const bar = `<span class="ovalve"><div style="width:${fmt(Math.max(0, Math.min(100, t.pct ?? 0)), 0)}%"></div></span><span>${esc(t.pct ?? 0)}%</span>`;
    const word = t.open === null ? "" : `<span>${esc(t.open ? tr("open") : tr("closed"))}</span>`;
    const parts = t.gone ? [`<span>${esc(tr("unavailable"))}</span>`] : [temp, t.pct === null ? word : bar];
    return `<div class="odev"><ha-icon icon="mdi:radiator"></ha-icon><span class="n">${esc(t.name)}${this._batteryHtml(t)}</span><span class="v${t.gone ? " warn" : ""}">${parts.join("")}</span></div>`;
  }

  // ------------------------------------------------------------ room window
  _openRoom(entityId) {
    if (!this._views || !this._views.has(entityId)) return;
    this._openDialog("", (d) => d.classList.add("odetail"));
    this._detail = entityId;
    this._renderDetail();
    this._dlg.querySelector(".dclose").focus();
  }

  // Follows the live state while it is open.
  _renderDetail() {
    const v = this._detail && this._views.get(this._detail);
    if (!v || !this._dlg || !this._dlg.classList.contains("odetail")) return;
    this._put(this._dlg.querySelector(".dbox"), this._detailHtml(v, this._status));
  }

  _detailHtml(v, b) {
    const P = presetMap(v.a);
    const water = this._water();
    const steps = roomSteps(v, b, water, P).map(
      (s, i) =>
        `<div class="ostep${s.hot ? " hot" : ""}${s.dim ? " dim" : ""}"><small>${esc(i + 1)} · ${esc(s.label)}</small><b>${esc(s.value)}</b><p>${esc(s.why)}</p></div>`,
    );
    const btnHtml = (act, text, cls = "") =>
      `<button class="btn${esc(cls)}" id="act-${esc(act)}" data-act="${esc(act)}">${esc(text)}</button>`;
    const buttons = [
      editable(this._state(v.entity)) ? btnHtml("schedule", tr("Schedule")) : "",
      btnHtml("history", tr("History")),
      v.a.excess_alert ? btnHtml("excess", tr("Choose rooms"), " xpick") : "",
      this._isAdmin() ? btnHtml("edit", tr("Edit room"), " primary") : "",
    ];
    return `<div class="dhead"><div class="dtitle">${esc(v.label)}</div><span class="obadge k-${esc(v.kind)}">${esc(v.badge)}</span>
        <button class="dclose" id="act-close" data-act="close" aria-label="${esc(tr("Close"))}"><ha-icon icon="mdi:close"></ha-icon></button></div>
      <div class="ochain">${steps.join("")}</div>
      <div class="ocols">
        <div><h4>${esc(tr("What happens"))}</h4><div class="ostory">${esc(roomStory(v, b, water, P))}</div>${this._readinessHtml(v)}</div>
        <div><h4>${esc(tr("Devices"))}</h4><div class="odevs">${this._devicesHtml(v)}</div>
          <h4>${esc(tr("Settings"))}</h4><div class="odevs osets">${this._settingsHtml(v)}</div></div>
      </div>
      <div class="dbtns">${buttons.join("")}</div>`;
  }

  _settingsHtml(v) {
    const states = {
      active: tr("on"),
      suspended: tr("suspended"),
      off: tr("off"),
      none: tr("no schedule"),
      blocked: tr("can't be read"),
    };
    // A row that can be changed is a button; it does what the button below it does
    const row = (icon, label, value, act) => {
      const tag = act ? "button" : "div";
      const attrs = act ? ` id="set-${esc(act)}" data-act="${esc(act)}"` : "";
      const more = act ? `<ha-icon icon="mdi:chevron-right"></ha-icon>` : "";
      return `<${esc(tag)} class="odev${act ? " oset" : ""}"${[attrs].join("")}><ha-icon icon="${esc(icon)}"></ha-icon><span class="n">${esc(label)}</span><span class="v">${esc(value)}${[more].join("")}</span></${esc(tag)}>`;
    };
    const drives = v.a.drives_heat_source === false ? tr("no") : tr("yes");
    const sched = states[v.a.schedule_state];
    return [
      row("mdi:fire", tr("Drives the heat source"), drives, this._isAdmin() ? "edit" : ""),
      v.a.excess_alert === undefined
        ? ""
        : row("mdi:heat-wave", tr("Excess heat goes to"), this._excessSummary(v.a), "excess"),
      sched ? row("mdi:calendar-clock", tr("Schedule"), sched, editable(this._state(v.entity)) ? "schedule" : "") : "",
    ].join("");
  }

  // Heat pump readiness of this room, with the learning feature on (#288).
  _readinessHtml(v) {
    const id = this._ownEntity("learn_heat_pump_readiness");
    if (!id) return "";
    const ent = (this._hass.entities || {})[v.entity];
    const device = ent && (this._hass.devices || {})[ent.device_id];
    const lines = readinessLines(readinessOf(this._attrs(id), device, v.label));
    return `<h4>${esc(tr("Heat pump readiness"))}</h4><div class="ostory" data-e="${esc(id)}">${esc(lines.join(" "))}</div>`;
  }
}

// ------------------------------------------------------------------- editor
const EDITOR_FIELDS = [
  "title",
  "thermostats",
  "boiler",
  "hot_water",
  "flame",
  "modulation",
  "ch_enabled",
  "pressure",
  "fault",
  "water_flow",
  "colors",
];
const LAYOUT_LABEL = trMark("Layout");
const LAYOUT_NAMES = { auto: trMark("Automatic"), house: trMark("House"), tiles: trMark("Tiles") };
const EXTRA_FIELDS = [
  { name: "flow_temp", label: trMark("Flow water temperature"), domain: ["sensor"] },
  { name: "return_temp", label: trMark("Return water temperature"), domain: ["sensor"] },
  { name: "flow_setpoint", label: trMark("Flow asked"), domain: ["number", "sensor", "input_number"] },
  { name: "flow_limit", label: trMark("Flow limit"), domain: ["number", "sensor", "input_number"] },
  { name: "outdoor", label: trMark("Outdoor temperature"), domain: ["sensor", "weather"] },
].map(({ name, label, domain }) => ({ name, label, selector: { entity: { domain } } }));

export class CloudlessOverviewCardEditor extends HeatingControlCardEditor {
  _schema() {
    const shared = SCHEMA.filter((x) => EDITOR_FIELDS.includes(x.name) || !x.name);
    const options = Object.entries(LAYOUT_NAMES).map(([value, label]) => ({ value, label: tr(label) }));
    const layout = /** @type {any} */ ({
      name: "layout",
      label: LAYOUT_LABEL,
      selector: { select: { mode: "dropdown", options } },
    });
    // The boiler entities together, then the colours and limits
    const at = shared.findIndex((x) => x.name === "colors");
    return [shared[0], layout, ...shared.slice(1, at), ...EXTRA_FIELDS, ...shared.slice(at)].map((x) =>
      "title" in x && x.title ? { ...x, title: tr(x.title) } : x,
    );
  }
}
