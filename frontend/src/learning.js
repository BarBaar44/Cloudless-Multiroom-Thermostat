import { dayTime } from "./boiler-model.js";
import { dateLocale, tr, trPlural } from "./i18n.js";
import {
  BAND_LABELS,
  INDEX_MIN_ZOOM,
  barState,
  MODEL_DAYS,
  NIGHTS_PROVEN,
  NIGHT_DAYS,
  NIGHT_TARGET,
  OUTDOOR_BANDS,
  OUTDOOR_MIN_ZOOM,
  STEADY_BAND,
  curvePoints,
  holdTable,
  modelLines,
  nightErrors,
  nightStats,
  niceMax,
  outdoorScale,
  overshootBars,
  sinceChange,
  warmUpPoints,
} from "./learning-model.js";
import {
  HISTORY_DAYS,
  HOLD_BLOCKS,
  INTEGRATION,
  LEARN_FEATURES,
  LEARN_KEYS,
  PALETTE,
  esc,
  fmt,
  hhmm,
  mainSkip,
  num,
  skipText,
  ownIds,
  wall,
} from "./util.js";
import { bindDragZoom, clampRange, zoomBarHtml, zoomStep } from "./zoom.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const LearningMixin = {
  _learningEntities() {
    const ents = this._hass.entities || {};
    const out = {};
    ownIds(ents).forEach((k) => {
      const key = LEARN_KEYS[ents[k].translation_key];
      if (key && k.startsWith(key === "events" ? "event." : "sensor.")) out[key] = k;
    });
    return out;
  },

  // The heating system's config entry, from the device of one of its entities (null: ask for the only one).
  _entryOf(entityId) {
    const ent = (this._hass.entities || {})[entityId];
    const dev = ent && ent.device_id && this._hass.devices && this._hass.devices[ent.device_id];
    const entries = (dev && dev.config_entries) || [];
    return entries.length === 1 ? entries[0] : null;
  },

  // The records behind the graphs, through get_learning_history: the warm-ups of the last days (without
  // them there is nothing to show), and the heat-up model, nights and heating curve over longer. Fetched
  // again after every learning event and every change of the warm-up sensor, so a finished warm-up shows up.
  async _fetchHistory(L) {
    const entry = this._entryOf(L.progress);
    const ask = async (kind, days) => {
      const data = { kind, days };
      if (entry) data.config_entry_id = entry;
      const res = await this._hass.callWS({
        type: "call_service",
        domain: INTEGRATION,
        service: "get_learning_history",
        service_data: data,
        return_response: true,
      });
      return (res && res.response && res.response.records) || [];
    };
    // A model that can't be read leaves its graph empty; only the warm-ups are needed
    const soft = (kind, days) => ask(kind, days).catch(() => []);
    try {
      const [records, heatUp, nights, curve] = await Promise.all([
        ask("warm_ups", Math.max(HISTORY_DAYS, MODEL_DAYS)),
        soft("heat_up", MODEL_DAYS),
        soft("nights", NIGHT_DAYS),
        soft("heating_curve", MODEL_DAYS),
      ]);
      this._history = { records, heatUp, nights, curve };
    } catch (err) {
      this._history = { error: (err && err.message) || String(err) };
    }
    this._learnKey = null;
    if (this._view === "learning") this._renderLearning(this._learningEntities());
  },

  _renderLearning(L) {
    const S = (k) => this._state(L[k]);
    const histKey = JSON.stringify([S("events") && S("events").state, S("warm_up") && S("warm_up").state]);
    if (histKey !== this._histKey) {
      this._histKey = histKey;
      this._fetchHistory(L);
    }
    const key = JSON.stringify([
      Object.keys(LEARN_KEYS).map((t) => {
        const s = S(LEARN_KEYS[t]);
        return s ? [s.state, s.attributes] : null;
      }),
    ]);
    // The history by identity: comparing all of it on every state change is slow
    if (key === this._learnKey && this._history === this._learnShown) return;
    this._learnKey = key;
    this._learnShown = this._history;
    const box = this._el.learnv;
    this._learnDetail = {};
    this._learnRanges = {};
    this._learnZoom = this._learnZoom || {};
    box.innerHTML = `
      <div class="lsec"><h4>${esc(tr("Now"))}</h4>${this._learnNow(L)}</div>
      <div class="lsec"><h4>${esc(tr("Progress to proven"))}</h4>${this._learnProgress(L)}</div>
      ${this._learnGraphsHtml()}
      ${this._learnModels(L)}`;
    box.querySelectorAll("[data-e]").forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
    this._bindLearnZoom(box);
    // A dot or bar: its details under the graph
    box.querySelectorAll("[data-g]").forEach((el) =>
      el.addEventListener("click", () => {
        const out = box.querySelector(`.ldetail[data-g="${el.dataset.g}"]`);
        if (out) out.textContent = this._learnDetail[el.dataset.g][Number(el.dataset.i)] || "";
      }),
    );
  },

  _learnLine(entityId, icon, main, sub) {
    return `<div class="litem" role="button" data-e="${esc(entityId)}"><ha-icon icon="${esc(icon)}"></ha-icon><span>${esc(main)}${sub ? `<small>${esc(sub)}</small>` : ""}</span></div>`;
  },

  _learnNow(L) {
    const lines = [];
    const wu = this._state(L.warm_up);
    if (wu) {
      const a = wu.attributes;
      let text = tr("No warm-up right now");
      if (wu.state === "warming_up")
        text = tr("{room} warming up from {from}° to {to}° since {time}", {
          room: a.room,
          from: fmt(a.start_temperature),
          to: fmt(a.target),
          time: hhmm(a.start),
        });
      else if (wu.state === "watching") text = tr("{room} on target, watching the overshoot", { room: a.room });
      lines.push(this._learnLine(L.warm_up, "mdi:radiator", text));
    }
    const adv = this._state(L.advice);
    if (adv) {
      const check = adv.attributes.check;
      lines.push(
        this._learnLine(
          L.advice,
          "mdi:tune-variant",
          tr("PID advice: {advice}", { advice: adv.state }),
          check ? String(check) : "",
        ),
      );
    }
    const night = this._state(L.night);
    if (night) {
      const err = num(night.attributes.last_error);
      const sub =
        err === null
          ? ""
          : err >= 0
            ? tr("Last night ended {n}° above the prediction", { n: fmt(Math.abs(err)) })
            : tr("Last night ended {n}° below the prediction", { n: fmt(Math.abs(err)) });
      const main = /^\d\d:\d\d$/.test(night.state)
        ? tr("Night model: start the morning warm-up at {time}", { time: night.state })
        : tr("Night model: {state}", { state: night.state });
      lines.push(this._learnLine(L.night, "mdi:weather-night", main, sub));
    }
    return lines.join("");
  },

  // Progress to proven: a bar per feature, the count from its text; tap for the text itself.
  _learnProgress(L) {
    const pr = this._state(L.progress);
    const a = pr ? pr.attributes : {};
    return LEARN_FEATURES.filter(([k]) => a[k])
      .map(([k, name]) => this._learnBar(L, k, name, a[k]))
      .join("");
  },

  _learnBar(L, k, name, f) {
    const { n, done, stalled } = barState(f);
    const value = f.proven ? tr("proven") : n ? `${n[0]}/${n[1]}` : tr("learning");
    const reason = k === "night" ? tr("Enough nights, not accurate enough yet") : tr("Enough data, not proven yet");
    const note = stalled ? `<em class="lnote">${esc(reason)}</em>` : "";
    return `<div class="lbar${f.proven ? " proven" : ""}${stalled ? " stalled" : ""}" role="button" data-e="${esc(L.progress)}" title="${esc(f.text || "")}"><span>${esc(tr(name))}</span><i class="trk"><b style="width:${done.toFixed(1)}%"></b></i><small>${esc(value)}</small>${note}</div>`;
  },

  // The graphs: each with a heading, the chart and a one-line caption.
  _learnGraphsHtml() {
    const h = this._history;
    if (!h) return `<div class="hint">${esc(tr("Loading…"))}</div>`;
    if (h.error) return `<div class="hint">${esc(tr("Couldn't load the warm-ups: {error}", { error: h.error }))}</div>`;
    if (!h.records.length) {
      this._learnZoom = {};
      return `<div class="hint">${esc(tr("No warm-ups recorded yet."))}</div>`;
    }
    return [
      `<div class="hint">${esc(tr("Drag across the chart to zoom in, or ctrl + scroll."))}</div>`,
      this._warmUpGraphHtml(h),
      this._overshootGraphHtml(h),
      this._nightGraphHtml(h),
      this._curveGraphHtml(h),
    ].join("");
  },

  _lsecHtml(title, right, body, caption, g) {
    return `<div class="lsec"><h4 class="lh"><span>${esc(title)}</span><em>${esc(right)}</em></h4>${body}<div class="dsub">${esc(caption)}</div>${g ? `<div class="dsub ldetail" data-g="${esc(g)}" aria-live="polite"></div>` : ""}</div>`;
  },

  // A plot: y axis left, the area with its parts, x ticks under it.
  // `rest`: percent of the width left empty at the right, so the last tick stands under the last dot.
  _lplotHtml(yLabels, area, ticks, rest = 0, g = "") {
    const axis = yLabels.map((t) => `<span>${esc(t)}</span>`).join("");
    const last = ticks.length - 1;
    const spans = ticks
      .map(
        (t, i) =>
          `<span${i === last && i > 0 && rest ? ` style="margin-right:${rest.toFixed(2)}%"` : ""}>${esc(t)}</span>`,
      )
      .join("");
    return `<div class="blane"><div class="baxis">${axis}</div><div class="bchart lplot" data-zg="${esc(g)}">${area}</div></div><div class="ticks">${spans}</div>`;
  },

  // The window of graph `g` inside its whole range `full`, at least `min` wide (`whole`: whole numbers).
  // Remembers the range for the zoom bar, drag and buttons.
  _learnWin(g, full, min, whole) {
    const z = this._learnZoom[g];
    const win = (z && clampRange(z[0], z[1], full[0], full[1], min)) || null;
    this._learnRanges[g] = { full, min, whole, win };
    if (!win) delete this._learnZoom[g];
    return win || full;
  },

  // Zoomed: the window as text with pan, zoom out and reset buttons. `names`: the two pan buttons.
  _learnZoomBar(g, text, names) {
    const r = this._learnRanges[g];
    return r.win ? `<div data-zb="${esc(g)}">${zoomBarHtml(text, names, tr("Whole range"))}</div>` : "";
  },

  _setLearnZoom(g, win) {
    const r = this._learnRanges[g];
    if (win && r.whole) win = [Math.floor(win[0]), Math.ceil(win[1])];
    const z = win && clampRange(win[0], win[1], r.full[0], r.full[1], r.min);
    if (z) this._learnZoom[g] = z;
    else delete this._learnZoom[g];
    this._learnKey = null;
    this._renderLearning(this._learningEntities());
  },

  // Drag across a graph to zoom to that stretch, ctrl + scroll around the pointer, the bar's buttons.
  // A tap on a dot or bar still shows its details: the drag only takes over from 8 px.
  _bindLearnZoom(box) {
    box.querySelectorAll(".lplot[data-zg]").forEach((el) => {
      const g = el.dataset.zg;
      const r = this._learnRanges[g];
      if (!r) return;
      bindDragZoom(el, { span: () => r.win || r.full, onZoom: (win) => this._setLearnZoom(g, win) });
    });
    box.querySelectorAll("[data-zb] [data-z]").forEach((el) =>
      el.addEventListener("click", () => {
        const g = el.closest("[data-zb]").dataset.zb;
        const r = this._learnRanges[g];
        this._setLearnZoom(g, zoomStep(r.win, r.full, el.dataset.z));
      }),
    );
  },

  // Tick labels along an outdoor temperature axis: every 5° for the whole range, else five along the window.
  _outdoorTicks(x0, x1, zoomed) {
    const ticks = [];
    if (!zoomed) {
      for (let x = x0; x <= x1; x += 5) ticks.push(String(x));
      return ticks;
    }
    for (let i = 0; i < 5; i++) ticks.push(fmt(x0 + ((x1 - x0) * i) / 4, x1 - x0 < 8 ? 1 : 0));
    return ticks;
  },

  _shortDate(iso) {
    const d = wall(iso);
    return isNaN(d.getTime()) ? "" : d.toLocaleDateString(dateLocale(), { day: "numeric", month: "short" });
  },

  _warmUpGraphHtml(h) {
    const pts = warmUpPoints(h.records.filter((r) => Date.now() - new Date(r.start).getTime() < HISTORY_DAYS * 864e5));
    if (!pts.length)
      return `<div class="lsec"><h4>${esc(tr("Minutes to target vs outdoor °C"))}</h4><div class="hint">${esc(tr("No warm-ups with an outdoor temperature yet."))}</div></div>`;
    const full = outdoorScale(pts.map((p) => p.x));
    const [x0, x1] = this._learnWin("warm", full, OUTDOOR_MIN_ZOOM);
    const zoomed = x0 !== full[0] || x1 !== full[1];
    const y1 = niceMax(
      pts.map((p) => p.y),
      30,
      60,
    );
    const px = (x) => ((Math.min(x1, Math.max(x0, x)) - x0) / (x1 - x0)) * 100;
    const py = (y) => ((y1 - y) / y1) * 100;
    const rooms = [...new Set(pts.map((p) => p.r.area || ""))].sort();
    const color = (area) => PALETTE[rooms.indexOf(area) % PALETTE.length];
    const models = modelLines(h.heatUp);
    const bands = OUTDOOR_BANDS.filter(([, a, b]) => b > x0 && a < x1)
      .map(([k, a, b], i) => {
        const l = px(a === -Infinity ? x0 : a);
        const w = px(b === Infinity ? x1 : b) - l;
        return `<i class="band${i % 2 ? " alt" : ""}" style="left:${l.toFixed(2)}%;width:${w.toFixed(2)}%"><small>${esc(tr(BAND_LABELS[k]))}</small></i>`;
      })
      .join("");
    const lines = models
      .filter((m) => m.to > x0 && m.from < x1)
      .map(
        (m) =>
          `<path class="mdl" d="M${px(m.from).toFixed(2)} ${py(m.y).toFixed(2)}H${px(m.to).toFixed(2)}" vector-effect="non-scaling-stroke"></path>`,
      )
      .join("");
    this._learnDetail.warm = [];
    const dots = pts
      .map((p, i) => {
        const r = p.r;
        const when = dayTime(r.start);
        let text = `${when} · ${r.area || ""}: ${tr("{from}° to {to}° in {min} min", { from: fmt(r.start_temp), to: fmt(r.target), min: r.rise_min })}`;
        const over = num(r.overshoot);
        if (over !== null) text += ` · ${tr("overshoot")} ${over >= 0 ? "+" : ""}${fmt(over)}°`;
        text += ` · ${tr("{n}° outside", { n: fmt(p.x) })}`;
        if (!p.used) text += `. ${skipText(r.invalid_reasons || [])}`;
        this._learnDetail.warm.push(text);
        if (p.x < x0 || p.x > x1) return "";
        return `<button class="dot${p.used ? "" : " hollow"}" data-g="warm" data-i="${esc(i)}" style="left:${px(p.x).toFixed(2)}%;top:${py(p.y).toFixed(2)}%;--c:${esc(color(r.area || ""))}" aria-label="${esc(text)}"></button>`;
      })
      .join("");
    const area = `${bands}<svg viewBox="0 0 100 100" preserveAspectRatio="none">${lines}</svg>${dots}`;
    const ticks = this._outdoorTicks(x0, x1, zoomed);
    const legend = `<div class="blegend">${rooms.map((a) => `<span class="lg"><i class="dotkey" style="--c:${esc(color(a))}"></i>${esc(a)}</span>`).join("")}<span class="lg"><i class="dotkey hollow"></i>${esc(tr("Not used"))}</span>${models.length ? `<span class="lg"><i class="set"></i>${esc(tr("Model"))}</span>` : ""}</div>`;
    const bar = this._learnZoomBar("warm", `${fmt(x0, 1)}° – ${fmt(x1, 1)}°`, [tr("Colder"), tr("Warmer")]);
    const body = bar + this._lplotHtml([y1, Math.round(y1 / 2), 0], area, ticks, 0, "warm") + legend;
    // Hollow dots only say why on a tap: name the most common reason here
    const skipped = pts.filter((p) => !p.used).map((p) => mainSkip(p.r.invalid_reasons || []));
    const counts = {};
    skipped.forEach((x) => (counts[x] = (counts[x] || 0) + 1));
    const top = Object.keys(counts).sort((a, b) => counts[b] - counts[a])[0];
    const caption = [
      tr("Dashed line: what the model expects per outdoor band. Tap a dot for that warm-up."),
      top ? tr("{n} not used, mostly: {reason}.", { n: skipped.length, reason: top }) : "",
    ]
      .filter(Boolean)
      .join(" ");
    return this._lsecHtml(
      tr("Minutes to target vs outdoor °C"),
      tr("{n} days", { n: HISTORY_DAYS }),
      body,
      caption,
      "warm",
    );
  },

  _overshootGraphHtml(h) {
    const { bars, changes } = overshootBars(
      h.records.filter((r) => Date.now() - new Date(r.start).getTime() < HISTORY_DAYS * 864e5),
    );
    const rooms = [...new Set(bars.map((r) => r.area || ""))].sort();
    const title =
      rooms.length === 1 && rooms[0]
        ? tr("Overshoot per warm-up: {room}", { room: rooms[0] })
        : tr("Overshoot per warm-up");
    if (!bars.length)
      return `<div class="lsec"><h4>${esc(title)}</h4><div class="hint">${esc(tr("No warm-ups with an overshoot yet."))}</div></div>`;
    const vals = bars.map((r) => Number(r.overshoot));
    const hi = niceMax(vals, 0.2, 0.4);
    const lo = Math.min(-0.2, Math.floor(Math.min(...vals) / 0.2) * 0.2);
    const py = (v) => ((hi - v) / (hi - lo)) * 100;
    const [a, b] = this._learnWin("over", [0, bars.length], INDEX_MIN_ZOOM, true);
    const slot = 100 / (b - a);
    const color = (area) => PALETTE[rooms.indexOf(area) % PALETTE.length];
    this._learnDetail.over = [];
    const cols = bars
      .map((r, i) => {
        const v = Number(r.overshoot);
        const top = v >= 0 ? py(v) : py(0);
        const height = Math.abs(py(v) - py(0));
        const ki = num(r.params && r.params.ki);
        const text = `${dayTime(r.start)} · ${r.area || ""}: ${tr("overshoot")} ${v >= 0 ? "+" : ""}${fmt(v)}°${ki !== null ? ` · Ki ${fmt(ki, 2)}` : ""}`;
        this._learnDetail.over.push(text);
        if (i < a || i >= b) return "";
        return `<button class="obar" data-g="over" data-i="${esc(i)}" style="left:${((i - a) * slot + slot * 0.2).toFixed(2)}%;width:${(slot * 0.6).toFixed(2)}%;top:${top.toFixed(2)}%;height:${height.toFixed(2)}%;--c:${esc(color(r.area || ""))}" aria-label="${esc(text)}"></button>`;
      })
      .join("");
    const zero = `<b class="zero" style="top:${py(0).toFixed(2)}%"></b>`;
    const steady = `<i class="steady" style="top:${py(STEADY_BAND).toFixed(2)}%;height:${(Number(py(-STEADY_BAND)) - Number(py(STEADY_BAND))).toFixed(2)}%"><small>${esc(tr("steady ±{n}°", { n: STEADY_BAND }))}</small></i>`;
    const marks = changes
      .map((c, i) => {
        if (c.at < a || c.at > b) return "";
        const label =
          i === changes.length - 1 ? `<small>${esc(`${c.name} ${fmt(c.from, 2)} → ${fmt(c.to, 2)}`)}</small>` : "";
        return `<b class="mark" style="left:${((c.at - a) * slot).toFixed(2)}%">${label}</b>`;
      })
      .join("");
    const ticks = [this._shortDate(bars[a].start), this._shortDate(bars[b - 1].start)];
    const labels = [hi, (hi + lo) / 2, lo].map((v) => fmt(v));
    // Several rooms: a colour per room, as in the warm-up graph
    const legend =
      rooms.length > 1
        ? `<div class="blegend">${rooms.map((a) => `<span class="lg"><i class="dotkey" style="--c:${esc(color(a))}"></i>${esc(a)}</span>`).join("")}</div>`
        : "";
    const since = sinceChange(bars, changes);
    const c = changes[changes.length - 1];
    const caption = since
      ? tr("Since {name} {from} → {to}: {count}, average overshoot {avg}° (before: {before}°).", {
          name: c.name,
          from: fmt(c.from, 2),
          to: fmt(c.to, 2),
          count: trPlural(since.n, "{n} warm-up", "{n} warm-ups"),
          avg: fmt(since.avg),
          before: fmt(since.before),
        })
      : tr("Average overshoot {avg}° over {count}; steady is within ±{band}°.", {
          avg: fmt(vals.reduce((s, v) => s + v, 0) / vals.length),
          count: trPlural(bars.length, "{n} warm-up", "{n} warm-ups"),
          band: STEADY_BAND,
        });
    return this._lsecHtml(
      title,
      tr("PID check"),
      this._learnZoomBar("over", ticks.join(" – "), [tr("Older"), tr("Newer")]) +
        this._lplotHtml(labels, `${steady}${zero}${cols}${marks}`, ticks, 0, "over") +
        legend,
      caption,
      "over",
    );
  },

  _nightGraphHtml(h) {
    const nights = nightErrors(h.nights);
    const title = tr("Night model: forecast vs morning");
    if (!nights.length)
      return `<div class="lsec"><h4>${esc(title)}</h4><div class="hint">${esc(tr("No predicted nights yet."))}</div></div>`;
    const m = Math.max(
      0.6,
      Math.ceil(Math.max(...nights.map((n) => Math.abs(Number(n.prediction_error)))) / 0.3) * 0.3,
    );
    const py = (v) => ((m - v) / (2 * m)) * 100;
    const [a, b] = this._learnWin("night", [0, NIGHTS_PROVEN], INDEX_MIN_ZOOM, true);
    this._learnDetail.night = [];
    const dots = nights
      .map((n, i) => {
        const e = Number(n.prediction_error);
        const text = `${this._shortDate(n.start)}: ${e >= 0 ? tr("ended {n}° above the prediction", { n: fmt(Math.abs(e)) }) : tr("ended {n}° below the prediction", { n: fmt(Math.abs(e)) })}`;
        this._learnDetail.night.push(text);
        if (i < a || i >= b) return "";
        return `<button class="dot night" data-g="night" data-i="${esc(i)}" style="left:${(((i + 0.5 - a) / (b - a)) * 100).toFixed(2)}%;top:${py(e).toFixed(2)}%" aria-label="${esc(text)}"></button>`;
      })
      .join("");
    const band = `<i class="steady" style="top:${py(NIGHT_TARGET).toFixed(2)}%;height:${(Number(py(-NIGHT_TARGET)) - Number(py(NIGHT_TARGET))).toFixed(2)}%"></i><b class="zero" style="top:${py(0).toFixed(2)}%"></b>`;
    const rest =
      nights.length < b
        ? `<i class="tocome" style="left:${((Math.max(0, nights.length - a) / (b - a)) * 100).toFixed(2)}%"><small>${esc(tr("to come"))}</small></i>`
        : "";
    const st = nightStats(nights);
    const stats = tr("Average error {avg}°, {where} the {target}° target. Worst night {worst}°.", {
      avg: fmt(st.avg),
      where: Math.round(st.avg * 100) / 100 <= NIGHT_TARGET ? tr("inside") : tr("outside"),
      target: NIGHT_TARGET,
      worst: fmt(st.worst),
    });
    const caption = `${stats} ${tr("Above 0: ended warmer than predicted; below 0: colder.")}`;
    const shown = nights.slice(a, b);
    const dates = shown.map((n) => this._shortDate(n.start));
    const ticks = dates.length > 1 ? [dates[0], dates[dates.length - 1]] : dates;
    return this._lsecHtml(
      title,
      tr("{n} of {total} nights", { n: nights.length, total: NIGHTS_PROVEN }),
      this._learnZoomBar("night", ticks.length ? ticks.join(" – ") : `${a + 1} – ${b}`, [tr("Older"), tr("Newer")]) +
        this._lplotHtml(
          [m, 0, -m].map((v) => fmt(v)),
          `${band}${rest}${dots}`,
          ticks,
          shown.length ? (1 - (Math.min(nights.length, b) - a - 0.5) / (b - a)) * 100 : 0,
          "night",
        ),
      caption,
      "night",
    );
  },

  _curveGraphHtml(h) {
    const { pts, line } = curvePoints(h.curve, h.records);
    const title = tr("Heating curve: flow °C");
    if (pts.length < 2)
      return `<div class="lsec"><h4>${esc(title)}</h4><div class="hint">${esc(tr("Not enough measurements of the flow yet."))}</div></div>`;
    const full = outdoorScale(pts.map((p) => p.x));
    const [x0, x1] = this._learnWin("curve", full, OUTDOOR_MIN_ZOOM);
    const zoomed = x0 !== full[0] || x1 !== full[1];
    const xs = pts.map((p) => p.x);
    const from = Math.min(...xs);
    const to = Math.max(...xs);
    const ys = pts.map((p) => p.y).concat(line ? [line.at(from), line.at(to)] : []);
    const y0 = Math.floor(Math.min(...ys) / 10) * 10;
    const y1 = Math.max(Math.ceil(Math.max(...ys) / 10) * 10, y0 + 20);
    const px = (x) => ((x - x0) / (x1 - x0)) * 100;
    const py = (y) => ((y1 - y) / (y1 - y0)) * 100;
    this._learnDetail.curve = [];
    const dots = pts
      .map((p, i) => {
        const text = `${this._shortDate(p.r.start)}: ${tr("flow {n}° at {out}° outside", { n: fmt(p.y), out: fmt(p.x) })}`;
        this._learnDetail.curve.push(text);
        if (p.x < x0 || p.x > x1) return "";
        return `<button class="dot curve" data-g="curve" data-i="${esc(i)}" style="left:${px(p.x).toFixed(2)}%;top:${py(p.y).toFixed(2)}%" aria-label="${esc(text)}"></button>`;
      })
      .join("");
    // The fitted line, cut to the window
    const f0 = Math.max(from, x0);
    const f1 = Math.min(to, x1);
    const fit =
      line && f0 < f1
        ? `<svg viewBox="0 0 100 100" preserveAspectRatio="none"><path class="fit" d="M${px(f0).toFixed(2)} ${py(line.at(f0)).toFixed(2)}L${px(f1).toFixed(2)} ${py(line.at(f1)).toFixed(2)}" vector-effect="non-scaling-stroke"></path></svg>`
        : "";
    const ticks = this._outdoorTicks(x0, x1, zoomed);
    let caption = tr("Not enough measurements for a line yet.");
    if (line) {
      const at = Math.min(to, Math.max(from, 5));
      caption = tr("Estimated flow temperature the room holds at {out}° outside: about {n}°.", {
        out: fmt(at, 0),
        n: fmt(line.at(at), 0),
      });
    }
    return this._lsecHtml(
      title,
      tr("{n} measurements", { n: pts.length }),
      this._learnZoomBar("curve", `${fmt(x0, 1)}° – ${fmt(x1, 1)}°`, [tr("Colder"), tr("Warmer")]) +
        this._lplotHtml([y1, Math.round((y0 + y1) / 2), y0], `${dots}${fit}`, ticks, 0, "curve"),
      caption,
      "curve",
    );
  },

  // The coast after top-ups (the room keeps rising once the burner is off), a small table per room.
  _holdTables(entityId, table) {
    const head = `<span></span><span>${esc(tr("Coast"))}</span><span>${esc(tr("Top-ups"))}</span><span>${esc(tr("Predicted within"))}</span>`;
    return table
      .map((r) => {
        const rows = r.rows
          .map(
            (x) =>
              `<span>${esc(tr(x.label))}</span><span>${x.coast === null ? "" : esc(`${fmt(x.coast, 2)}°`)}</span><span>${esc(x.n)}</span><span>${x.within === null ? "" : esc(`${fmt(x.within, 2)}°`)}</span>`,
          )
          .join("");
        const title = `${r.room}, ${trPlural(r.topUps, "{n} top-up", "{n} top-ups")}`;
        return `<div class="lhold" role="button" data-e="${esc(entityId)}"><b>${esc(title)}</b><div class="ltable">${head}${rows}</div></div>`;
      })
      .join("");
  },

  // What the other models learned, as one line each: the hold profile and the boiler's minimum power.
  _learnModels(L) {
    const hs = this._state(L.hold);
    const table = holdTable(hs && hs.attributes.rooms, HOLD_BLOCKS);
    // The coast per room as a table; without the rooms attribute (an older integration) the sensor's text
    const hold = table.length ? this._holdTables(L.hold, table) : "";
    const lines = [
      ...(table.length ? [] : [["hold", "mdi:chart-timeline-variant", "text"]]),
      ["minpower", "mdi:fire-circle", "text"],
    ]
      .map(([k, icon, attr]) => {
        const s = this._state(L[k]);
        const text = s && s.attributes[attr];
        return text ? this._learnLine(L[k], icon, String(text).replace(/^- /, "")) : "";
      })
      .join("");
    return hold || lines ? `<div class="lsec"><h4>${esc(tr("What it learned"))}</h4>${hold}${lines}</div>` : "";
  },
};
