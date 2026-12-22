import { dateLocale, tr, trMark, trPlural } from "./i18n.js";
import { INTEGRATION, SHADOW_FLAGS, esc, fmt, hhmm, num, pad } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const ShadowMixin = {
  // ------------------------------------------------------- learning view
  // The integration's learning entities by LEARN_KEYS name (none without the learning features).
  // The Shadow report sensor: only there in shadow mode (#282).
  _shadowEntity() {
    const ents = this._hass.entities || {};
    return (
      Object.keys(ents).find(
        (k) => ents[k].platform === INTEGRATION && ents[k].translation_key === "shadow_report" && this._state(k),
      ) || null
    );
  },

  _updateShadowNote(entityId) {
    const s = entityId && this._state(entityId);
    const e = this._el;
    e.shadown.classList.toggle("show", !!s);
    e.shadownText.textContent = s
      ? tr("Shadow mode, day {day} of your trial: nothing is controlled. Tap for the report.", { day: s.state })
      : "";
  },

  _renderShadow(entityId) {
    const s = this._state(entityId);
    const key = JSON.stringify(s && [s.state, s.attributes]);
    if (key === this._shadowKey) return;
    this._shadowKey = key;
    this._el.shadowv.innerHTML = this._shadowReport(s.attributes);
    this._el.shadowv
      .querySelectorAll("[data-e]")
      .forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
  },

  // Minutes as "1 h 05 min".
  _dur(m) {
    const v = Math.round(num(m) || 0);
    return v >= 60 ? tr("{h} h {m} min", { h: Math.floor(v / 60), m: pad(v % 60) }) : tr("{m} min", { m: v });
  },

  // A difference in minutes as "would start 40 min earlier".
  _diffText(m, verb) {
    if (m === null || m === undefined) return null;
    const t = this._dur(Math.abs(m));
    if (m === 0) return verb === "start" ? tr("would start at the same time") : tr("would stop at the same time");
    if (verb === "start") return m < 0 ? tr("would start {t} earlier", { t }) : tr("would start {t} later", { t });
    return m < 0 ? tr("would stop {t} earlier", { t }) : tr("would stop {t} later", { t });
  },

  _whenRange(f) {
    const d = new Date(f.start);
    const day = isNaN(d.getTime())
      ? ""
      : d.toLocaleDateString(dateLocale(), { weekday: "short", day: "numeric", month: "short" });
    return `${day} ${tr("{from} to {to}", { from: f.start.slice(11, 16), to: f.end.slice(11, 16) })}`;
  },

  _shadowRoom(r) {
    const measured = [];
    if (r.miss_min) measured.push(tr("{t} below target", { t: this._dur(r.miss_min) }));
    if (r.over_min)
      measured.push(tr("{t} over target, up to {max}°", { t: this._dur(r.over_min), max: fmt(r.over_max) }));
    if (r.off_heat_min) measured.push(tr("{t} heated while off", { t: this._dur(r.off_heat_min) }));
    const compared = r.trv_diff_min
      ? tr("TRV target different for {t}", { t: this._dur(r.trv_diff_min) })
      : tr("TRV targets as it would set them");
    return `<div class="srow"><b>${esc(r.name)}</b><span>${esc(measured.join(" · ") || tr("No comfort misses or overshoot"))}<small>${esc(compared)}</small></span></div>`;
  },

  _shadowHouse(house, from, estimates) {
    if (!from)
      return `<div class="srow"><b>${esc(tr("House"))}</b><span>${esc(tr("No sensor says when your heating is on, so only room temperatures are compared."))}<small>${esc(tr("Add a flame or CH active sensor on the learning page, or use a thermostat that reports when it heats."))}</small></span></div>`;
    const parts = [
      tr("Heating on {actual}, it would have asked for {shadow}", {
        actual: this._dur(house.actual_min),
        shadow: this._dur(house.shadow_min),
      }),
    ];
    if (house.starts_per_hour !== null && house.starts_per_hour !== undefined)
      parts.push(tr("{n} burner starts, {rate} an hour", { n: house.starts, rate: fmt(house.starts_per_hour) }));
    const sub = [];
    if (house.closed_valves_min) sub.push(tr("{t} into closed valves", { t: this._dur(house.closed_valves_min) }));
    if (house.nobody_home_min) sub.push(tr("{t} with nobody home", { t: this._dur(house.nobody_home_min) }));
    const timing = [this._diffText(house.start_diff_min, "start"), this._diffText(house.stop_diff_min, "stop")].filter(
      Boolean,
    );
    if (timing.length) sub.push(tr("On average it {timing}", { timing: timing.join(tr(" and ")) }));
    sub.push(this._shadowEstimate(house.estimate, estimates));
    return `<div class="srow"><b>${esc(tr("House"))}</b><span>${esc(parts.join(" · "))}${sub.length ? `<small>${esc(sub.join(" · "))}</small>` : ""}</span></div>`;
  },

  // Level 3, always called an estimate: only once gas per degree-day is proven.
  _shadowEstimate(est, ready) {
    if (!ready) return tr("Gas estimate once gas per degree-day is proven");
    if (!est) return tr("Gas estimate after an hour of heating with a gas meter");
    const d = num(est.difference_m3) || 0;
    const n = fmt(Math.abs(d));
    const what = d === 0 ? tr("the same gas") : d < 0 ? tr("{n} m³ less gas", { n }) : tr("{n} m³ more gas", { n });
    return tr("Estimate: about {what}, from your {rate} m³ per hour of heating", {
      what,
      rate: fmt(est.m3_per_hour, 2),
    });
  },

  // Today per quarter of an hour: what it would heat on top, what your heating heated below.
  _shadowToday(today, names) {
    const keys = Object.keys(today || {});
    if (!keys.length) return "";
    const order = ["_house", ...keys.filter((k) => k !== "_house")].filter((k) => today[k]);
    const row = (k) => {
      const cells = today[k]
        .map(([would, did], i) =>
          [
            would
              ? `<rect class="sw" x="${esc(i)}" y="0" width="1" height="4" opacity="${fmt(Math.min(would / 15, 1), 2)}"/>`
              : "",
            did
              ? `<rect class="sd" x="${esc(i)}" y="5" width="1" height="4" opacity="${fmt(Math.min(did / 15, 1), 2)}"/>`
              : "",
          ].join(""),
        )
        .join("");
      const name = k === "_house" ? tr("House") : names[k] || k;
      return `<div class="srow"><b>${esc(name)}</b><svg class="sstrip" viewBox="0 0 96 9" preserveAspectRatio="none">${cells}</svg></div>`;
    };
    return `<div class="lsec"><h4>${esc(tr("Today"))}</h4>${order.map(row).join("")}<div class="srow"><b></b><small class="snote"><span class="skey sw"></span>${esc(tr("would heat"))} <span class="skey sd"></span>${esc(tr("your heating heated"))}</small></div></div>`;
  },

  _shadowWould(list) {
    const would = (list || []).slice(-8).reverse();
    if (!would.length) return `<div class="srow"><b></b><span>${esc(tr("Nothing yet"))}</span></div>`;
    return would
      .map(
        (x) =>
          `<div class="srow" role="button" data-e="${esc(x.entity_id)}"><b>${esc(hhmm(x.at))}</b><span>${esc(x.entity_id)} · ${esc(String(x.value))}</span></div>`,
      )
      .join("");
  },

  // Before Control: what is still missing, or ready (#312)
  _shadowReadiness(r) {
    if (!r) return "";
    const texts = {
      no_heating_sensor: trMark(
        "Nothing says when your heating is on: add a CH active or burner flame sensor on the learning page",
      ),
      learning_off: trMark("The learning features are off: switch them on, so warm-ups are learned"),
    };
    if (r.ready) {
      return `<div class="lsec"><h4>${esc(tr("Ready for Control"))}</h4><div class="srow"><b></b><span>${esc(tr("Every room has learned its warm-up. Switch to Control in the Repairs of Home Assistant, or in the system's options."))}</span></div></div>`;
    }
    const rows = [
      ...(r.missing || []).map(
        (k) => `<div class="srow"><b></b><span>${esc(texts[k] ? tr(texts[k]) : k)}</span></div>`,
      ),
      ...(r.rooms || []).map(
        (x) =>
          `<div class="srow"><b>${esc(x.room)}</b><span>${esc(tr("{n} of {needed} warm-ups learned", { n: x.warm_ups, needed: r.needed }))}</span></div>`,
      ),
    ].join("");
    return `<div class="lsec"><h4>${esc(tr("Before Control"))}</h4>${rows}</div>`;
  },

  _shadowReport(a) {
    const week = a.week || { house: {}, rooms: {} };
    const house = week.house || {};
    const rooms = Object.values(week.rooms || {});
    const flags = (a.flags || []).slice(-5).reverse();
    const flagRows = flags
      .map(
        (f) =>
          `<div class="srow"><b>${esc(this._whenRange(f))}</b><span>${esc(SHADOW_FLAGS[f.kind] ? tr(SHADOW_FLAGS[f.kind]) : f.kind)}</span></div>`,
      )
      .join("");
    const wouldRows = this._shadowWould(a.would);
    const names = Object.fromEntries(Object.entries(week.rooms || {}).map(([k, r]) => [k, r.name]));
    return `
      <div class="lsec"><h4>${esc(trPlural(house.days || 0, "Last {n} day, measured", "Last {n} days, measured"))}</h4>
        ${this._shadowHouse(house, a.heating_from, a.estimates)}${rooms.map((r) => this._shadowRoom(r)).join("")}</div>
      ${this._shadowReadiness(a.readiness)}
      ${this._shadowToday(a.today, names)}
      ${flags.length ? `<div class="lsec"><h4>${esc(tr("Flags"))}</h4>${flagRows}</div>` : ""}
      <div class="lsec"><h4>${esc(tr("What it would have sent"))}</h4>${wouldRows}</div>
      <div class="lsec"><small class="snote">${esc(tr("Measured: what your current heating did. Nothing is sent while in shadow mode; switch to Control in the system's options."))}</small></div>`;
  },
};
