import { tr, trMark } from "./i18n.js";
import { degrees, hm, pick } from "./schedule-model.js";
import { esc, fmt, hhmm, num, pad } from "./util.js";

// A room's role when it is held off, off or unavailable, or null.
export function stoppedRole(st) {
  return pick(
    [
      { when: st.unavailable, role: trMark("Unavailable"), icon: "mdi:help-circle-outline" },
      {
        when: st.paused && st.reason === "window",
        role: trMark("Paused · window open"),
        icon: "mdi:window-open-variant",
      },
      // Away is the normal state of an empty house, not something to act on:
      // a calm "Away", the header says "nobody home" for the whole house.
      { when: st.paused && st.reason === "away", role: trMark("Away"), icon: "mdi:home-export-outline" },
      { when: st.paused, role: trMark("Paused"), icon: "mdi:pause" },
      { when: st.isOff, role: trMark("Off"), icon: "mdi:power" },
    ],
    null,
  );
}

// A heating room that doesn't call for heat, only because its temperature is unknown.
const noReading = (st) => num(st.a.current_temperature) === null && (st.own === "reached" || (!st.own && !st.below));

// A heating room's role: from the winner, the integration's role, or worked out here.
export function heatingRole(st, ctx) {
  const winner = [
    { when: st.isWinner && ctx.heating, role: trMark("Heating"), icon: "mdi:fire" },
    { when: st.isWinner && ctx.pumping, role: trMark("Pumping"), icon: "mdi:pump" },
    { when: st.isWinner, role: trMark("Calls for heat"), icon: "mdi:fire" },
  ];
  const own = [
    { when: st.own === "waiting", role: trMark("Waits to heat along"), icon: "mdi:timer-sand" },
    { when: st.own === "calls_for_heat", role: trMark("Calls for heat"), icon: "mdi:thermometer-chevron-up" },
    { when: st.own === "takes_excess_heat", role: trMark("Takes excess heat"), icon: "mdi:radiator", along: true },
    // Without a temperature nobody knows whether it is warm enough; the integration then says reached
    { when: noReading(st), role: trMark("No reading"), icon: "mdi:thermometer-off" },
    { when: st.own === "reached", role: trMark("Reached"), icon: "mdi:check" },
    // The heat source runs for another room; the boiler entities only say
    // whether it fires or pumps (a switch heat source has neither: heating).
    { when: st.own === "passenger" && ctx.pumping, role: trMark("Pumping along"), icon: "mdi:pump" },
    { when: st.own === "passenger", role: trMark("Heating along"), icon: "mdi:radiator", along: true },
  ];
  return pick([...winner, ...own], null) || belowRole(st, ctx);
}

// Without a role from the integration: below target heats along or calls, else reached.
export function belowRole(st, ctx) {
  return pick(
    [
      { when: st.below && ctx.heating, role: trMark("Heating along"), icon: "mdi:radiator", along: true },
      { when: st.below && ctx.pumping, role: trMark("Pumping along"), icon: "mdi:pump" },
      { when: st.below, role: trMark("Calls for heat"), icon: "mdi:thermometer-chevron-up" },
    ],
    { role: trMark("Reached"), icon: "mdi:check" },
  );
}

// Role in the two-tier model: { role, icon, along }.
export function rowRole(st, ctx) {
  const r = stoppedRole(st) || heatingRole(st, ctx);
  return { role: r.role, icon: r.icon, along: !!r.along };
}

// The weekly run, so valves that open or a floor that runs in summer have a reason
// on screen. It lasts a few minutes and the boiler stays off. Null otherwise.
export function exerciseLine(d) {
  const adj = d.adjustments || [];
  const valves = adj.includes("valve_exercise");
  const floor = adj.includes("pump_run");
  if (valves && floor) return { text: tr("Weekly run · valves and floor heating"), icon: "mdi:valve", cls: "exercise" };
  if (valves) return { text: tr("Valve exercise · open a few minutes"), icon: "mdi:valve", cls: "exercise" };
  if (floor) return { text: tr("Floor heating weekly run · a few minutes"), icon: "mdi:heating-coil", cls: "exercise" };
  return null;
}

// A rule above the schedule that changes the target the row shows: a bypass room is
// always open, away lowers it to eco, or Off still heats to the off temperature
// against frost. The weekly run goes first while it lasts. Null otherwise (the
// role and the schedule line already say the rest).
export function decisionLine(a) {
  const d = a.decision;
  if (!d) return null;
  const exercise = exerciseLine(d);
  if (exercise) return exercise;
  if (d.reason === "bypass") return { text: tr("Bypass · always open"), icon: "mdi:valve-open", cls: "bypass" };
  if (d.reason === "away_eco")
    return {
      text: tr("Away · lowered to {temp}", { temp: degrees(d.target) }),
      icon: "mdi:home-export-outline",
      cls: "away",
    };
  if (d.reason === "frost_guard")
    return {
      text: tr("Frost guard · heats to {temp}", { temp: degrees(d.target) }),
      icon: "mdi:snowflake-thermometer",
      cls: "frost",
    };
  return excessLine(a);
}

const NO_MAXIMUM = trMark("Warms up without a maximum · too much heat for {rooms}");
const WARM_AFTER_MS = 3 * 3600000; // a room stays warm a while after it took excess heat
const WARM_ABOVE = 0.5; // degrees above its target that raise the question why

// A room that is too small for the boiler, and what the user can do about it (#509).
const alertLine = (alert) => ({
  text:
    alert === "choose"
      ? tr("Too small for the boiler · choose rooms for the extra heat")
      : tr("Too small for the boiler · the chosen rooms can't take it all"),
  icon: "mdi:alert-outline",
  cls: "excess",
});

// A room that warms up on heat it didn't ask for says for whom (#509); afterwards, while it is
// still warmer than its target, that this is where the warmth came from. Null otherwise.
export function excessLine(a) {
  if (a.excess_alert) return alertLine(a.excess_alert);
  const x = a.excess_heat;
  if (!x) return null;
  const line = { icon: "mdi:heat-wave", cls: "excess" };
  if (!x.until) {
    const what = { temp: degrees(x.up_to), rooms: (x.for || []).join(", ") };
    const text = num(x.up_to) === null ? NO_MAXIMUM : trMark("Warms to {temp} · too much heat for {rooms}");
    return { ...line, text: tr(text, what) };
  }
  const above = (num(a.current_temperature) ?? 0) - (num(a.temperature) ?? Infinity);
  if (Date.now() - new Date(x.until).getTime() > WARM_AFTER_MS || above < WARM_ABOVE) return null;
  return { ...line, text: tr("Still warm · took excess heat until {time}", { time: hhmm(x.until) }) };
}

// Sun assist waits for the forecast or holds the preset back.
export function sunLine(a, name) {
  const pending = a.sun_assist.status === "pending";
  const preset = name(a.preset_mode);
  const waits = a.sun_assist.check_at
    ? tr("Sun assist · {preset} waits, checks {time}", { preset, time: hhmm(a.sun_assist.check_at) })
    : tr("Sun assist · {preset} waits", { preset });
  return {
    text: pending ? tr("Sun assist · reading the forecast") : waits,
    icon: "mdi:white-balance-sunny",
    cls: "sun",
  };
}

// The preset now; a preset the room doesn't use means Off there.
export function currentPresetText(a, P, name) {
  const now = a.preset_mode && a.preset_mode !== "none" ? a.preset_mode : null;
  if (!now) return "";
  if (now !== "off" && P[now] && P[now].temperature === null)
    return tr("{preset} → Off (not used here)", { preset: name(now) });
  return name(now);
}

// The preset now and the next change; a comfort time says when the room starts.
export function presetLine(a, P, name) {
  const c = a.comfort;
  if (c && c.started)
    return {
      text: tr("{preset} by {time} · warming up since {since}", {
        preset: name(c.preset),
        time: hhmm(c.at),
        since: hhmm(c.starts),
      }),
      icon: "mdi:clock-check-outline",
      cls: "comfort",
    };
  let text = currentPresetText(a, P, name);
  const n = a.next_change;
  if (n) {
    const when = { preset: name(n.preset), time: hhmm(n.at) };
    let next = n.mode === "by" ? tr("{preset} by {time}", when) : tr("{preset} at {time}", when);
    if (c && c.at === n.at)
      next += ` · ${tr("starts {time}", { time: hhmm(c.starts) })}${c.learned ? "" : ` (${tr("not learned yet")})`}`;
    text = `${text ? `${text} · ` : ""}${next}`;
  }
  return { text: text || tr("Schedule"), icon: "mdi:clock-outline", cls: "" };
}

export const waterKind = (b) => (b.offline ? tr("Water") : b.dhw ? tr("Hot water") : tr("Cold water"));

// The integration reached the value set from the card: stop showing it as pending.
export function settlePending(r, a) {
  if (r.pending !== null && !r.timer && num(a.temperature) === r.pending) {
    r.pending = null;
    clearTimeout(r.clear);
  }
}

export const isBelow = (a) => {
  const temp = num(a.temperature);
  const current = num(a.current_temperature);
  return temp !== null && current !== null && current < temp;
};

export const tempRange = (a) => ({ min: a.min_temp ?? 5, max: a.max_temp ?? 30 });

export const builtinPreset = (id) => id === "eco" || id === "warm";

// One room's temperature for one preset in the presets grid.
export function presetCell(st, r, p) {
  const pid = p.key || p.id;
  const v = st.temps[r.entity][pid];
  const unused = v === null || v === undefined;
  const sel = st.cell && st.cell[0] === r.entity && st.cell[1] === pid;
  return `<button class="cell${unused ? " nu" : ""}${sel ? " sel" : ""}" data-e="${esc(r.entity)}" data-p="${esc(pid)}" aria-label="${esc(r.label)} ${esc(p.name)}">${unused ? esc(tr("not used")) : `${fmt(v)}°`}</button>`;
}

// The editor of the selected cell: step, type or set not used.
export function presetCellEditor(st) {
  const [e, pid] = st.cell;
  const p = st.presets.find((x) => (x.key || x.id) === pid);
  const v = st.temps[e][pid];
  const label = st.rooms.find((r) => r.entity === e).label;
  const off = v === null ? " disabled" : "";
  const value =
    v === null
      ? "<b>--</b>"
      : `<label class="cval"><input type="text" inputmode="decimal" enterkeyhint="done" value="${fmt(v)}" aria-label="${esc(tr("Temperature"))}"><span>°</span></label>`;
  return `<div class="cedit"><div><b style="font-size:13px;min-width:0;text-align:left">${esc(label)} · ${esc(p.name)}</b></div>
          ${builtinPreset(pid) ? "" : `<button class="btn nu" style="flex:none">${esc(v === null ? tr("Use here") : tr("Not used"))}</button>`}
          <button class="adj cdown" aria-label="${esc(tr("Lower"))}"${esc(off)}>−</button>${value}<button class="adj cup" aria-label="${esc(tr("Raise"))}"${esc(off)}>+</button></div>`;
}

// The editor of the selected preset: name, colour, remove.
export function presetHeadEditor(p) {
  const fixed = builtinPreset(p.id);
  return `<div class="cedit" style="flex-direction:column;align-items:stretch"><div class="pform">
          <input type="text" class="pname" value="${esc(p.name)}" aria-label="${esc(tr("Preset name"))}">
          <input type="color" class="pcolor" value="${esc(p.color)}" aria-label="${esc(tr("Preset colour"))}">
          ${fixed ? "" : `<button class="btn premove" style="flex:none">${esc(tr("Remove"))}</button>`}</div>
          <div class="hint">${esc(fixed ? tr("Eco and Warm are built in: rename or recolour them, they can't be removed.") : tr("A preset still used in a schedule can't be removed."))}</div></div>`;
}

// Ids for new presets from their names, as the integration makes them: { key: id }.
export function newPresetIds(presets) {
  const taken = new Set(
    presets
      .filter((p) => !p.key)
      .map((p) => p.id)
      .concat(["off"]),
  );
  const ids = {};
  presets
    .filter((p) => p.key)
    .forEach((p) => {
      const base =
        p.name
          .toLowerCase()
          .replace(/[^a-z0-9]+/g, "_")
          .replace(/^_+|_+$/g, "")
          .slice(0, 28) || "preset";
      let id = base;
      for (let n = 2; taken.has(id); n++) id = `${base}_${n}`;
      taken.add(id);
      ids[p.key] = id;
    });
  return ids;
}

// From and To of the selected block, with 15-minute steps; a whole-day block has none.
export function blockTimesHtml(b, firstBlock, lastBlock, whole) {
  if (whole)
    return `<div class="hint">${esc(tr("One block for the whole day: split it to get a switch point you can move."))}</div>`;
  const from = firstBlock ? " disabled" : "";
  const to = lastBlock ? " disabled" : "";
  return `<div class="trow"><span class="hint">${esc(tr("From"))}</span><button class="adj" data-t="0" data-d="-1" aria-label="${esc(tr("Start 15 minutes earlier"))}"${esc(from)}>−</button><b>${hm(b[0])}</b><button class="adj" data-t="0" data-d="1" aria-label="${esc(tr("Start 15 minutes later"))}"${esc(from)}>+</button></div>
          <div class="trow"><span class="hint">${esc(tr("To"))}</span><button class="adj" data-t="1" data-d="-1" aria-label="${esc(tr("End 15 minutes earlier"))}"${esc(to)}>−</button><b>${hm(b[1])}</b><button class="adj" data-t="1" data-d="1" aria-label="${esc(tr("End 15 minutes later"))}"${esc(to)}>+</button></div>`;
}

// Warm by: the block's preset is reached by its start time (a comfort time),
// so the room starts early. Not for Off, which has nothing to warm up to.
export function byHtml(b) {
  if (b[2] === "off") return "";
  return `<label class="opt bytoggle"><input type="checkbox" class="bychk"${b[3] ? " checked" : ""}><span><b>${esc(tr("Warm by {time}", { time: hm(b[0]) }))}</b><br><span class="hint">${esc(tr("Starts early, as late as the room's learned warm-up allows"))}</span></span></label>`;
}

export function setBy(b, on) {
  if (on && b[2] !== "off") b[3] = true;
  else b.length = 3;
}

export function wireBy(d, b, render) {
  const chk = d.querySelector(".bytoggle .bychk");
  if (chk)
    chk.addEventListener("change", () => {
      setBy(b, chk.checked);
      render();
    });
}

// The switch point (start of block k > 0) nearest to m0 within reach, or -1.
export function nearestPoint(blocks, m0, reach) {
  let k = -1;
  let best = reach;
  blocks.forEach(([a], i) => {
    if (i > 0 && Math.abs(a - m0) <= best) {
      best = Math.abs(a - m0);
      k = i;
    }
  });
  return k;
}

// The lane nearest to screen height y.
export function laneIndexAt(lanes, y, fallback) {
  let best = fallback;
  let dist = Infinity;
  lanes.forEach((l, i) => {
    const r = l.getBoundingClientRect();
    const dd = y < r.top ? r.top - y : y > r.top + r.height ? y - r.top - r.height : 0;
    if (dd < dist) {
      dist = dd;
      best = i;
    }
  });
  return best;
}

// Keep the pointer events on the element while dragging, where the browser allows it.
export function capturePointer(el, ev) {
  if (!el.setPointerCapture || ev.pointerId === undefined) return;
  try {
    el.setPointerCapture(ev.pointerId);
  } catch {
    /* not capturable */
  }
}

// The clock time h hours from now.
export function laterTime(h) {
  const d = new Date(Date.now() + h * 3600e3);
  return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export const hoursText = (h) => {
  const n = fmt(h, 1).replace(/\.0$/, "");
  return h === 1 ? tr("{n} hour", { n }) : tr("{n} hours", { n });
};

// What a room with scheduling off goes back to after a change by hand.
export function manualBack(m, P, isOff, a) {
  if (!m) return isOff ? tr("off") : `${fmt(a.temperature)}°`;
  if (!m.restore.on) return tr("off");
  return m.restore.preset ? (P[m.restore.preset]?.name ?? m.restore.preset) : `${fmt(m.restore.target)}°`;
}

// One row per switch point: time, preset and remove; the 00:00 point stays.
export function listPointsHtml(blocks, options, P) {
  return blocks
    .map(
      ([a, , p, by], i) => `<div class="pt" data-i="${esc(i)}">
          <input type="time" step="900" aria-label="${esc(tr("Time"))}" value="${hm(a)}"${i === 0 ? " disabled" : ""}>
          <select aria-label="${esc(tr("Preset"))}">${options.map((k) => `<option value="${esc(k)}"${k === p ? " selected" : ""}>${esc(P[k].name)}${k !== "off" && P[k].temperature === null ? esc(` (${tr("not used: Off")})`) : ""}</option>`).join("")}</select>
          <label class="by" title="${esc(tr("Warm by this time: the room starts early"))}"><input type="checkbox" class="bychk"${by ? " checked" : ""}${p === "off" ? " disabled" : ""}>${esc(tr("by"))}</label>
          <button class="rm" aria-label="${esc(tr("Remove switch point"))}"${i === 0 ? " disabled" : ""}><ha-icon icon="mdi:close"></ha-icon></button></div>`,
    )
    .join("");
}

// A room whose schedule the editor can open.
export const editable = (s) =>
  !!s && s.attributes.schedule_state !== undefined && s.attributes.schedule_state !== "blocked";

// Position in a day bar: minutes as a percentage of the day, clamped.
export const dayPct = (m) => `${(Math.max(0, Math.min(1440, m)) / 1440) * 100}%`;
