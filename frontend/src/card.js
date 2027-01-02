/*
 * Cloudless Thermostat Card
 * One Lovelace card for every room of Cloudless Multiroom Thermostat and the
 * boiler behind them. Ships with the integration, which serves this file and
 * registers it as a dashboard resource:
 * https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat
 *
 * Header: the room the boiler is heating for (the winner), its current and
 * target temperature, what the boiler is doing, schedule and pressure notes.
 * Rows: one per room climate, each with room temperature, target with - and
 * +, Heat/Off, and its role (heating, heating along, waiting, reached, off,
 * paused).
 *
 * What it reads from that backend:
 *  - The room climates of the Cloudless Multiroom Thermostat integration:
 *    the single source of truth per room, the card only ever writes here.
 *    Their attributes say which room is the winner (is_winner), each room's
 *    role (role: winner, passenger, calls_for_heat, waiting, reached,
 *    paused, off), why a room is paused (paused_reason: window, away,
 *    manual) and why it has its target (decision: reason, params). A waiting room is below target but does not drive the heat
 *    source: it only heats along while another room drives, so it is never
 *    shown as demand.
 *  - binary_sensor.main_thermostat_central_heating_active / ..._domestic_hot_
 *    water_active: the mode the boiler is in. CH active alone does not mean
 *    the burner fires: it can just be pumping water that is already warm.
 *  - binary_sensor.diyless_thermostat_flame_on: whether the burner fires.
 *    Heating = CH active + flame, Pumping = CH active without flame.
 *    Without a flame entity, CH active counts as heating.
 *  - sensor.thermostat_relative_modulation_level: burner load while it fires.
 *  - When the boiler entity is unavailable or unknown the ESPHome thermostat
 *    is offline: the header says so instead of guessing "idle". The rows keep
 *    working, the virtual thermostats live in HA itself.
 *  - switch.main_thermostat_central_heating_enabled: owned by the Heating
 *    Schedule. The card reports it, never touches it.
 *  - sensor.thermostat_water_pressure_in_ch_circuit: low and high pressure
 *    warnings (the safety valve opens at 3 bar).
 *  - water_flow (optional, e.g. sensor.watermeterkit_water_meter_kit_current_
 *    usage): L/min, 0 when no water flows. Shown only while it is above 0.
 *    "Hot water at 6.2 L/min" during a hot water run, else "Cold water at
 *    4.0 L/min". With no winning room it replaces the status line, else it
 *    is a small line under the room's temperatures.
 *  - binary_sensor.main_thermostat_fault_indication: OpenTherm fault flag.
 *    When on, the whole card turns red and a banner says so first. OpenTherm
 *    sends only this one bit, not the code on the boiler display, so the
 *    card does not try to interpret it.
 *
 * Boiler view (#317): the boiler entities above plus flow_temp, return_temp and flow_setpoint over
 *  history_hours, from the recorder (history/history_during_period), with each room's role over the same
 *  period from the room climates' history. Read only.
 *
 * Schedules (the integration runs them; the card shows and edits):
 *  - Each row gets a schedule line and a today strip from the room's
 *    attributes schedule_state, schedule (the week), next_change, override,
 *    sun_assist and presets (names and colours). A room without a schedule is
 *    hatched, holds the temperature without schedule and offers only Make
 *    schedule and Scheduling off.
 *  - Tapping the target opens "Keep this until" (next schedule change, 1 hour,
 *    3 hours, until I change it, keep when everyone is away): set_override.
 *    The - and + buttons set the target until the next schedule change.
 *  - Header pills: Schedule / Suspended (suspend_schedules, resume_schedules)
 *    and Guest mode (the integration's guest switch, set_guest_mode).
 *
 * Setpoint taps are batched per room: the new target shows at once and one
 * climate.set_temperature goes out 0.8 s after the last tap.
 *
 * Originally https://github.com/BarBaar44/Heating-Control-Card  (MIT)
 */

import { BoilerMixin } from "./boiler.js";
import { idleHeadline, idleSub, isBad, isOffState, isOnState } from "./boiler-model.js";
import { DialogsMixin } from "./dialogs.js";
import { LearningMixin } from "./learning.js";
import { PresetsMixin } from "./presets.js";
import { waterKind } from "./room-model.js";
import { RowsMixin } from "./rows.js";
import { ScheduleDragMixin } from "./schedule-drag.js";
import { ScheduleEditorMixin } from "./schedule-editor.js";
import { ScheduleListMixin } from "./schedule-list.js";
import { ShadowMixin } from "./shadow.js";
import { setLanguage, tr, trPlural } from "./i18n.js";
import { STYLE } from "./style.js";
import { TodayMixin } from "./today.js";
import { BAD, COLORS, DEFAULTS, INTEGRATION, ROLES, TABS, cssColor, esc, fmt, num } from "./util.js";

export class HeatingControlCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._rows = new Map(); // entity_id -> { el, refs, pending, timer, clear }
    this._rowKey = "";
  }

  static getConfigElement() {
    return document.createElement("heating-control-card-editor");
  }

  static getStubConfig() {
    return {};
  }

  setConfig(config) {
    const c = { ...DEFAULTS, ...(config || {}) };
    // Keys of the old YAML setup (without the integration) do nothing anymore.
    const old = ["climate", "name", "paused", "heating_area"].filter((k) => c[k] !== undefined);
    if (old.length)
      console.warn(
        `heating-control-card: ${old.join(", ")} belonged to the YAML setup and are ignored. The card shows the rooms of Cloudless Multiroom Thermostat.`,
      );
    if (c.thermostats && !Array.isArray(c.thermostats)) throw new Error("thermostats must be a list");
    if (c.colors != null && (typeof c.colors !== "object" || Array.isArray(c.colors)))
      throw new Error("colors must be a map, e.g. hot_water: orange");
    this._config = c;
    this._own = { ...config };
    this._applyColors(c.colors || {});
    this._rebuild();
    if (this._hass) this._update();
  }

  // The card's own HTML again: rows, views and their caches start over.
  _rebuild() {
    this._rows.forEach((r) => {
      clearTimeout(r.timer);
      clearTimeout(r.clear);
    });
    this._rows.clear();
    this._rowKey = "";
    this._learnKey = this._histKey = this._shadowKey = this._boilerKey = this._weekKey = this._todayKey = null;
    this._build();
  }

  set hass(hass) {
    this._hass = hass;
    // Another language: the static texts and every cached view are built again.
    if (setLanguage(hass && hass.language) && this._config) {
      const view = this._view;
      this._rebuild();
      this._view = view;
    }
    this._boilerFromIntegration();
    this._update();
  }

  // Inline custom properties on the host beat the :host defaults.
  _applyColors(colors) {
    Object.keys(colors).forEach((k) => {
      if (!COLORS[k])
        console.warn(`heating-control-card: unknown colors key "${k}". Known: ${Object.keys(COLORS).join(", ")}`);
    });
    Object.entries(COLORS).forEach(([k, [v]]) => {
      const val = cssColor(colors[k]);
      if (val) this.style.setProperty(v, val);
      else this.style.removeProperty(v);
    });
  }

  getCardSize() {
    return 2 + this._rooms().length;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  // Another page of Home Assistant, without reloading it.
  _goto(path) {
    this._closeDialog();
    window.history.pushState(null, "", path);
    const ev = new Event("location-changed", { bubbles: true, composed: true });
    ev.detail = { replace: false };
    window.dispatchEvent(ev);
  }

  // The button to the overview, while the integration's menu item is there.
  _houseLink() {
    this._el.house.hidden = !(this._hass.panels && this._hass.panels["cloudless-overview"]);
  }

  _build() {
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div id="fault"><ha-icon icon="mdi:alert-octagon"></ha-icon><div>${esc(tr("Boiler fault"))}<small>${esc(tr("The boiler reports a fault. Check its display; heating may not work."))}</small></div></div>
        <div class="head">
          <button class="icon" id="icon" title="${esc(tr("Boiler"))}"><ha-icon id="flame" icon="mdi:fire-off"></ha-icon><span id="drip"></span></button>
          <div class="htext" id="htext">
            <div class="title" id="title"></div>
            <div class="winner" id="winner"></div>
            <div class="sub" id="sub"></div>
            <div class="flowline" id="flowline"><ha-icon id="drop" icon="mdi:water"></ha-icon><span id="flowText"></span></div>
          </div>
          <button class="mode" id="hmode"><ha-icon id="hmicon" icon="mdi:radiator-off"></ha-icon></button>
          <button class="gohouse" id="house" title="${esc(tr("Open the overview"))}" aria-label="${esc(tr("Open the overview"))}" hidden><ha-icon icon="mdi:home-thermometer-outline"></ha-icon></button>
        </div>
        <div class="pills" id="pills">
          <button class="pill" id="spill"><ha-icon icon="mdi:clock-outline"></ha-icon><span id="spillText">${esc(tr("Schedule"))}</span></button>
          <button class="pill" id="gpill"><ha-icon icon="mdi:account-plus-outline"></ha-icon><span id="gpillText">${esc(tr("Guest mode"))}</span></button>
        </div>
        <div class="note shadown" id="shadown" role="button"><ha-icon icon="mdi:eye-outline"></ha-icon><span id="shadownText"></span></div>
        <div class="note" id="nosched"><ha-icon icon="mdi:alert"></ha-icon><span id="noschedText"></span></div>
        <div class="note" id="sched"><ha-icon icon="mdi:calendar-clock"></ha-icon><span>${esc(tr("Central heating switch is off"))}</span></div>
        <div class="note" id="warn"><ha-icon icon="mdi:alert"></ha-icon><span id="warnText"></span></div>
        <div class="tabs" id="tabs" role="tablist">
          ${TABS.map(([v, name]) => `<button role="tab" class="tab${v === "rooms" ? " on" : ""}" data-v="${esc(v)}">${esc(tr(name))}</button>`).join("")}
        </div>
        <div class="rooms" id="rooms"></div>
        <div class="todayv" id="todayv"></div>
        <div class="weekv" id="weekv"></div>
        <div class="shadowv" id="shadowv"></div>
        <div class="learnv" id="learnv"></div>
        <div class="boilv" id="boilv"></div>
      </ha-card>`;
    const $ = (id) => this.shadowRoot.getElementById(id);
    this._el = {
      card: this.shadowRoot.querySelector("ha-card"),
      title: $("title"),
      winner: $("winner"),
      sub: $("sub"),
      flame: $("flame"),
      hmode: $("hmode"),
      house: $("house"),
      hmicon: $("hmicon"),
      flowline: $("flowline"),
      flowText: $("flowText"),
      sched: $("sched"),
      warn: $("warn"),
      warnText: $("warnText"),
      rooms: $("rooms"),
      pills: $("pills"),
      spill: $("spill"),
      spillText: $("spillText"),
      gpill: $("gpill"),
      gpillText: $("gpillText"),
      nosched: $("nosched"),
      noschedText: $("noschedText"),
      tabs: $("tabs"),
      weekv: $("weekv"),
      todayv: $("todayv"),
      learnv: $("learnv"),
      boilv: $("boilv"),
      shadowv: $("shadowv"),
      shadown: $("shadown"),
      shadownText: $("shadownText"),
    };
    this._view = "rooms";
    this.shadowRoot.querySelectorAll(".tab").forEach((t) =>
      t.addEventListener("click", () => {
        this._view = t.dataset.v;
        this._update();
      }),
    );
    this._bindHead($);
  }

  // Taps on the header, pills and notes.
  _bindHead($) {
    $("spill").addEventListener("click", () => this._suspendTap());
    $("gpill").addEventListener("click", () => this._guestDialog());
    $("nosched").addEventListener("click", () => this._noSchedDialog());
    $("shadown").addEventListener("click", () => {
      this._view = "shadow";
      this._update();
    });
    $("icon").addEventListener("click", () => this._moreInfo(this._iconTarget));
    $("htext").addEventListener("click", () =>
      this._moreInfo(this._flowHead ? this._config.water_flow : this._winnerEntity),
    );
    $("fault").addEventListener("click", () => this._moreInfo(this._config.fault));
    $("house").addEventListener("click", () => this._goto("/cloudless-overview"));
    $("hmode").addEventListener("click", () => this._single && this._modeTap(this._single));
    $("flowline").addEventListener("click", (ev) => {
      ev.stopPropagation();
      this._moreInfo(this._config.water_flow);
    });
    $("sched").addEventListener("click", () => this._moreInfo(this._config.ch_enabled));
    $("warn").addEventListener("click", () => this._moreInfo(this._config.pressure));
  }

  _state(id) {
    return id && this._hass ? this._hass.states[id] : undefined;
  }

  _on(id) {
    const s = this._state(id);
    return !!s && s.state === "on";
  }

  // Why a room is held off: "window", "away", "manual" or null.
  _pauseReason(room) {
    const s = this._state(room.entity);
    const reason = s && s.attributes.paused_reason;
    return reason ? String(reason) : null;
  }

  // The integration's role for a room, or null (unknown value, or a climate
  // listed by hand that is not an integration room): then the card works the
  // role out itself.
  _roleOf(room) {
    const s = this._state(room.entity);
    const role = s && s.attributes.role;
    return ROLES.includes(role) ? role : null;
  }

  // A room climate of the Cloudless Multiroom Thermostat integration.
  _isIntegration(entityId) {
    const ent = this._hass.entities && this._hass.entities[entityId];
    return !!ent && ent.platform === INTEGRATION;
  }

  // The heating system's config entry, from the device of one of its entities (null: not known).
  _entryOf(entityId) {
    const ent = (this._hass.entities || {})[entityId];
    const dev = ent && ent.device_id && this._hass.devices && this._hass.devices[ent.device_id];
    const entries = (dev && dev.config_entries) || [];
    return entries.length === 1 ? entries[0] : null;
  }

  // The one heating system the card speaks for (#576): that of the first room listed in `thermostats`,
  // else the one set up first (entry ids sort by creation time). Null: not known.
  _system() {
    const of = (id) => (this._isIntegration(id) ? this._entryOf(id) : null);
    const listed = ((this._config && this._config.thermostats) || [])
      .map((t) => of(typeof t === "string" ? t : t.entity))
      .find(Boolean);
    if (listed) return listed;
    const all = Object.keys(this._hass.entities || {})
      .filter((id) => id.startsWith("climate.") && this._state(id))
      .map(of)
      .filter(Boolean);
    return all.sort()[0] || null;
  }

  // False only for an integration entity of another heating system than the card's.
  _inSystem(entityId, system = this._system()) {
    const entry = system && this._isIntegration(entityId) ? this._entryOf(entityId) : null;
    return !entry || entry === system;
  }

  _systemRooms(rooms) {
    const system = this._system();
    return rooms.filter((r) => this._inSystem(r.entity, system));
  }

  // An entity of the card's heating system by its translation key, or null.
  _ownEntity(key) {
    const ents = this._hass.entities || {};
    const system = this._system();
    const id = Object.keys(ents).find(
      (k) => ents[k].platform === INTEGRATION && ents[k].translation_key === key && this._inSystem(k, system),
    );
    return id && this._state(id) ? id : null;
  }

  // Service data naming the card's heating system, for the services that act on a whole system.
  _systemData(data = {}) {
    const system = this._system();
    return system ? { ...data, config_entry_id: system } : data;
  }

  // Configured rooms, else every room of the card's heating system sorted by name.
  _rooms() {
    const c = this._config;
    if (!c || !this._hass) return [];
    let list;
    if (c.thermostats) {
      list = c.thermostats.map((t) => (typeof t === "string" ? { entity: t } : { ...t })).filter((t) => t.entity);
    } else {
      list = Object.keys(this._hass.states)
        .filter((id) => id.startsWith("climate.") && this._isIntegration(id))
        .map((entity) => ({ entity }));
      list = this._systemRooms(list);
    }
    list.forEach((t) => {
      const s = this._state(t.entity);
      // Named after the room itself (the climate's name), unless set here.
      t.label = t.name || (s && s.attributes.friendly_name) || t.entity;
    });
    if (!c.thermostats) list.sort((a, b) => a.label.localeCompare(b.label));
    return list;
  }

  // The header speaks for the whole house: it reads every room of the
  // card's heating system, also the ones a `thermostats` list leaves
  // out, so a card that shows only the living room still says the boiler is
  // heating for the bedroom. The rows stay the listed rooms.
  _houseRooms(rooms) {
    if (!this._config.thermostats) return rooms;
    const listed = new Set(rooms.map((r) => r.entity));
    const extra = Object.keys(this._hass.states)
      .filter((id) => id.startsWith("climate.") && !listed.has(id) && this._isIntegration(id))
      .map((entity) => {
        const s = this._state(entity);
        const label = (s && s.attributes.friendly_name) || entity;
        return { entity, label };
      });
    return rooms.concat(this._systemRooms(extra));
  }

  // The rooms say themselves which one wins (is_winner).
  _winnerInfo(rooms) {
    const win = rooms.find((r) => {
      const s = this._state(r.entity);
      return s && s.attributes.is_winner === true;
    });
    if (!win) return { area: null, entity: null };
    const a = this._state(win.entity).attributes;
    return {
      area: win.label,
      entity: win.entity,
      target: num(a.effective_target ?? a.temperature),
      curr: num(a.current_temperature),
    };
  }

  _update() {
    if (!this._el || !this._hass) return;
    const rooms = this._rooms();
    const house = this._systemRooms(this._houseRooms(rooms));
    const b = this._boilerStatus();
    const w = this._winnerInfo(house);
    this._winnerEntity = w.entity;
    this._houseLink();
    const h = this._houseStatus(house, b.chDisabled);

    // The default title follows the language; a title set in the card configuration stays as typed.
    this._el.title.textContent =
      this._own.title === undefined ? tr(this._config.title || "") : this._config.title || "";
    this._headline(b, h, w);
    const flowing = this._flowStatus(b, w);
    const icon = this._headerIcon(b, flowing);
    this._el.flame.setAttribute("icon", icon);
    const coldIcon = icon === "mdi:water-pump";
    this._iconTarget = this._iconTargetFor(b, coldIcon);

    const scheduled = this._updatePills(house);
    this._updateViews(house, scheduled);
    this._updateNoSchedule(scheduled);
    this._updateWarnings(b, h.chOff);
    this._updateCardClasses(b, coldIcon);
    this._updateRooms(rooms, b);
  }

  // Boiler state from the configured entities.
  _boilerStatus() {
    const c = this._config;
    const x = this._burner();
    return {
      ...x,
      // On a combi a hot water run wins: the flame is then for the tap.
      heating: x.chActive && x.firing && !x.dhw,
      pumping: x.chActive && !x.firing && !x.dhw,
      mod: this._modulation(x.firing),
      chDisabled: isOffState(this._state(c.ch_enabled)),
      ...this._pressure(),
      fault: !x.offline && this._on(c.fault),
    };
  }

  _burner() {
    const c = this._config;
    const boilerState = this._state(c.boiler);
    const flameState = this._state(c.flame);
    const offline = isBad(boilerState) || isBad(flameState);
    const chActive = !offline && isOnState(boilerState);
    const dhw = !offline && this._on(c.hot_water);
    // Burner firing: the flame entity when there is one, else CH active.
    const firing = !offline && (flameState ? isOnState(flameState) : chActive || dhw);
    return { offline, chActive, dhw, firing, flameState };
  }

  _modulation(firing) {
    const modState = this._state(this._config.modulation);
    return firing && modState ? num(modState.state) : null;
  }

  // CH pressure and whether it is outside the configured range.
  _pressure() {
    const c = this._config;
    const pState = this._state(c.pressure);
    const p = pState ? parseFloat(pState.state) : NaN;
    return {
      p,
      lowP: !isNaN(p) && p < Number(c.pressure_min),
      highP: !isNaN(p) && c.pressure_max != null && p > Number(c.pressure_max),
    };
  }

  // What the rooms of the house ask for.
  _houseStatus(house, chDisabled) {
    const inHeat = house.filter((r) => {
      const s = this._state(r.entity);
      return s && s.state !== "off" && !BAD.includes(s.state);
    });
    const anyHeat = inHeat.length > 0;
    // Every room in heat held off by the integration (window, away, manual)
    const allPaused = anyHeat && inHeat.every((r) => this._pauseReason(r));
    // The integration turns the central heating enable switch off itself while
    // no room that drives the heat source is heating (all paused, or only rooms
    // that heat along). Only a switch that is off while such a room is heating
    // was turned off by something else, so only then say so.
    const drives = (r) => {
      const a = this._attrs(r.entity);
      return !(a.drives_heat_source === false || a.role === "waiting");
    };
    return {
      anyHeat,
      allPaused,
      awayAll: allPaused && inHeat.every((r) => this._pauseReason(r) === "away"),
      chOff: chDisabled && inHeat.some((r) => !this._pauseReason(r) && drives(r)),
      // Integration roles: a calling room asks for the heat source, a waiting
      // room does not (it only heats along), so only the first counts as demand.
      calling: inHeat.filter((r) => this._roleOf(r) === "calls_for_heat"),
      waiting: inHeat.filter((r) => this._roleOf(r) === "waiting"),
      unread: house.filter((r) => this._isUnread(r)),
    };
  }

  // Without a temperature, also when off; a held off room says why it is held instead.
  _isUnread(room) {
    const s = this._state(room.entity);
    if (!s || BAD.includes(s.state) || num(s.attributes.current_temperature) !== null) return false;
    return s.state === "off" || !this._pauseReason(room);
  }

  // A room's attributes, {} when it has no state.
  _attrs(entityId) {
    const s = this._state(entityId);
    return s ? s.attributes : {};
  }

  // What the boiler is doing, for the status line.
  _activity(b) {
    const modText = b.mod !== null ? ` · ${Math.round(b.mod)}%` : "";
    if (b.offline) return tr("thermostat offline");
    if (b.heating) return `${tr("boiler heating")}${modText}`;
    if (b.pumping) return tr("boiler pumping");
    if (b.dhw) return `${tr("boiler on for hot water")}${b.firing ? modText : ""}`;
    return tr("boiler idle");
  }

  // The header's two lines: who calls for heat and what the boiler does.
  _headline(b, h, w) {
    const e = this._el;
    const activity = this._activity(b);
    if (b.fault) {
      e.winner.textContent = tr("Boiler fault");
      e.sub.textContent = w.area ? tr("Heating for {room} may not work", { room: w.area }) : tr("Heating may not work");
    } else if (b.offline) {
      e.winner.textContent = tr("Thermostat offline");
      e.sub.textContent = w.area
        ? tr("{room} calls for heat · boiler status unknown", { room: w.area })
        : tr("Boiler status unknown");
    } else if (w.area) {
      e.winner.textContent = w.area;
      const temps = w.curr !== null && w.target !== null ? `${fmt(w.curr)}° → ${fmt(w.target)}°` : "";
      e.sub.textContent = [temps, activity].filter(Boolean).join(" · ");
    } else {
      // No winner: nothing is set to heat, every room is at target, or a room has no reading.
      e.winner.textContent = idleHeadline(b, h);
      e.sub.textContent = idleSub(h, activity);
    }
  }

  // Water flow: nothing at 0, unavailable or without the option. Returns whether water flows.
  _flowStatus(b, w) {
    const e = this._el;
    const flowState = this._state(this._config.water_flow);
    const flow = flowState ? num(flowState.state) : null;
    const flowing = flow !== null && flow > 0;
    // Hot during a hot water run, else cold; offline we cannot tell. With no
    // winning room (and no offline or fault text) the flow takes the status
    // line, else it is a small line under the temperatures.
    const flowText = flowing ? tr("{kind} at {flow} L/min", { kind: waterKind(b), flow: flow.toFixed(1) }) : "";
    // The flow takes the status line only when nothing else says something there
    this._flowHead = flowing && !(b.offline || b.fault || w.area);
    if (this._flowHead) e.winner.textContent = flowText;
    this._flowLine(flowing && !this._flowHead, b.dhw, flowText);
    return flowing;
  }

  // The small flow line under the temperatures.
  _flowLine(show, hot, text) {
    const e = this._el;
    e.flowline.classList.toggle("show", show);
    e.flowline.classList.toggle("hot", show && hot);
    e.flowText.textContent = show ? text : "";
  }

  _headerIcon(b, flowing) {
    const icons = [
      [b.offline, "mdi:lan-disconnect"],
      [b.fault, "mdi:alert-octagon"],
      [b.lowP || b.highP, "mdi:fire-alert"],
      [b.heating, "mdi:fire"],
      [b.pumping, "mdi:pump"],
      [b.dhw, "mdi:shower-head"],
      [flowing, "mdi:water-pump"],
    ];
    const hit = icons.find(([when]) => when);
    return hit ? hit[1] : "mdi:fire-off";
  }

  // The entity the header icon opens.
  _iconTargetFor(b, coldIcon) {
    const c = this._config;
    if (b.offline) return c.boiler;
    if (b.fault) return c.fault;
    if (b.dhw) return c.hot_water;
    if (coldIcon) return c.water_flow;
    return c.flame && b.flameState ? c.flame : c.boiler;
  }

  // Schedule and guest pills. Returns the rooms with a schedule state.
  _updatePills(house) {
    const e = this._el;
    const scheduled = house.filter((r) => this._attrs(r.entity).schedule_state !== undefined);
    const suspended = scheduled.some((r) => this._attrs(r.entity).schedules_suspended === true);
    e.spill.style.display = scheduled.length ? "" : "none";
    e.spill.classList.toggle("susp", suspended);
    e.spill.querySelector("ha-icon").setAttribute("icon", suspended ? "mdi:pause" : "mdi:clock-outline");
    e.spillText.textContent = suspended ? tr("Suspended") : tr("Schedule");
    e.spill.setAttribute(
      "aria-label",
      suspended ? tr("Schedules suspended, tap to resume") : tr("Schedules on, tap to suspend"),
    );
    this._guest = this._guestEntity();
    const gs = this._state(this._guest);
    e.gpill.style.display = gs ? "" : "none";
    const guestOn = !!gs && gs.state === "on";
    e.gpill.classList.toggle("on", guestOn);
    e.gpillText.textContent = this._guestText(gs, guestOn);
    e.pills.style.display = scheduled.length || gs ? "" : "none";
    return scheduled;
  }

  _guestText(gs, guestOn) {
    if (!guestOn) return tr("Guest mode");
    return gs.attributes.until
      ? tr("Guest · until {time}", { time: this._when(gs.attributes.until) })
      : tr("Guest · on");
  }

  // Views: Rooms, Week and Today once a room has schedules, Learning with the learning features on.
  _updateViews(house, scheduled) {
    const e = this._el;
    const learn = this._learningEntities();
    const shadow = this._shadowEntity();
    this._updateShadowNote(shadow);
    const shown = {
      rooms: true,
      shadow: !!shadow,
      today: !!scheduled.length,
      week: !!scheduled.length,
      learning: !!learn.progress,
      boiler: this._boilerEntities().length > 0,
    };
    e.tabs.style.display = shown.shadow || shown.today || shown.learning || shown.boiler ? "" : "none";
    if (!shown[this._view]) this._view = "rooms";
    this.shadowRoot.querySelectorAll(".tab").forEach((t) => {
      t.style.display = shown[t.dataset.v] ? "" : "none";
      t.classList.toggle("on", t.dataset.v === this._view);
      t.setAttribute("aria-selected", t.dataset.v === this._view ? "true" : "false");
    });
    const boxes = {
      rooms: e.rooms,
      shadow: e.shadowv,
      today: e.todayv,
      week: e.weekv,
      learning: e.learnv,
      boiler: e.boilv,
    };
    Object.entries(boxes).forEach(([v, box]) => (box.style.display = this._view === v ? "" : "none"));
    const renders = {
      shadow: () => this._renderShadow(shadow),
      learning: () => this._renderLearning(learn),
      boiler: () => this._renderBoiler(),
      week: () => this._renderWeek(scheduled),
      today: () =>
        this._renderToday(
          house.filter((r) => this._state(r.entity) && this._state(r.entity).attributes.schedule_state !== undefined),
        ),
    };
    if (renders[this._view]) renders[this._view]();
  }

  _updateNoSchedule(scheduled) {
    const e = this._el;
    const none = scheduled.filter((r) => this._state(r.entity).attributes.schedule_state === "none");
    e.nosched.classList.toggle("show", none.length > 0);
    e.noschedText.textContent = none.length
      ? trPlural(
          none.length,
          "1 room without a schedule · holds {temp}°",
          "{n} rooms without a schedule · holds {temp}°",
          { temp: fmt(num(this._state(none[0].entity).attributes.temperature) ?? 15, 0) },
        )
      : "";
  }

  _updateWarnings(b, chOff) {
    const e = this._el;
    const c = this._config;
    e.sched.classList.toggle("show", chOff);
    e.warn.classList.toggle("show", b.lowP || b.highP);
    e.warnText.textContent = b.lowP
      ? tr("Low CH pressure: {p} bar (min {min})", { p: fmt(b.p), min: fmt(c.pressure_min) })
      : b.highP
        ? tr("High CH pressure: {p} bar (max {max})", { p: fmt(b.p), max: fmt(c.pressure_max) })
        : "";
  }

  _updateCardClasses(b, coldIcon) {
    const cls = this._el.card.classList;
    cls.toggle("burning", b.heating);
    cls.toggle("dhw", b.dhw);
    cls.toggle("pumping", b.pumping);
    cls.toggle("alert", b.lowP || b.highP);
    cls.toggle("offline", b.offline);
    cls.toggle("fault", b.fault);
    cls.toggle("flowhead", this._flowHead);
    cls.toggle("coldwater", coldIcon);
  }
}

// The class's methods live in one module per part of the card (#374). Copied like class
// methods: not enumerable.
for (const part of [
  RowsMixin,
  ShadowMixin,
  LearningMixin,
  BoilerMixin,
  TodayMixin,
  PresetsMixin,
  ScheduleEditorMixin,
  ScheduleDragMixin,
  ScheduleListMixin,
  DialogsMixin,
]) {
  for (const [key, value] of Object.entries(part)) {
    Object.defineProperty(HeatingControlCard.prototype, key, { value, writable: true, configurable: true });
  }
}
