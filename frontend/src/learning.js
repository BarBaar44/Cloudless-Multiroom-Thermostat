import { dayTime, isTopUp } from "./boiler-model.js";
import { tr, trPlural } from "./i18n.js";
import {
  HISTORY_DAYS,
  HISTORY_ROWS,
  INTEGRATION,
  LEARN_FEATURES,
  LEARN_KEYS,
  esc,
  fmt,
  hhmm,
  num,
  skipDetail,
} from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const LearningMixin = {
  _learningEntities() {
    const ents = this._hass.entities || {};
    const out = {};
    Object.keys(ents).forEach((k) => {
      const key = ents[k].platform === INTEGRATION && LEARN_KEYS[ents[k].translation_key];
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

  // The warm-ups of the last days, through get_learning_history. Fetched again after every learning
  // event and every change of the warm-up sensor, so a finished warm-up shows up.
  async _fetchHistory(L) {
    const data = { kind: "warm_ups", days: HISTORY_DAYS };
    const entry = this._entryOf(L.progress);
    if (entry) data.config_entry_id = entry;
    try {
      const res = await this._hass.callWS({
        type: "call_service",
        domain: INTEGRATION,
        service: "get_learning_history",
        service_data: data,
        return_response: true,
      });
      this._history = { records: (res && res.response && res.response.records) || [] };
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
      this._history,
    ]);
    if (key === this._learnKey) return;
    this._learnKey = key;
    const box = this._el.learnv;
    box.innerHTML = `
      <div class="lsec"><h4>${esc(tr("Now"))}</h4>${this._learnNow(L)}</div>
      <div class="lsec"><h4>${esc(tr("Progress"))}</h4>${this._learnProgress(L)}</div>
      <div class="lsec"><h4>${esc(tr("Warm-ups, last {n} days", { n: HISTORY_DAYS }))}</h4>${this._learnHistory()}</div>
      ${this._learnModels(L)}`;
    box.querySelectorAll("[data-e]").forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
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

  _learnProgress(L) {
    const pr = this._state(L.progress);
    const a = pr ? pr.attributes : {};
    return LEARN_FEATURES.filter(([k]) => a[k])
      .map(([k, name]) => {
        const f = a[k];
        return `<div class="litem${f.proven ? " proven" : ""}" role="button" data-e="${esc(L.progress)}"><ha-icon icon="${f.proven ? "mdi:check-circle" : "mdi:progress-clock"}"></ha-icon><span>${esc(tr(name))} · ${esc(f.proven ? tr("proven") : tr("learning"))}${f.text ? `<small>${esc(f.text)}</small>` : ""}</span></div>`;
      })
      .join("");
  },

  _learnHistory() {
    const h = this._history;
    if (!h) return `<div class="hint">${esc(tr("Loading…"))}</div>`;
    if (h.error) return `<div class="hint">${esc(tr("Couldn't load the warm-ups: {error}", { error: h.error }))}</div>`;
    if (!h.records.length) return `<div class="hint">${esc(tr("No warm-ups recorded yet."))}</div>`;
    const recs = h.records;
    const topUps = recs.filter(isTopUp).length;
    const used = recs.filter((r) => r.valid && !isTopUp(r)).length;
    const head = `<div class="dsub">${esc(`${trPlural(recs.length - topUps, "{n} warm-up", "{n} warm-ups")} (${tr("{n} used for the advice", { n: used })}), ${trPlural(topUps, "{n} top-up", "{n} top-ups")}`)}</div>`;
    const rows = recs
      .slice(-HISTORY_ROWS)
      .reverse()
      .map((r) => {
        const kind = isTopUp(r) ? tr("Top-up") : tr("Warm-up");
        let detail;
        if (!r.valid) detail = skipDetail(r.invalid_reasons || []);
        else {
          const over = num(r.overshoot);
          let text = tr("{from}° to {to}° in {min} min", {
            from: fmt(r.start_temp),
            to: fmt(r.target),
            min: r.rise_min,
          });
          if (over !== null) text += ` · ${tr("overshoot")} ${over >= 0 ? "+" : ""}${fmt(over)}°`;
          detail = `<small>${esc(text)}</small>`;
        }
        return `<div class="wrow${r.valid ? "" : " skip"}"><b>${esc(dayTime(r.start))}</b><span>${esc(r.area || "")} · ${esc(kind)}${detail}</span></div>`;
      })
      .join("");
    return head + rows;
  },

  _learnModels(L) {
    const lines = [
      ["heatup", "mdi:chart-bell-curve-cumulative", "text"],
      ["hold", "mdi:chart-timeline-variant", "text"],
      ["curve", "mdi:chart-line", "text"],
      ["minpower", "mdi:fire-circle", "text"],
    ]
      .map(([k, icon, attr]) => {
        const s = this._state(L[k]);
        const text = s && s.attributes[attr];
        return text ? this._learnLine(L[k], icon, String(text).replace(/^- /, "")) : "";
      })
      .join("");
    return lines ? `<div class="lsec"><h4>${esc(tr("What it learned"))}</h4>${lines}</div>` : "";
  },
};
