import { isBad } from "./boiler-model.js";
import { tr, trMark } from "./i18n.js";
import { rowRole } from "./room-model.js";
import { degrees } from "./schedule-model.js";
import { INTEGRATION, fmt, hhmm, num } from "./util.js";

/* ---------- Overview card (#411): what it shows, worked out from states ---------- */

// Valve opening attributes some TRVs put on their climate entity, and when a valve counts as closed:
// the same rule as the integration (valves.py).
const POSITION_ATTRS = ["valve_position", "position", "pi_heating_demand"];
const CLOSED_AT_OR_BELOW = 10;
const CLOSED_ACTIONS = ["idle", "off"];
// Batteries at or below this percentage are shown.
export const BATTERY_LOW = 20;

/** The entities per device: { device_id: [entity_id, ...] }. */
export function deviceIndex(entities) {
  const out = {};
  Object.keys(entities || {}).forEach((id) => {
    const dev = entities[id].device_id;
    if (dev) (out[dev] = out[dev] || []).push(id);
  });
  return out;
}

/** A device's name without the room's name in front ("Office radiator" in Office: "Radiator"). */
export function shortName(state, id, roomLabel) {
  const name = (state && state.attributes.friendly_name) || id;
  if (!roomLabel || !name.toLowerCase().startsWith(`${roomLabel.toLowerCase()} `)) return name;
  const rest = name.slice(roomLabel.length + 1).trim();
  return rest ? rest.charAt(0).toUpperCase() + rest.slice(1) : name;
}

/** A TRV's valve: { pct, open }. open is null when the TRV doesn't say; that counts as open. */
export function valveOf(attrs) {
  const key = POSITION_ATTRS.find((k) => typeof attrs[k] === "number");
  if (key) return { pct: Math.round(attrs[key]), open: attrs[key] > CLOSED_AT_OR_BELOW };
  if (!attrs.hvac_action) return { pct: null, open: null };
  return { pct: null, open: !CLOSED_ACTIONS.includes(attrs.hvac_action) };
}

// A low battery of a device, in percent (0: only "low" is known), or null.
function lowBattery(attrs, siblings, state) {
  const own = num(attrs.battery ?? attrs.battery_level);
  if (own !== null) return own <= BATTERY_LOW ? own : null;
  let low = null;
  siblings.forEach((id) => {
    const s = state(id);
    if (!s || s.attributes.device_class !== "battery") return;
    const v = id.startsWith("binary_sensor.") ? (s.state === "on" ? 0 : null) : num(s.state);
    if (v !== null && v <= BATTERY_LOW && (low === null || v > low)) low = v;
  });
  return low;
}

/** A room's devices with their readings, from its `devices` attribute (#410). hub: { state, entities, index }. */
export function roomDevices(devices, roomLabel, hub) {
  const d = devices || {};
  const siblings = (id) => {
    const ent = (hub.entities || {})[id];
    return (ent && hub.index[ent.device_id]) || [];
  };
  const base = (id) => {
    const s = hub.state(id);
    const attrs = s ? s.attributes : {};
    return {
      id,
      name: shortName(s, id, roomLabel),
      gone: !s || isBad(s),
      battery: lowBattery(attrs, siblings(id), hub.state),
    };
  };
  const onOff = (id) => {
    const x = base(id);
    return { ...x, on: x.gone ? null : hub.state(id).state === "on" };
  };
  return {
    sensor: d.sensor ? { ...base(d.sensor), temp: num((hub.state(d.sensor) || {}).state) } : null,
    trvs: (d.trvs || []).map((id) => {
      const attrs = (hub.state(id) || { attributes: {} }).attributes;
      return { ...base(id), temp: num(attrs.current_temperature), ...valveOf(attrs) };
    }),
    windows: (d.windows || []).map(onOff),
    pump: d.pump ? onOff(d.pump) : null,
  };
}

/** A tile's sensor line that only says the big number again. A low battery or no reading is news. */
export function repeatsReading(sensor, shown) {
  if (!sensor || sensor.gone || sensor.battery !== null || sensor.temp === null) return false;
  return fmt(sensor.temp) === fmt(shown);
}

/** Does water of the boiler flow through this room now? An unknown valve counts as open, like in the integration. */
export function waterFlows(devs, b) {
  if (b.fault || !(b.heating || b.pumping)) return false;
  if (devs.pump) return devs.pump.on !== false;
  return !devs.trvs.length || devs.trvs.some((t) => t.open !== false);
}

// Role text of the Rooms tab -> the look of the badge.
const KINDS = {
  "Heating along": "along",
  "Pumping along": "along",
  "Takes excess heat": "excess",
  "Waits to heat along": "waiting",
  "Calls for heat": "calls",
  Reached: "reached",
  "No reading": "unread",
  Off: "off",
  Unavailable: "off",
};

/** A room's badge: { kind, text }. The same roles as the Rooms tab; the room that makes the boiler run says so. */
export function badgeOf(st, ctx) {
  const { role } = rowRole(st, ctx);
  if (role === "Heating" || role === "Pumping") return { kind: "winner", text: tr("Drives the boiler") };
  return { kind: KINDS[role] || "paused", text: tr(role) };
}

/** Does the room ask the heat source for heat? A room that only heats along never does. */
export const asksForHeat = (a) =>
  a.role === "winner" || a.role === "calls_for_heat" || (a.role === "passenger" && a.drives_heat_source !== false);

/** Degrees short of the target (negative: above it), or null. */
export function gapOf(a) {
  const target = num(a.temperature);
  const cur = num(a.current_temperature);
  return target === null || cur === null ? null : Math.round((target - cur) * 10) / 10;
}

const byHand = (p) =>
  p.until ? tr("Changed by hand, until {time}.", { time: hhmm(p.until) }) : tr("Changed by hand, until you change it.");

// Why a room has its target, per reason of the `decision` attribute (decision.py).
const REASONS = {
  bypass: () => tr("Bypass: this room is always open."),
  off: () => tr("The room is switched off."),
  window: () => tr("A window or door is open, so this room pauses."),
  paused: () => tr("Paused by hand."),
  away: () => tr("Everyone is away, so this room pauses."),
  preset_off: () => tr("Its preset means off in this room."),
  frost_guard: (p) => tr("Off, but it heats to {temp} against frost.", { temp: degrees(p.off_temperature) }),
  away_eco: (p) => tr("Everyone is away: lowered to {temp}.", { temp: degrees(p.eco_temperature) }),
  override: byHand,
  manual: byHand,
  sun_assist: () => tr("Waits for the sun before it warms up."),
  comfort_time: (p) => tr("Started early, to be warm at {time}.", { time: hhmm(p.at) }),
  schedule: (p, preset) =>
    p.next_change
      ? tr("{preset} from the schedule, until {time}.", { preset, time: hhmm(p.next_change) })
      : tr("{preset} from the schedule.", { preset }),
  scheduling_off: () => tr("Scheduling is off: the temperature you set."),
  no_schedule: () => tr("No schedule yet: the temperature without a schedule."),
  suspended: () => tr("Schedules are suspended: the temperature without a schedule."),
  schedules_blocked: () => tr("The schedules can't be read: the temperature without a schedule."),
};

/** Why the room has its target, in a sentence. P: the room's presets (presetMap). */
export function targetWhy(a, P) {
  const d = a.decision;
  if (!d || !REASONS[d.reason]) return "";
  const preset = (P[d.preset] && P[d.preset].name) || tr("Target");
  return REASONS[d.reason](d.params || {}, preset);
}

// Why the room does or doesn't get the boiler going, per badge.
const NEED_WHY = {
  winner: trMark("It needs the most heat, so it drives the boiler."),
  calls: trMark("Below target, so it asks for heat."),
  along: trMark("It warms along while another room drives the boiler."),
  excess: trMark("It asks for nothing itself: it takes heat that would make the boiler switch off."),
  waiting: trMark("Below target, but it never starts the boiler: it waits until another room heats."),
  reached: trMark("Warm enough: it asks for nothing."),
  unread: trMark("Its temperature is unknown, so it asks for nothing until there is a reading."),
  paused: trMark("While paused it asks for nothing."),
  off: trMark("While off it asks for nothing."),
};

function needStep(v) {
  const stopped = v.kind === "paused" || v.kind === "off";
  const d = v.gap;
  const value =
    stopped || d === null
      ? "—"
      : d > 0
        ? tr("{n}° short", { n: d.toFixed(1) })
        : d < 0
          ? tr("{n}° above", { n: (-d).toFixed(1) })
          : tr("At target");
  return { value, why: tr(NEED_WHY[v.kind]) };
}

// The room's own flow request, with Flow from the integration.
function requestStep(f) {
  const whole = (x) => (num(x) === null ? "–" : num(x).toFixed(0));
  const rank = f.sets_the_flow
    ? tr("The highest request, so it sets the water temperature.")
    : tr("Another room asks for warmer water.");
  const split = tr("{p}° for the gap now, {i}° built up while short.", { p: whole(f.p), i: whole(f.i) });
  return { value: `${Math.round(num(f.request))}°`, why: `${rank} ${split}` };
}

function askStep(v) {
  const f = v.a.flow;
  if (f && num(f.request) > 0) return requestStep(f);
  if (!v.asks || f) return { value: "—", why: tr("Asks for no water now.") };
  return {
    value: tr("Heat"),
    why: v.onOff
      ? tr("The heat source only knows on and off.")
      : tr("The boiler's thermostat works out how warm the water must be."),
  };
}

// Why no water of the boiler flows through a room.
function dryWhy(v, b) {
  if (b.offline) return tr("The boiler's status is unknown.");
  if (b.dhw) return tr("The boiler makes hot water first.");
  if (b.fault || !(b.heating || b.pumping)) return tr("The boiler isn't running for the rooms.");
  return v.devs.pump ? tr("The floor pump is off.") : tr("Every valve in this room is closed.");
}

function waterStep(v, b, water) {
  if (!v.flows) return { value: tr("None"), why: dryWhy(v, b), dim: true };
  if (water.flow === null) return { value: tr("Flows"), why: tr("No sensor for the water temperature.") };
  const back = water.ret === null ? "" : ` → ${Math.round(water.ret)}°`;
  return {
    value: `${Math.round(water.flow)}°${back}`,
    why: tr("Measured at the boiler: every room gets the same water."),
  };
}

/**
 * The chain of the room window: target, need, asks for water, water in and out.
 * @returns {{ label: string, value: string, why: string, hot?: boolean, dim?: boolean }[]}
 */
export function roomSteps(v, b, water, P) {
  return [
    { label: tr("Target"), value: v.isOff ? tr("Off") : degrees(v.a.temperature), why: targetWhy(v.a, P) },
    { label: tr("Need"), hot: v.kind === "winner", ...needStep(v) },
    { label: tr("Asks for water"), dim: !v.asks, ...askStep(v) },
    { label: tr("Water in → out"), ...waterStep(v, b, water) },
  ];
}

const ALERTS = {
  choose: trMark(
    "The boiler can't burn low enough for this room alone, so it keeps switching on and off. Choose which rooms take the extra heat.",
  ),
  not_enough: trMark(
    "The boiler can't burn low enough for this room, and the rooms you chose can't take all the extra heat. So the boiler still switches on and off.",
  ),
};
const RECENT_MS = 12 * 3600000; // how long the room window tells about excess heat afterwards

/** Why a room warms up, or did, on heat it didn't ask for (#509); empty when it didn't. */
export function excessStory(a) {
  if (a.excess_alert) return tr(ALERTS[a.excess_alert]);
  const x = a.excess_heat;
  if (!x) return "";
  const names = { rooms: (x.for || []).join(", "), temp: degrees(x.up_to), since: hhmm(x.since), until: hhmm(x.until) };
  if (x.until) {
    if (Date.now() - new Date(x.until).getTime() > RECENT_MS) return "";
    return tr("From {since} to {until} it took heat that was too much for {rooms} alone.", names);
  }
  const now =
    num(x.up_to) === null
      ? trMark(
          "The boiler can't burn low enough for {rooms} alone and would keep switching on and off. So since {since} this room takes the extra heat, as you chose, without a maximum.",
        )
      : trMark(
          "The boiler can't burn low enough for {rooms} alone and would keep switching on and off. So since {since} this room takes the extra heat, as you chose, up to {temp} at most.",
        );
  return tr(now, names);
}

// How warm the room is and what its target is.
function standing(v) {
  const now = num(v.a.current_temperature);
  const names = { room: v.label, now: degrees(now), target: degrees(v.a.temperature) };
  const off = now === null ? trMark("{room} is off.") : trMark("{room} is {now} and off.");
  const on =
    now === null
      ? trMark("{room} has no temperature reading; its target is {target}.")
      : trMark("{room} is {now} and its target is {target}.");
  return tr(v.isOff ? off : on, names);
}

/** The same in one plain paragraph. */
export function roomStory(v, b, water, P) {
  const out = [standing(v)];
  if (!v.isOff) out.push(targetWhy(v.a, P));
  const excess = excessStory(v.a);
  if (v.kind !== "off" && v.kind !== "excess") out.push(tr(NEED_WHY[v.kind]));
  if (excess) out.push(excess);
  const ask = v.a.flow && num(v.a.flow.request);
  if (ask > 0) out.push(tr("It asks for water of {n}°.", { n: Math.round(ask) }));
  if (!v.flows) out.push(dryWhy(v, b));
  else if (water.flow !== null)
    out.push(tr("The boiler sends water of {n}° through its heaters.", { n: Math.round(water.flow) }));
  else out.push(tr("Warm water flows through its heaters."));
  return out.filter(Boolean).join(" ");
}

/** The room's part of the heat pump readiness sensor (#288), by room id, else by name; null without one. */
export function readinessOf(attrs, device, label) {
  const rooms = (attrs && attrs.rooms) || [];
  const ids = ((device && device.identifiers) || []).filter((x) => x[0] === INTEGRATION).map((x) => x[1]);
  return rooms.find((r) => ids.includes(r.room_id)) || rooms.find((r) => r.room === label) || null;
}

const VERDICTS = {
  ready: trMark("Ready: stays warm with water of {flow}°."),
  ready_at_higher_flow: trMark("Needs water of {ready}°. A heat pump works best at 45° or lower."),
  radiator_too_small: trMark("Radiator too small for water of 45°: it would need {factor} times the output."),
};
const HOTTER = trMark("Needs water of more than 70°. A heat pump works best at 45° or lower.");

/** Heat pump readiness of one room in sentences (readiness_core.py). Shared with the readiness table (#435). */
export function readinessLines(r) {
  if (!r || !VERDICTS[r.verdict]) return [tr("Not enough measurements yet.")];
  const verdict = r.verdict === "ready_at_higher_flow" && num(r.ready_at) === null ? HOTTER : VERDICTS[r.verdict];
  const out = [
    tr(verdict, { flow: Math.round(r.hold_flow), ready: num(r.ready_at), factor: num(r.radiator_factor)?.toFixed(1) }),
  ];
  if (r.verdict === "radiator_too_small")
    out.push(tr("A bigger radiator, a fan on the radiator or better insulation helps."));
  if (!r.cold_tested) out.push(tr("An estimate: not tested below 0° outside yet."));
  return out;
}
