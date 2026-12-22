import {
  BOILER_PERIODS,
  BOILER_REFRESH_MS,
  BOILER_SERIES,
  BOILER_WHEEL_ZOOM,
  CONDENSING_RETURN,
  ROOM_LANES,
  SHORT_BURN_MIN,
  SHORT_CYCLE_STARTS,
  boilerStats,
  clampView,
  dayTime,
  duration,
  histPoints,
  histSpans,
  linePath,
  spanMs,
  spansByValue,
  unionSpans,
} from "./boiler-model.js";
import { tr, trMark, trPlural } from "./i18n.js";
import { BOILER_FROM_INTEGRATION, DEFAULTS, INTEGRATION, esc, fmt, hhmm, num } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const BoilerMixin = {
  // Flow, return and flow setpoint the integration knows (the learning page, Flow from the integration),
  // for the options the card config leaves out; the card options still win (#343).
  _boilerFromIntegration() {
    if (!this._config || !this._hass) return;
    const ents = this._hass.entities || {};
    const winner = Object.keys(ents).find(
      (k) => ents[k].platform === INTEGRATION && ents[k].translation_key === "winner" && k.startsWith("sensor."),
    );
    const known = (winner && this._state(winner) && this._state(winner).attributes.boiler_entities) || {};
    BOILER_FROM_INTEGRATION.forEach((k) => {
      if (this._own[k] === undefined) this._config[k] = known[k] || DEFAULTS[k];
    });
  },

  // The boiler entities the Boiler view draws, that exist in Home Assistant (none: no Boiler view).
  _boilerEntities() {
    const c = this._config;
    if (!(num(c.history_hours) > 0)) return [];
    const keys = ["boiler", "flame", "hot_water", "flow_temp", "return_temp", "flow_setpoint", "modulation"];
    return [...new Set(keys.map((k) => c[k]).filter((id) => id && this._state(id)))];
  },

  // The floor heating pumps of the rooms (#443): the pump entity each room climate lists in its devices
  // attribute, that exists in Home Assistant.
  _pumpEntities() {
    const ids = this._rooms()
      .map((r) => {
        const s = this._state(r.entity);
        const d = s && s.attributes && s.attributes.devices;
        return d && d.pump;
      })
      .filter((id) => id && this._state(id));
    return [...new Set(ids)];
  },

  // The time any room's floor pump is on over [t0, t1] as merged spans in stats.pump; pts.pump says
  // whether there is any (the legend shows the item then).
  _addPumps(stats, pts, data, t0, t1) {
    const on = this._pumpEntities()
      .filter((id) => data[id])
      .map((id) => spansByValue(histSpans(histPoints(data[id]), t0, t1)).on || []);
    stats.pump = unionSpans(on);
    pts.pump = stats.pump.length ? [[0, "on"]] : [];
  },

  // Hours shown: the period picked in the view, else history_hours.
  _boilerHours() {
    return this._boilerPick || num(this._config.history_hours);
  },

  // The boiler entities over the period, from the recorder. Fetched when the view opens, when the period
  // changes and every few minutes while it stays open.
  async _fetchBoiler(ids) {
    const end = Date.now();
    const start = end - this._boilerHours() * 3600000;
    this._boilerAt = end;
    const ask = (entityIds, attributes) =>
      entityIds.length
        ? this._hass.callWS({
            type: "history/history_during_period",
            start_time: new Date(start).toISOString(),
            end_time: new Date(end).toISOString(),
            entity_ids: entityIds,
            minimal_response: !attributes,
            no_attributes: !attributes,
            significant_changes_only: false,
          })
        : Promise.resolve({});
    // The rooms with their attributes: the role (drives, calls for heat, heats along) is one.
    const rooms = this._rooms().map((r) => r.entity);
    try {
      const [res, roomRes] = await Promise.all([ask([...ids, ...this._pumpEntities()], false), ask(rooms, true)]);
      this._boilerHist = { start, end, data: res || {}, rooms: roomRes || {} };
    } catch (err) {
      this._boilerHist = { error: (err && err.message) || String(err) };
    }
    this._boilerKey = null;
    if (this._view === "boiler") this._renderBoiler();
  },

  _renderBoiler() {
    const ids = this._boilerEntities();
    const idsKey = JSON.stringify([ids, this._rooms().map((r) => r.entity), this._pumpEntities(), this._boilerHours()]);
    if (idsKey !== this._boilerIds || !this._boilerAt || Date.now() - this._boilerAt > BOILER_REFRESH_MS) {
      if (idsKey !== this._boilerIds) {
        this._boilerHist = null;
        this._boilerView = null;
      }
      this._boilerIds = idsKey;
      this._fetchBoiler(ids);
    }
    const key = JSON.stringify([
      idsKey,
      this._boilerHist && (this._boilerHist.end || this._boilerHist.error),
      this._boilerView,
    ]);
    if (key === this._boilerKey) return;
    this._boilerKey = key;
    const box = this._el.boilv;
    this._boilerHide = this._boilerHide || new Set();
    box.innerHTML = this._boilerPeriods() + this._boilerHtml();
    box
      .querySelectorAll("[data-e]:not(.bchart)")
      .forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
    this._bindBoilerCharts(box);
    box
      .querySelectorAll("[data-z]")
      .forEach((el) => el.addEventListener("click", () => this._boilerZoom(el.dataset.z)));
    box.querySelectorAll(".lg").forEach((el) =>
      el.addEventListener("click", () => {
        const k = el.dataset.k;
        if (this._boilerHide.has(k)) this._boilerHide.delete(k);
        else this._boilerHide.add(k);
        this._applyBoilerHide();
      }),
    );
    this._applyBoilerHide();
    box.querySelectorAll("[data-h]").forEach((el) =>
      el.addEventListener("click", () => {
        this._boilerPick = Number(el.dataset.h);
        this._boilerView = null;
        this._renderBoiler();
      }),
    );
  },

  _boilerPeriods() {
    const cur = this._boilerHours();
    const hours = [...new Set([...BOILER_PERIODS, num(this._config.history_hours)])].sort((a, b) => a - b);
    const name = (h) => (h % 24 === 0 && h > 24 ? tr("{n} days", { n: h / 24 }) : tr("{n} h", { n: h }));
    return `<div class="chips">${hours.map((h) => `<button class="chip${h === cur ? " on" : ""}" data-h="${esc(h)}">${name(h)}</button>`).join("")}</div>`;
  },

  _boilerHtml() {
    const h = this._boilerHist;
    if (!h) return `<div class="hint">${esc(tr("Loading…"))}</div>`;
    if (h.error)
      return `<div class="hint">${esc(tr("Couldn't load the boiler history: {error}", { error: h.error }))}</div>`;
    const c = this._config;
    const { start: p0, end: p1, data } = h;
    // Zoomed: everything below, the numbers too, is about the window shown.
    const [t0, t1] = this._boilerView || [p0, p1];
    const pts = {};
    const sp = {};
    ["boiler", "flame", "hot_water", "flow_temp", "return_temp", "flow_setpoint", "modulation"].forEach((k) => {
      pts[k] = c[k] && data[c[k]] ? histPoints(data[c[k]]) : [];
      sp[k] = histSpans(pts[k], t0, t1);
    });
    const stats = boilerStats(sp, t0, t1);
    this._addPumps(stats, pts, data, t0, t1);
    const lanes = this._roomLanes(h.rooms || {}, t0, t1);
    const temps = [pts.flow_temp, pts.return_temp, pts.flow_setpoint];
    const vals = temps
      .flat()
      .map(([, s]) => num(s))
      .filter((v) => v !== null && v > 0);
    const lo = vals.length ? Math.floor(Math.min(...vals) / 10) * 10 : 10;
    const hi = Math.max(vals.length ? Math.ceil(Math.max(...vals) / 10) * 10 : 60, lo + 20);
    const parts = [
      this._boilerZoomBar(t0, t1, p1),
      this._boilerFacts(stats, pts, lanes),
      this._chart(
        [
          ["set", pts.flow_setpoint],
          ["flow", pts.flow_temp],
          ["ret", pts.return_temp],
        ],
        t0,
        t1,
        lo,
        hi,
        "°",
        this._boilerBands(stats, t0, t1) + this._condLine(lo, hi, pts.return_temp.length),
        c.flow_temp || c.flame || c.boiler,
      ),
    ];
    if (pts.modulation.length)
      parts.push(this._chart([["mod", pts.modulation]], t0, t1, 0, 100, "%", "", c.modulation, true));
    parts.push(this._roomLanesHtml(lanes, t0, t1));
    parts.push(this._boilerTicks(t0, t1, p1));
    parts.push(this._boilerLegend(pts, lanes.length > 0));
    return parts.join("");
  },

  // Time axis: hours, or day and hour over more than a day; "now" at the end when it reaches now.
  _boilerTicks(t0, t1, p1) {
    const at = (t) => {
      const iso = new Date(t).toISOString();
      return t1 - t0 > 86400000 ? dayTime(iso) : hhmm(iso);
    };
    return `<div class="ticks"><span>${at(t0)}</span><span>${at(t0 + (t1 - t0) / 2)}</span><span>${esc(t1 >= p1 ? tr("now") : at(t1))}</span></div>`;
  },

  // Zoomed: the window shown, pan left and right, zoom out, back to the whole period. Else how to zoom.
  _boilerZoomBar(t0, t1, p1) {
    if (!this._boilerView)
      return `<div class="hint">${esc(tr("Drag across the chart to zoom in, or ctrl + scroll."))}</div>`;
    const at = (t) => (p1 - t0 > 86400000 ? dayTime(new Date(t).toISOString()) : hhmm(new Date(t).toISOString()));
    const btn = (z, icon, label) =>
      `<button class="zb" data-z="${esc(z)}" title="${esc(label)}" aria-label="${esc(label)}"><ha-icon icon="${esc(icon)}"></ha-icon></button>`;
    return `<div class="bzoom"><span>${esc(at(t0))} – ${esc(t1 >= p1 ? tr("now") : at(t1))}</span>${btn("left", "mdi:chevron-left", tr("Earlier"))}${btn("right", "mdi:chevron-right", tr("Later"))}${btn("out", "mdi:magnify-minus-outline", tr("Zoom out"))}${btn("reset", "mdi:arrow-expand-horizontal", tr("Whole period"))}</div>`;
  },

  // Zoom and pan over the fetched period; no new fetch, the numbers follow the window.
  _boilerZoom(z) {
    const h = this._boilerHist;
    const [a, b] = this._boilerView || [h.start, h.end];
    const w = b - a;
    const moves = {
      left: [a - w / 2, b - w / 2],
      right: [a + w / 2, b + w / 2],
      out: [a - w / 2, b + w / 2],
    };
    this._setBoilerView(z === "reset" ? null : moves[z]);
  },

  _setBoilerView(win) {
    const h = this._boilerHist;
    this._boilerView = win && clampView(win[0], win[1], h.start, h.end);
    this._boilerKey = null;
    this._renderBoiler();
  },

  // On a chart: drag across to zoom to that stretch (a short tap opens the entity), ctrl + scroll zooms
  // around the pointer.
  _bindBoilerCharts(box) {
    const h = this._boilerHist;
    if (!h || !h.end) return;
    const [t0, t1] = this._boilerView || [h.start, h.end];
    const timeAt = (el, x) => {
      const r = el.getBoundingClientRect();
      return t0 + (r.width ? Math.min(1, Math.max(0, (x - r.left) / r.width)) : 0) * (t1 - t0);
    };
    box.querySelectorAll(".bchart").forEach((el) => {
      let start = null;
      const sel = document.createElement("div");
      sel.className = "bsel";
      el.addEventListener("pointerdown", (ev) => {
        start = ev.clientX;
        if (el.setPointerCapture && ev.pointerId !== undefined) el.setPointerCapture(ev.pointerId);
      });
      el.addEventListener("pointermove", (ev) => {
        if (start === null) return;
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
        if (Math.abs(ev.clientX - x0) < 8) this._moreInfo(el.dataset.e);
        else this._setBoilerView([timeAt(el, Math.min(x0, ev.clientX)), timeAt(el, Math.max(x0, ev.clientX))]);
      });
      el.addEventListener("pointercancel", () => {
        start = null;
        sel.remove();
      });
      el.addEventListener("wheel", (ev) => {
        if (!ev.ctrlKey && !ev.metaKey) return;
        ev.preventDefault();
        const at = timeAt(el, ev.clientX);
        const f = ev.deltaY > 0 ? BOILER_WHEEL_ZOOM : 1 / BOILER_WHEEL_ZOOM;
        this._setBoilerView([at - (at - t0) * f, at + (t1 - at) * f]);
      });
    });
  },

  // The numbers that say how the boiler runs: burner time and starts (short cycling), the time it
  // condenses, and the spread between flow and return.
  _boilerFacts(st, pts, lanes) {
    const flame = pts.flame.length > 0;
    const rooms = this._roomFacts(lanes);
    if (!flame && !pts.boiler.length)
      return `<div class="lsec"><div class="hint">${esc(tr("No burner history in the recorder."))}</div>${rooms}</div>`;
    return `<div class="lsec">${this._burnFact(st, flame)}${this._condFact(st)}${this._spreadFact(st)}${rooms}</div>`;
  },

  // Per room, over the period: its role as merged spans, from the room climate's role attribute.
  _roomLanes(data, t0, t1) {
    return this._rooms()
      .map((r) => {
        const pts = histPoints(data[r.entity], (p) => (p.a && p.a.role) || "");
        return { entity: r.entity, label: r.label, roles: spansByValue(histSpans(pts, t0, t1)) };
      })
      .filter((l) => ROOM_LANES.some(([role]) => l.roles[role]));
  },

  // Who the boiler ran for: the time each room drove it, and the time rooms heated along.
  _roomFacts(lanes) {
    const list = (role) =>
      lanes
        .map((l) => [l, spanMs(l.roles[role])])
        .filter(([, ms]) => ms >= 60000)
        .sort((x, y) => y[1] - x[1])
        .map(([l, ms]) => `${l.label} ${duration(ms)}`)
        .join(", ");
    const drove = list("winner");
    const along = list("passenger");
    if (!drove && !along) return "";
    const first = lanes[0].entity;
    return this._learnLine(
      first,
      "mdi:home-thermometer",
      drove ? tr("Drove the boiler: {rooms}", { rooms: drove }) : tr("No room drove the boiler"),
      along ? tr("Heated along: {rooms}", { rooms: along }) : "",
    );
  },

  // A lane per room under the chart: driving the boiler, calling for heat, heating along.
  _roomLanesHtml(lanes, t0, t1) {
    if (!lanes.length) return "";
    const pct = (t) => ((t - t0) / (t1 - t0)) * 100;
    const rows = lanes.map((l) => {
      const bars = ROOM_LANES.flatMap(([role]) =>
        (l.roles[role] || []).map(
          ([a, b]) =>
            `<i class="${esc(role)}" data-s="${esc(role)}" style="left:${pct(a).toFixed(2)}%;width:${(pct(b) - pct(a)).toFixed(2)}%"></i>`,
        ),
      ).join("");
      return `<div class="rlane" role="button" data-e="${esc(l.entity)}">${bars}<span>${esc(l.label)}</span></div>`;
    });
    return `<div class="rlanes">${rows.join("")}</div>`;
  },

  _burnFact(st, flame) {
    const c = this._config;
    const avg = st.starts ? st.burnMs / st.starts / 60000 : null;
    const sub = avg === null ? "" : tr("On average {n} min a burn", { n: fmt(avg, 0) });
    const short = st.starts >= SHORT_CYCLE_STARTS && avg !== null && avg < SHORT_BURN_MIN;
    return this._learnLine(
      flame ? c.flame : c.boiler,
      short ? "mdi:alert" : "mdi:fire",
      `${flame ? tr("Burner on") : tr("Central heating on")} ${duration(st.burnMs)} · ${trPlural(st.starts, "{n} start", "{n} starts")}`,
      short ? tr("{sub}: short cycling. A lower flow limit can help.", { sub }) : sub,
    );
  },

  _condFact(st) {
    if (!st.retMs) return "";
    const share = Math.round((st.condMs / st.retMs) * 100);
    return this._learnLine(
      this._config.return_temp,
      "mdi:water-thermometer",
      tr("Condensing {share} % of the heating time", { share }),
      share < 100
        ? tr("Return below {temp}°: cooler water saves gas", { temp: CONDENSING_RETURN })
        : tr("Return below {temp}°", { temp: CONDENSING_RETURN }),
    );
  },

  _spreadFact(st) {
    if (!st.dtMs) return "";
    const dt = st.dtSum / st.dtMs;
    return this._learnLine(
      this._config.flow_temp,
      "mdi:thermometer-lines",
      tr("Flow {n}° above return while heating", { n: fmt(dt) }),
      dt < 5 ? tr("A small spread: the water flows fast or the radiators take little heat") : "",
    );
  },

  // Behind the lines: demand (central heating active) shaded, and along the bottom the flame,
  // amber while it fires for hot water.
  _boilerBands(st, t0, t1) {
    const pct = (t) => ((t - t0) / (t1 - t0)) * 100;
    const bars = (cls, spans) =>
      spans.map(
        ([a, b]) =>
          `<i class="${esc(cls)}" data-s="${esc(cls)}" style="left:${pct(a).toFixed(2)}%;width:${(pct(b) - pct(a)).toFixed(2)}%"></i>`,
      );
    return [
      ...bars("dem", st.dem),
      ...bars("fire", st.burn),
      ...bars("dhw", st.dhw),
      ...bars("pump", st.pump || []),
    ].join("");
  },

  // The condensing limit as a dotted line, when it falls inside the scale.
  _condLine(lo, hi, hasReturn) {
    if (!hasReturn || CONDENSING_RETURN <= lo || CONDENSING_RETURN >= hi) return "";
    return `<b class="cond" data-s="cond" style="top:${(((hi - CONDENSING_RETURN) / (hi - lo)) * 100).toFixed(2)}%"></b>`;
  },

  _chart(series, t0, t1, lo, hi, unit, bands, entity, small = false) {
    const H = 100;
    const paths = series
      .filter(([, p]) => p.length)
      .map(
        ([cls, p]) =>
          `<path class="${esc(cls)}" data-s="${esc(cls)}" d="${linePath(p, t0, t1, lo, hi, H, cls === "set")}"></path>`,
      )
      .join("");
    const mid = Math.round((lo + hi) / 2);
    return `<div class="blane"${small ? ` data-s="${esc(series[0][0])}"` : ""}><div class="baxis"><span>${esc(hi)}${esc(unit)}</span><span>${esc(mid)}${esc(unit)}</span><span>${esc(lo)}${esc(unit)}</span></div><div class="bchart${small ? " small" : ""}" role="button" data-e="${esc(entity || "")}">${bands}<svg viewBox="0 0 100 ${esc(H)}" preserveAspectRatio="none">${paths}</svg></div></div>`;
  },

  // The legend, each item a toggle: one tap hides or shows that line, band or room role.
  _boilerLegend(pts, rooms) {
    const rows = [
      ["flow", trMark("Flow"), "flow_temp"],
      ["ret", trMark("Return"), "return_temp"],
      ["set", trMark("Flow asked"), "flow_setpoint"],
      ["fire", trMark("Flame"), pts.flame.length ? "flame" : "boiler"],
      ["dhw", trMark("Hot water"), "hot_water"],
      ["dem", trMark("Demand"), "boiler"],
      ["pump", trMark("Floor pump"), "pump"],
      ["mod", trMark("Modulation"), "modulation"],
      ["cond", "", "return_temp"],
    ]
      .filter(([, , k]) => pts[k].length)
      .concat(rooms ? ROOM_LANES.map(([role, text]) => [role, text]) : []);
    const hide = this._boilerHide;
    const items = rows.map(
      ([k, text]) =>
        `<button class="lg${hide.has(k) ? " off" : ""}" data-k="${esc(k)}" aria-pressed="${!hide.has(k)}"><i class="${esc(k)}"></i>${esc(k === "cond" ? tr("Condensing below {temp}°", { temp: CONDENSING_RETURN }) : tr(text))}</button>`,
    );
    return `<div class="blegend">${items.join("")}</div>`;
  },

  _applyBoilerHide() {
    const box = this._el.boilv;
    BOILER_SERIES.forEach((k) => box.classList.toggle(`off-${k}`, this._boilerHide.has(k)));
    box.querySelectorAll(".lg").forEach((el) => {
      const off = this._boilerHide.has(el.dataset.k);
      el.classList.toggle("off", off);
      el.setAttribute("aria-pressed", String(!off));
    });
  },
};
