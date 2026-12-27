// Tests for the overview card (#411), custom:cloudless-overview-card, in a simulated browser. Run: npm test
const { JSDOM } = require("jsdom");
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const { pathToFileURL } = require("url");

const dom = new JSDOM("<!doctype html><body></body>", {
  runScripts: "outside-only",
  pretendToBeVisual: true,
  url: "http://ha.test/",
});
const w = dom.window;
const CARD = path.resolve(
  __dirname,
  "../../custom_components/cloudless_multiroom_thermostat/www/heating-control-card.js",
);
w.eval(`${fs.readFileSync(CARD, "utf8")}\n//# sourceURL=${pathToFileURL(CARD).href}`);
const Card = w.customElements.get("cloudless-overview-card");
assert(Card, "registered");

const INT = "cloudless_multiroom_thermostat";
const st = (state, attributes = {}) => ({ state: String(state), attributes });
const LIVING = "climate.living_room";
const OFFICE = "climate.office";
const HALL = "climate.hallway";
const ATTIC = "climate.attic";

function room(name, cur, tgt, attrs = {}, mode = "heat") {
  const base = { friendly_name: name, current_temperature: cur, temperature: tgt, drives_heat_source: true };
  return st(mode, { ...base, ...attrs });
}

/* A full house: OpenTherm boiler, valves in percent, a low battery, an open window and a floor pump. */
function fullHouse() {
  const own = (key, extra) => ({ platform: INT, translation_key: key, ...extra });
  return {
    language: "en",
    user: { is_admin: true },
    states: {
      "sensor.winner": st("Living Room", {
        heat_source: { type: "climate", entity: "climate.boiler" },
        boiler_entities: {
          boiler: "binary_sensor.ch",
          hot_water: "binary_sensor.dhw",
          flame: "binary_sensor.flame",
          flow_temp: "sensor.flow",
          return_temp: "sensor.return",
          flow_limit: "number.limit",
          outdoor: "weather.home",
        },
      }),
      "binary_sensor.ch": st("on"),
      "binary_sensor.dhw": st("off"),
      "binary_sensor.flame": st("on"),
      "sensor.mod": st(62),
      "sensor.bar": st(2.1),
      "binary_sensor.fault": st("off"),
      "sensor.flow": st(52.4),
      "sensor.return": st(41.8),
      "number.limit": st(55),
      "weather.home": st("cloudy", { temperature: 6.4 }),
      [LIVING]: room("Living Room", 20.6, 21, {
        role: "winner",
        is_winner: true,
        schedule_state: "active",
        preset_mode: "warm",
        presets: [{ id: "warm", name: "Warm", temperature: 21 }],
        decision: { reason: "schedule", preset: "warm", params: { next_change: "2026-12-23T20:00:00" } },
        devices: {
          trvs: ["climate.trv_a", "climate.trv_b"],
          sensor: "sensor.living_temp",
          windows: ["binary_sensor.door"],
          pump: null,
        },
      }),
      "climate.trv_a": st("heat", {
        friendly_name: "Living Room front",
        current_temperature: 24.1,
        valve_position: 78,
      }),
      "climate.trv_b": st("heat", { friendly_name: "Kitchen <b>", current_temperature: 23, hvac_action: "idle" }),
      "sensor.trv_a_battery": st(18, { device_class: "battery" }),
      "binary_sensor.trv_b_battery": st("on", { device_class: "battery" }),
      "sensor.living_temp": st(20.6, { friendly_name: "Living Room" }),
      "binary_sensor.door": st("off", { friendly_name: "Garden doors" }),
      [OFFICE]: room("Office", 19.4, 19.5, { role: "passenger", devices: { trvs: [], windows: [] } }),
      [HALL]: room("Hallway", 19.8, 19.8, {
        role: "reached",
        devices: { trvs: [], sensor: "sensor.gone", windows: [], pump: "switch.pump" },
      }),
      "switch.pump": st("off", { friendly_name: "Floor pump" }),
      [ATTIC]: room("Attic", 15.1, 18, {
        role: "paused",
        paused_reason: "window",
        decision: { reason: "window", params: {} },
        devices: { trvs: ["climate.trv_attic"], windows: ["binary_sensor.roof"] },
      }),
      "climate.trv_attic": st("unavailable", { friendly_name: "Attic TRV" }),
      "binary_sensor.roof": st("on", { friendly_name: "Roof window" }),
      "sensor.ready": st(50, {
        rooms: [
          { room_id: "r1", room: "Old name", verdict: "ready", hold_flow: 41.6, cold_tested: true },
          { room_id: "r2", room: "Office", verdict: "radiator_too_small", radiator_factor: 1.62, cold_tested: false },
        ],
      }),
    },
    entities: {
      "sensor.winner": own("winner"),
      "sensor.ready": own("learn_heat_pump_readiness"),
      "sensor.mod": own("diyless_modulation"),
      "sensor.bar": own("diyless_pressure"),
      "binary_sensor.fault": own("diyless_fault"),
      [LIVING]: { platform: INT, device_id: "d1" },
      [OFFICE]: { platform: INT },
      [HALL]: { platform: INT },
      [ATTIC]: { platform: INT },
      "climate.trv_a": { platform: "mqtt", device_id: "ta" },
      "sensor.trv_a_battery": { platform: "mqtt", device_id: "ta" },
      "climate.trv_b": { platform: "mqtt", device_id: "tb" },
      "binary_sensor.trv_b_battery": { platform: "mqtt", device_id: "tb" },
    },
    devices: { d1: { identifiers: [[INT, "r1"]] } },
  };
}

/* Few sensors: a switch as heat source and rooms on their TRV reading. */
function minimalHouse(on = true) {
  return {
    language: "en",
    states: {
      "sensor.winner": st("Living Room", { heat_source: { type: "switch", entity: "switch.boiler" } }),
      "switch.boiler": st(on ? "on" : "off"),
      [LIVING]: room("Living Room", 20.6, 21, {
        role: on ? "winner" : "calls_for_heat",
        is_winner: on,
        devices: { trvs: ["climate.trv_a"], sensor: null, windows: [], pump: null },
      }),
      "climate.trv_a": st("heat", { friendly_name: "TRV" }),
    },
    entities: {
      "sensor.winner": { platform: INT, translation_key: "winner" },
      [LIVING]: { platform: INT },
    },
  };
}

function render(h, config) {
  const c = new Card();
  w.document.body.appendChild(c);
  if (config) c.setConfig(config);
  c.hass = h;
  return c;
}
const text = (el) => el.textContent.replace(/\s+/g, " ").trim();
const tile = (c, id) => c.shadowRoot.querySelector(`.otile[data-room="${id}"]`);
const $ = (c, id) => c.shadowRoot.getElementById(id);
const events = (c, name) => {
  const seen = [];
  c.addEventListener(name, (ev) => seen.push(ev.detail));
  return seen;
};
function open(c, id) {
  tile(c, id).click();
  return c.shadowRoot.querySelector(".odetail");
}

let n = 0;
function test(name, fn) {
  fn();
  n++;
  console.log(`ok ${n} ${name}`);
}

test("full setup without a configuration: status line, facts and boiler block", () => {
  const c = render(fullHouse());
  assert.strictEqual(text($(c, "winner")), "Living Room");
  assert.strictEqual(text($(c, "sub")), "20.6° → 21.0° · boiler heating · 62%");
  const facts = text($(c, "facts"));
  for (const x of ["6.4°Outdoor", "2.1 barPressure", "2 of 4Rooms asking", "Boiler PIDControl"])
    assert(facts.includes(x), `${x} in ${facts}`);
  assert(!facts.includes("Tap water"));
  const lines = text($(c, "blines"));
  for (const x of [
    "Modulation62 %",
    "Flow52.4°",
    "Return41.8°",
    "Flow limit55°",
    "Flow − return10.6°",
    "Condensingyes",
  ])
    assert(lines.includes(x), `${x} in ${lines}`);
  assert(lines.includes("Hot water off"));
  assert.strictEqual(text($(c, "bstate")), "Heating");
});

test("the flame follows the modulation, turns amber for hot water and goes out", () => {
  const h = fullHouse();
  const c = render(h);
  const f = $(c, "burner");
  assert(f.classList.contains("on") && !f.classList.contains("dhw"));
  assert.strictEqual(f.style.getPropertyValue("--m"), "0.62");
  const svg = f.firstElementChild;
  h.states["binary_sensor.dhw"] = st("on");
  h.states["sensor.mod"] = st(90);
  c.hass = h;
  assert(f.classList.contains("dhw") && f.style.getPropertyValue("--m") === "0.9");
  assert.strictEqual(f.firstElementChild, svg, "the running animation is not restarted");
  assert.strictEqual(text($(c, "bstate")), "Hot water");
  h.states["binary_sensor.dhw"] = st("off");
  h.states["binary_sensor.flame"] = st("off");
  c.hass = h;
  assert(!f.classList.contains("on"));
  assert.strictEqual(text($(c, "bstate")), "Pumping");
  assert(!text($(c, "blines")).includes("Condensing"), "no condensing without a flame");
  h.states["binary_sensor.fault"] = st("on");
  h.states["binary_sensor.flame"] = st("on");
  c.hass = h;
  assert(!f.classList.contains("on"));
  assert.strictEqual(text($(c, "bstate")), "Fault");
  assert(!text($(c, "blines")).includes("Modulation"));
  assert(text(tile(c, LIVING)).includes("Calls for heat"), "nothing drives a boiler with a fault");
  h.states["binary_sensor.ch"] = st("unavailable");
  c.hass = h;
  assert.strictEqual(text($(c, "bstate")), "Offline");
});

test("room tiles: role, devices, valve, battery, window and pump", () => {
  const c = render(fullHouse());
  const living = text(tile(c, LIVING));
  assert(tile(c, LIVING).classList.contains("k-winner") && living.includes("Drives the boiler"));
  assert(living.includes("20.6°→ 21°"));
  assert(living.includes("Frontbattery 18%24.1°78%"), living);
  assert(living.includes("Kitchen <b>battery low23.0°closed"), living);
  assert(living.includes("Garden doorsclosed"));
  assert(!living.includes("Temperature"), "a sensor that repeats the big number is left out");
  assert(tile(c, OFFICE).classList.contains("k-along"));
  assert(text(tile(c, OFFICE)).includes("No room sensor"));
  const hall = text(tile(c, HALL));
  assert(hall.includes("Reached") && hall.includes("sensor.goneunavailable") && hall.includes("Floor pumpoff"), hall);
  const attic = text(tile(c, ATTIC));
  assert(tile(c, ATTIC).classList.contains("k-paused") && attic.includes("Paused · window open"));
  assert(attic.includes("TRVunavailable") && attic.includes("Roof windowopen"), attic);
});

test("a room without a reading says so, on its tile, in the header and in its window", () => {
  const h = fullHouse();
  for (const id of ["binary_sensor.ch", "binary_sensor.flame"]) h.states[id] = st("off");
  for (const id of [LIVING, OFFICE, HALL]) {
    const s = h.states[id];
    h.states[id] = st("heat", { ...s.attributes, current_temperature: null, role: "reached", is_winner: false });
  }
  for (const layout of ["tiles", "house"]) {
    const c = render(h, { layout });
    assert.strictEqual(text($(c, "winner")), "3 rooms have no reading");
    assert.strictEqual(text(tile(c, OFFICE).querySelector(".obadge.k-unread")), "No reading");
    const story = text(open(c, OFFICE));
    assert(story.includes("Office has no temperature reading; its target is 19.5°."), story);
    assert(!story.includes("Warm enough"), story);
  }
  h.states[OFFICE] = st("off", { ...h.states[OFFICE].attributes, role: "off" });
  assert(text(open(render(h), OFFICE)).includes("Office is off."));
});

test("a tile's sensor line stays when it adds something; the room window always has it", () => {
  const line = (change) => {
    const h = fullHouse();
    change(h.states["sensor.living_temp"], h);
    const c = render(h);
    return [c, tile(c, LIVING).querySelector('.odev[data-e="sensor.living_temp"]')];
  };
  const [c, same] = line(() => {});
  assert.strictEqual(same, null);
  tile(c, LIVING).querySelector(".oname").click();
  assert(c.shadowRoot.querySelector('.odetail .odev[data-e="sensor.living_temp"]'));
  assert(line((s) => (s.state = "22.4"))[1], "a different reading");
  assert(line((s) => (s.state = "unavailable"))[1], "no reading");
  assert(line((s) => (s.attributes.battery_level = 10))[1], "a low battery");
});

test("minimal setup: On or Off, a medium flame, and nothing for missing sensors", () => {
  const c = render(minimalHouse());
  assert.strictEqual(text($(c, "bstate")), "On");
  assert.strictEqual($(c, "burner").style.getPropertyValue("--m"), "0.5");
  assert($(c, "burner").classList.contains("on"));
  assert.strictEqual(text($(c, "source")), "On/off");
  assert.strictEqual(text($(c, "blines")), "No flame or temperature sensors");
  assert.strictEqual(text($(c, "facts")), "1 of 1Rooms askingOn/offControl");
  const t = text(tile(c, LIVING));
  assert(t.includes("No room sensor: uses the TRV reading") && t.includes("Drives the boiler"), t);
  assert(text(open(c, LIVING)).includes("The heat source only knows on and off."));
  const off = render(minimalHouse(false));
  assert.strictEqual(text($(off, "bstate")), "Off");
  assert(!$(off, "burner").classList.contains("on"));
});

test("a thermostat without boiler sensors: its hvac_action, else the winning room", () => {
  const h = minimalHouse();
  h.states["sensor.winner"].attributes.heat_source = { type: "climate", entity: "climate.boiler" };
  h.states["climate.boiler"] = st("heat", { hvac_action: "idle" });
  const c = render(h);
  assert.strictEqual(text($(c, "bstate")), "Off");
  h.states["climate.boiler"] = st("heat");
  c.hass = h;
  assert.strictEqual(text($(c, "bstate")), "On");
  h.states["climate.boiler"] = st("unavailable");
  c.hass = h;
  assert.strictEqual(text($(c, "bstate")), "Offline");
});

test("taps: a number opens more-info, a tile its window, buttons go on", () => {
  const h = fullHouse();
  h.states[LIVING].attributes.schedule = Array.from({ length: 7 }, () => [{ time: "00:00", preset: "warm" }]);
  const c = render(h);
  const info = events(c, "hass-more-info");
  c.shadowRoot.querySelector('#blines [data-e="sensor.flow"]').click();
  c.shadowRoot.querySelector('[data-act="boiler"]').click();
  assert.deepStrictEqual(
    info.map((d) => d.entityId),
    ["sensor.flow", "binary_sensor.flame"],
  );
  assert(!c.shadowRoot.querySelector(".odetail"));
  let d = open(c, LIVING);
  d.querySelector('[data-act="history"]').click();
  assert.strictEqual(w.location.pathname, "/history");
  assert(decodeURIComponent(w.location.search).endsWith(`${LIVING},sensor.living_temp,climate.trv_a,climate.trv_b`));
  assert(!c.shadowRoot.querySelector(".odetail"));
  d = open(c, LIVING);
  d.querySelector('[data-act="edit"]').click();
  assert.strictEqual(w.location.pathname, `/config/integrations/integration/${INT}`);
  d = open(c, LIVING);
  d.querySelector('[data-act="schedule"]').click();
  assert(c.shadowRoot.querySelector(".dlg .edgrid"), "the schedule editor");
  c._closeDialog();
  open(c, LIVING).dispatchEvent(new w.KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  assert(!c.shadowRoot.querySelector(".odetail"));
  h.user = { is_admin: false };
  c.hass = h;
  assert(!open(c, LIVING).querySelector('[data-act="edit"]'), "Edit room is for admins");
});

test("a room that only heats along says what it waits for, not that you control it", () => {
  const h = fullHouse();
  Object.assign(h.states[HALL].attributes, { schedule_state: "off", manual: null, decision: null });
  Object.assign(h.states[HALL].attributes, { drives_heat_source: false, role: "waiting" });
  let t = text(tile(render(h), HALL));
  assert(t.includes("Waits to heat along") && t.includes("Warms up when another room heats the boiler"), t);
  h.states[HALL].attributes.drives_heat_source = true;
  h.states[HALL].attributes.role = "calls_for_heat";
  t = text(tile(render(h), HALL));
  assert(t.includes("Scheduling off · you control it"), t);
});

test("a room that takes excess heat says why, now and afterwards (#509)", () => {
  const h = fullHouse();
  const ago = (min) => new Date(Date.now() - min * 60000).toISOString();
  const hall = h.states[HALL].attributes;
  const excess = { since: ago(40), until: null, for: ["Office"], up_to: 21 };
  Object.assign(hall, { role: "takes_excess_heat", excess_alert: null, excess_choice: null, excess_heat: excess });
  hall.decision = { reason: "schedule", preset: null, params: {}, adjustments: ["takes_excess_heat"] };
  let c = render(h);
  let t = text(tile(c, HALL));
  assert(t.includes("Takes excess heat") && t.includes("Warms to 21° · too much heat for Office"), t);
  assert(tile(c, HALL).classList.contains("k-excess"));
  t = text(open(c, HALL));
  assert(t.includes("The boiler can't burn low enough for Office alone"), t);
  assert(t.includes("up to 21° at most") && /Excess heat goes to ?not chosen/.test(t), t);

  hall.role = "reached";
  hall.current_temperature = 20.8;
  hall.excess_heat = { ...excess, until: ago(5) };
  c = render(h);
  assert(text(tile(c, HALL)).includes("Still warm · took excess heat until"));
  t = text(open(c, HALL));
  assert(t.includes("it took heat that was too much for Office alone"), t);

  hall.excess_heat = { ...excess, until: ago(4 * 60) }; // the tile is done with it, the window not yet
  c = render(h);
  assert(!text(tile(c, HALL)).includes("Still warm"));
  assert(text(open(c, HALL)).includes("too much for Office alone"));
  hall.excess_heat = { ...excess, until: ago(13 * 60) };
  assert(!text(open(render(h), HALL)).includes("too much for Office alone"));
});

// The living room can't take the boiler's heat; the hallway and the office can close their valves.
function tooSmall(alert = "choose", choice = null) {
  const h = fullHouse();
  Object.assign(h.states[LIVING].attributes, { excess_alert: alert, excess_choice: choice, effective_target: 21 });
  for (const id of [OFFICE, HALL])
    Object.assign(h.states[id].attributes, {
      excess_alert: null,
      excess_choice: null,
      devices: { trvs: ["climate.x"] },
    });
  h.states[ATTIC].attributes.bypass = true;
  return h;
}

const change = (el, value) => {
  if (el.type === "checkbox") el.checked = value;
  else el.value = value;
  el.dispatchEvent(new w.Event("change", { bubbles: true }));
};

test("an alert on the room opens the choice of rooms, and what is chosen is sent (#509)", () => {
  const h = tooSmall();
  const c = render(h);
  const calls = [];
  c._call = (...x) => calls.push(x);
  assert(text(tile(c, LIVING)).includes("Too small for the boiler · choose rooms for the extra heat"));
  assert(tile(c, LIVING).classList.contains("xwarned") && !tile(c, HALL).querySelector(".xalert"));
  tile(c, LIVING).querySelector(".xalert").click();
  const d = c.shadowRoot.querySelector(".dlg");
  assert(text(d).includes("Excess heat of Living Room"), text(d));
  const rows = [...d.querySelectorAll(".xroom")];
  assert.deepStrictEqual(rows.map((r) => r.dataset.x).sort(), [HALL, OFFICE].sort()); // not itself, not the bypass room
  const row = (id) => rows.find((r) => r.dataset.x === id);
  const save = d.querySelector(".save");
  assert(save.disabled && row(HALL).querySelector(".xmax").hidden); // nothing chosen yet

  change(row(HALL).querySelector(".xon"), true);
  assert(!save.disabled && !row(HALL).querySelector(".xmax").hidden);
  assert.strictEqual(row(HALL).querySelector("select").value, "same"); // the default
  assert(text(row(HALL)).includes("Same as Living Room (21°)"), text(row(HALL)));
  change(row(OFFICE).querySelector(".xon"), true);
  change(row(OFFICE).querySelector("select"), "own");
  const own = row(OFFICE).querySelector(".xown input");
  assert.strictEqual(own.value, "21.0");
  change(own, "50");
  assert(save.disabled); // outside 5 to 35
  change(own, "18,5");
  save.click();
  assert.deepStrictEqual(JSON.parse(JSON.stringify(calls)), [
    [INT, "set_excess_rooms", { entity_id: LIVING, rooms: { [HALL]: "same", [OFFICE]: 18.5 }, warn: true }],
  ]);
  assert(!c.shadowRoot.querySelector(".dlg"));
});

test("an earlier choice is filled in, no maximum says what it means, and it can be taken back (#509)", () => {
  const c = render(tooSmall("not_enough", { rooms: { [HALL]: "unlimited", [OFFICE]: 18 }, warn: true }));
  const calls = [];
  c._call = (...x) => calls.push(x);
  const win = open(c, LIVING);
  assert(text(win).includes("the rooms you chose can't take all the extra heat"), text(win));
  assert(/Excess heat goes to ?Hallway, Office/.test(text(win)), text(win));
  win.querySelector("#act-excess").click();
  let d = c.shadowRoot.querySelector(".dlg");
  assert(text(d).includes("Choose more rooms or let them get warmer"));
  const row = (id) => d.querySelector(`.xroom[data-x="${id}"]`);
  assert.strictEqual(row(HALL).querySelector("select").value, "unlimited");
  assert(!row(HALL).querySelector(".xhot").hidden && row(OFFICE).querySelector(".xhot").hidden);
  assert.strictEqual(row(OFFICE).querySelector(".xown input").value, "18.0");
  d.querySelector(".cancel").click();
  assert(!c.shadowRoot.querySelector(".dlg") && !calls.length);

  tile(c, LIVING).querySelector(".xalert").click();
  d = c.shadowRoot.querySelector(".dlg");
  [HALL, OFFICE].forEach((id) => change(row(id).querySelector(".xon"), false));
  change(d.querySelector(".xwarn"), false);
  d.querySelector(".save").click();
  assert.deepStrictEqual(JSON.parse(JSON.stringify(calls[0][2])), { entity_id: LIVING, rooms: {}, warn: false });

  const quiet = render(tooSmall(null, { rooms: {}, warn: false }));
  assert(!tile(quiet, LIVING).querySelector(".xalert"));
  assert(/Excess heat goes to ?no room/.test(text(open(quiet, LIVING))));
});

test("a room without a maximum says so, and the alert's link brings its room into view (#509)", () => {
  const h = tooSmall();
  const hall = h.states[HALL].attributes;
  const since = new Date().toISOString();
  Object.assign(hall, { role: "takes_excess_heat", excess_heat: { since, until: null, for: ["Office"], up_to: null } });
  hall.decision = { reason: "schedule", preset: null, params: {}, adjustments: ["takes_excess_heat"] };
  const seen = [];
  w.HTMLElement.prototype.scrollIntoView = function () {
    seen.push(this.dataset.room);
  };
  w.location.hash = "#excess";
  const c = render(h);
  assert.deepStrictEqual(seen, [LIVING]);
  assert.strictEqual(w.location.hash, "");
  delete w.HTMLElement.prototype.scrollIntoView;
  assert(text(tile(c, HALL)).includes("Warms up without a maximum · too much heat for Office"));
  assert(text(open(c, HALL)).includes("as you chose, without a maximum"));
});

test("the settings rows of the room window are buttons for who may change them", () => {
  const h = fullHouse();
  h.states[LIVING].attributes.schedule = Array.from({ length: 7 }, () => [{ time: "00:00", preset: "warm" }]);
  const c = render(h);
  const rows = (d) => [...d.querySelectorAll(".oset")].map((b) => [b.tagName, b.dataset.act]);
  assert.deepStrictEqual(rows(open(c, LIVING)), [
    ["BUTTON", "edit"],
    ["BUTTON", "schedule"],
  ]);
  c.shadowRoot.querySelector(".oset[data-act='schedule'] .n").click();
  assert(c.shadowRoot.querySelector(".dlg .edgrid"), "the schedule editor");
  c._closeDialog();
  open(c, LIVING).querySelector(".oset[data-act='edit']").click();
  assert.strictEqual(w.location.pathname, `/config/integrations/integration/${INT}`);
  h.user = { is_admin: false };
  c.hass = h;
  assert.deepStrictEqual(rows(open(c, LIVING)), [["BUTTON", "schedule"]], "only admins can edit the room");
});

test("a tap on any device of a tile opens the room window, never a valve's thermostat", () => {
  const h = fullHouse();
  h.states["sensor.living_temp"].state = "20.9"; // differs from the big number, so it has its own line
  const c = render(h);
  const info = events(c, "hass-more-info");
  const count = tile(c, LIVING).querySelectorAll(".odev").length;
  assert.strictEqual(count, 4);
  for (let i = 0; i < count; i++) {
    tile(c, LIVING).querySelectorAll(".odev .n")[i].click();
    assert(c.shadowRoot.querySelector(".odetail"), `device ${i}`);
    c._closeDialog();
  }
  c.shadowRoot.querySelector('[data-act="winner"]').click();
  const d = c.shadowRoot.querySelector(".odetail");
  assert(text(d).includes("Living Room"), "the status line opens the room that drives the boiler");
  d.querySelectorAll(".odev:not(.oset) .n").forEach((el) => el.click());
  assert.deepStrictEqual(
    info.map((x) => x.entityId),
    ["sensor.living_temp", "binary_sensor.door"],
    "in the window only sensors open, not the valves",
  );
});

test("a tap on the temperature sets the room's target", () => {
  const h = fullHouse();
  const calls = [];
  h.callService = (...x) => calls.push(x);
  h.states[HALL].attributes.schedule_state = "none";
  const c = render(h);
  tile(c, LIVING).querySelector(".otemps b").click();
  const d = c.shadowRoot.querySelector(".dlg");
  assert(!d.classList.contains("odetail") && text(d).includes("Keep this until"), text(d));
  d.querySelector(".dv input").value = "22";
  d.querySelector(".set").click();
  assert.strictEqual(calls.length, 1);
  assert.deepStrictEqual(calls[0].slice(0, 2), [INT, "set_override"]);
  assert.strictEqual(calls[0][2].entity_id, LIVING);
  assert.strictEqual(calls[0][2].temperature, 22);
  assert(!c.shadowRoot.querySelector(".dlg"));
  tile(c, HALL).querySelector(".otemps").click();
  assert(c.shadowRoot.querySelector(".odetail"), "no schedule yet: the window says why");
});

test("the pump turns apart from the flame, and is left out without a signal", () => {
  const h = fullHouse();
  const c = render(h);
  const pump = $(c, "pump");
  const look = () => [pump.classList.contains("on"), $(c, "burner").classList.contains("on")];
  const set = (id, state) => {
    h.states[id] = st(state);
    c.hass = h;
  };
  assert.deepStrictEqual(look(), [true, true]);
  const svg = pump.firstElementChild;
  set("binary_sensor.flame", "off");
  assert.deepStrictEqual(look(), [true, false], "pumps on without the flame");
  assert.strictEqual(pump.getAttribute("aria-label"), "Pumping to the rooms");
  assert.strictEqual(pump.firstElementChild, svg, "the running animation is not restarted");
  set("binary_sensor.flame", "on");
  set("binary_sensor.dhw", "on");
  assert.deepStrictEqual(look(), [false, true], "hot water: nothing goes to the rooms");
  set("binary_sensor.dhw", "off");
  set("binary_sensor.ch", "off");
  assert.strictEqual(pump.getAttribute("aria-label"), "Not pumping to the rooms");
  set("binary_sensor.ch", "unavailable");
  assert.strictEqual(pump.style.display, "none");
  assert.strictEqual($(render(minimalHouse()), "pump").style.display, "none", "no signal: no icon");
});

test("Boiler PID opens its Kp, Ki and Kd", () => {
  const h = fullHouse();
  const calls = [];
  h.callService = (...x) => calls.push(x);
  Object.assign(h.states["sensor.winner"].attributes.boiler_entities, { kp: "number.kp", ki: "number.ki" });
  h.states["number.kp"] = st(1.75, { min: 0, max: 6 });
  h.states["number.ki"] = st(0.0075, { min: 0, max: 0.05 });
  const c = render(h);
  const open = () => {
    $(c, "fact-mode").click();
    return c.shadowRoot.querySelector(".dlg");
  };
  const type = (input, value) => {
    input.value = value;
    input.dispatchEvent(new w.Event("input"));
  };
  let d = open();
  assert(text(d).includes("Boiler PID") && !text(d).includes("Kd"), text(d));
  const [kp, ki] = d.querySelectorAll("input");
  assert.deepStrictEqual([kp.value, ki.value], ["1.75", "0.0075"]);
  type(kp, "9");
  assert(d.querySelector(".save").disabled, "above the maximum");
  type(kp, "");
  assert(d.querySelector(".save").disabled, "empty");
  type(kp, "1.75");
  type(ki, "0.008");
  d.querySelector(".save").click();
  assert.deepStrictEqual(
    calls.map((x) => JSON.stringify(x.slice(0, 3))),
    ['["number","set_value",{"entity_id":"number.ki","value":0.008}]'],
    "only what changed",
  );
  assert(!c.shadowRoot.querySelector(".dlg"));
  h.user.is_admin = false;
  c.hass = h;
  d = open();
  assert(d.querySelector("input").disabled && !d.querySelector(".save"), "read only without admin rights");
  d.querySelector(".cancel").click();
  assert(!c.shadowRoot.querySelector(".dlg"));
});

test("PID settings elsewhere: the thermostat's device, or the integration for Flow PID", () => {
  const h = fullHouse();
  h.states["climate.boiler"] = st("heat");
  h.entities["climate.boiler"] = { platform: "esphome", device_id: "esp" };
  const c = render(h);
  const info = events(c, "hass-more-info");
  $(c, "fact-mode").click();
  assert.strictEqual(w.location.pathname, "/config/devices/device/esp");
  h.user.is_admin = false;
  c.hass = h;
  $(c, "fact-mode").click();
  assert.deepStrictEqual(
    info.map((x) => x.entityId),
    ["climate.boiler"],
  );
  h.states[LIVING].attributes.flow = { request: 46, p: 31, i: 15, sets_the_flow: true };
  c.hass = h;
  assert(!$(c, "fact-mode").dataset.act, "the integration's settings are for administrators");
  h.user.is_admin = true;
  c.hass = h;
  $(c, "fact-mode").click();
  assert.strictEqual(w.location.pathname, `/config/integrations/integration/${INT}`);
  assert(!$(render(minimalHouse()), "fact-mode").dataset.act, "an on/off heat source has no PID");
});

test("room window: the chain, the paragraph, readiness, and it follows the live state", () => {
  const h = fullHouse();
  const c = render(h);
  const d = open(c, LIVING);
  const steps = [...d.querySelectorAll(".ostep")].map(text);
  assert.deepStrictEqual(steps, [
    "1 · Target21°Warm from the schedule, until 20:00.",
    "2 · Need0.4° shortIt needs the most heat, so it drives the boiler.",
    "3 · Asks for waterHeatThe boiler's thermostat works out how warm the water must be.",
    "4 · Water in → out52° → 42°Measured at the boiler: every room gets the same water.",
  ]);
  assert(text(d).includes("Living Room is 20.6° and its target is 21°. Warm from the schedule, until 20:00."));
  assert(text(d).includes("Ready: stays warm with water of 42°."), "found by room id, not by name");
  h.states["binary_sensor.dhw"] = st("on");
  h.states[LIVING] = st("heat", { ...h.states[LIVING].attributes, current_temperature: 20.1 });
  c.hass = h;
  assert(text(d).includes("0.9° short") && text(d).includes("The boiler makes hot water first."), text(d));
  c._closeDialog();
  const office = text(open(c, OFFICE));
  assert(office.includes("Radiator too small for water of 45°: it would need 1.6 times the output."));
  assert(office.includes("An estimate: not tested below 0° outside yet."));
  assert(text(open(c, HALL)).includes("Not enough measurements yet."));
  h.states["binary_sensor.dhw"] = st("off");
  c.hass = h;
  assert(text(open(c, HALL)).includes("The floor pump is off."));
});

test("why a room has its target, for every reason", () => {
  const h = fullHouse();
  const c = render(h);
  const why = (reason, params = {}, preset = null) => {
    h.states[OFFICE] = room("Office", 19, 20, { role: "calls_for_heat", decision: { reason, params, preset } });
    c.hass = h;
    return open(c, OFFICE).querySelector(".ostep p").textContent;
  };
  const at = "2026-12-23T17:30:00";
  assert.strictEqual(why("override", { until: at }), "Changed by hand, until 17:30.");
  assert.strictEqual(why("manual", { until: null }), "Changed by hand, until you change it.");
  assert.strictEqual(why("frost_guard", { off_temperature: 10 }), "Off, but it heats to 10° against frost.");
  assert.strictEqual(why("away_eco", { eco_temperature: 15 }), "Everyone is away: lowered to 15°.");
  assert.strictEqual(why("comfort_time", { at }), "Started early, to be warm at 17:30.");
  assert.strictEqual(why("schedule", {}), "Target from the schedule.");
  const plain = "bypass off window paused away preset_off sun_assist scheduling_off no_schedule suspended";
  const texts = `${plain} schedules_blocked`.split(" ").map((r) => why(r));
  assert(texts.every(Boolean) && new Set(texts).size === texts.length, texts.join(" | "));
  assert.strictEqual(why("something_new"), "");
});

test("Flow from the integration: each room's request and the flow asked for", () => {
  const h = fullHouse();
  h.states["sensor.winner"].attributes.boiler_entities.flow_setpoint = "number.asked";
  h.states["number.asked"] = st(46);
  h.states[LIVING].attributes.flow = { request: 46.2, p: 31, i: 15.2, sets_the_flow: true };
  h.states[OFFICE].attributes.flow = { request: 31, p: 31, i: 0, sets_the_flow: false };
  h.states[HALL].attributes.flow = { request: 0, p: 0, i: 0, sets_the_flow: false };
  const c = render(h);
  assert(text($(c, "facts")).includes("Flow PID"));
  assert(text($(c, "blines")).includes("Flow asked46°"));
  assert(text(tile(c, LIVING)).includes("Flow request46° · sets the flow"));
  assert(text(tile(c, OFFICE)).includes("Flow request31°"));
  assert(text(tile(c, HALL)).includes("Flow request—"));
  assert(text(open(c, LIVING)).includes("31° for the gap now, 15° built up while short."));
  assert(text(open(c, OFFICE)).includes("Another room asks for warmer water."));
  assert(text(open(c, HALL)).includes("Asks for no water now."));
});

test("off room, no water sensors, closed valves and a room that never starts the boiler", () => {
  const h = fullHouse();
  h.states[OFFICE] = room("Office", 19, 20, { role: "off", decision: { reason: "off", params: {} } }, "off");
  h.states[HALL] = room("Hallway", 17, 19, { role: "waiting", drives_heat_source: false });
  h.states["climate.trv_a"].attributes.valve_position = 10;
  h.states["sensor.flow"] = st("unknown");
  const c = render(h);
  assert(text(tile(c, OFFICE)).includes("→ Off"));
  assert(text(open(c, OFFICE)).includes("Office is 19° and off."));
  assert(text(open(c, HALL)).includes("it waits until another room heats"));
  assert(text(open(c, HALL)).includes("No sensor for the water temperature."));
  assert(text(open(c, LIVING)).includes("Every valve in this room is closed."));
  h.states["binary_sensor.ch"] = st("off");
  h.states["binary_sensor.flame"] = st("off");
  c.hass = h;
  assert(text(open(c, HALL)).includes("The boiler isn't running for the rooms."));
});

test("as a panel of Home Assistant: no setConfig, a menu button on a narrow screen", () => {
  const c = new Card();
  w.document.body.appendChild(c);
  const menu = events(c, "hass-toggle-menu");
  c.narrow = false;
  c.hass = fullHouse();
  c.panel = { config: { _panel_custom: { name: "cloudless-overview-card" }, title: "Cloudless" } };
  c.hass = fullHouse();
  assert(c.hasAttribute("panel"));
  assert.strictEqual(text($(c, "title")), "Cloudless");
  assert.strictEqual(c._own._panel_custom, undefined);
  assert.strictEqual(text($(c, "winner")), "Living Room");
  assert(!$(c, "menu").classList.contains("show"));
  c.narrow = true;
  assert($(c, "menu").classList.contains("show"));
  $(c, "menu").click();
  assert.strictEqual(menu.length, 1);
});

test("shadow mode note, a chosen list of rooms, no rooms", () => {
  const h = fullHouse();
  h.states[LIVING].attributes.shadow = true;
  const c = render(h, { thermostats: [OFFICE] });
  assert($(c, "shadown").classList.contains("show"));
  assert.strictEqual(c.shadowRoot.querySelectorAll(".otile").length, 1);
  assert.strictEqual(text($(c, "winner")), "Living Room", "the header speaks for the whole house");
  const none = render({ states: {}, entities: {} });
  assert(text($(none, "rooms")).includes("No rooms found"));
});

test("Dutch, and names are escaped", () => {
  const h = fullHouse();
  h.language = "nl";
  h.states[OFFICE].attributes.friendly_name = "<img src=x>";
  const c = render(h);
  assert(text(tile(c, LIVING)).includes("Stuurt de ketel aan"));
  assert(text($(c, "facts")).includes("Buiten"));
  assert(text(open(c, LIVING)).includes("Wat er gebeurt"));
  assert(!c.shadowRoot.querySelector("img"));
  h.language = "en";
  c.hass = h;
  assert(text(tile(c, LIVING)).includes("Drives the boiler"), "follows a language change");
});

/* Areas and floors: the Living Room by its own area, the Office by its device, the Hallway by its sensor. */
function withFloors(h, levels = { attic: 2, first: 1, ground: 0 }) {
  h.floors = {};
  h.areas = {};
  for (const [id, level] of Object.entries(levels)) {
    h.floors[id] = { floor_id: id, name: `The ${id} <b>`, level };
    h.areas[`a_${id}`] = { area_id: `a_${id}`, floor_id: id };
  }
  h.states["sensor.gone"] = st(19.8);
  h.entities[LIVING].area_id = "a_ground";
  h.entities[OFFICE].device_id = "d2";
  h.devices.d2 = { area_id: "a_first" };
  h.entities["sensor.gone"] = { area_id: "a_first" };
  h.entities["climate.trv_attic"] = { area_id: "a_attic" };
  h.entities["binary_sensor.ch"] = { area_id: "a_attic" };
  return h;
}
const cellsOf = (el) => [...el.children].map((x) => x.dataset.room || (x.id === "oboiler" ? "boiler" : "?"));
const rowsOf = (c) => [...c.shadowRoot.querySelectorAll(".orow")].map(cellsOf);
const looseOf = (c) => cellsOf(c.shadowRoot.querySelector(".oloose .orooms"));
const isHouse = (c) => !!c.shadowRoot.querySelector(".ohouse");
function resize(c, width) {
  Object.defineProperty($(c, "sys"), "clientWidth", { value: width, configurable: true });
  c._resized();
}

test("house layout: rooms on their floor, the boiler where it hangs", () => {
  w.localStorage.clear();
  const c = render(withFloors(fullHouse()));
  resize(c, 1200);
  assert(isHouse(c), "a house as soon as there are floors");
  assert.deepStrictEqual(rowsOf(c), [["boiler", ATTIC], [HALL, OFFICE], [LIVING]]);
  assert(!c.shadowRoot.querySelector(".oloose"));
  assert.deepStrictEqual(
    [...c.shadowRoot.querySelectorAll(".ofname")].map(text),
    ["The attic <b>", "The first <b>", "The ground <b>"],
    "names are escaped",
  );
  assert(c.shadowRoot.querySelector(".oupper.sloped .ofloor.loft"), "two cells fit under the roof");
  assert(c.shadowRoot.querySelectorAll(".orow")[2].classList.contains("wide"));
  assert(tile(c, LIVING).classList.contains("flows") && !tile(c, HALL).classList.contains("flows"));
  assert(text(open(c, LIVING)).includes("What happens"), "a tap still opens the room");
});

test("house layout: the integration's own device says where the boiler is", () => {
  const h = withFloors(fullHouse());
  h.entities["sensor.winner"].device_id = "sys";
  h.devices.sys = { area_id: "a_ground" };
  assert.deepStrictEqual(rowsOf(render(h)), [[ATTIC], [HALL, OFFICE], ["boiler", LIVING]]);
});

test("house layout: a basement, and a boiler nobody placed", () => {
  const h = withFloors(fullHouse(), { ground: -1, attic: 1, first: 0 });
  delete h.entities["binary_sensor.ch"];
  const c = render(h);
  assert.deepStrictEqual(rowsOf(c), [[ATTIC], ["boiler", HALL, OFFICE], [LIVING]], "not in the basement");
  const ground = c.shadowRoot.querySelector(".oground");
  assert(ground.nextElementSibling.classList.contains("below"), "the ground is above the basement");
  assert(c.shadowRoot.querySelector(".ohouse").lastElementChild.classList.contains("oslab"));
  const only = withFloors(fullHouse(), { ground: -1 });
  assert.deepStrictEqual(rowsOf(render(only)), [["boiler", LIVING]], "a basement is all there is");
});

test("house layout: without levels Home Assistant's own order counts", () => {
  const h = withFloors(fullHouse(), { ground: null, first: 3, attic: 1 });
  assert.deepStrictEqual(rowsOf(render(h)), [[LIVING], [HALL, OFFICE], ["boiler", ATTIC]]);
});

test("house layout: rooms without a floor wait under the house", () => {
  const h = withFloors(fullHouse(), { ground: 0, first: 1 });
  const c = render(h);
  assert.deepStrictEqual(rowsOf(c), [
    [HALL, OFFICE],
    ["boiler", LIVING],
  ]);
  assert.deepStrictEqual(looseOf(c), [ATTIC]);
  $(c, "act-areas").click();
  assert.strictEqual(w.location.pathname, "/config/areas/dashboard");
  h.user = { is_admin: false };
  c.hass = { ...h };
  assert(!$(c, "act-areas"), "only an administrator can set areas");
  // It moves in when its area gets a floor
  c.hass = withFloors(h);
  assert.deepStrictEqual(rowsOf(c)[0], ["boiler", ATTIC]);
});

test("house layout: rows follow the width, one room per row on a phone", () => {
  const h = withFloors(fullHouse(), { ground: 0 });
  for (const id of [OFFICE, HALL, ATTIC]) h.entities[id].area_id = "a_ground";
  const c = render(h, { layout: "house" });
  const counts = () => rowsOf(c).map((r) => r.length);
  resize(c, 1600);
  assert.deepStrictEqual(counts(), [5]);
  resize(c, 1000);
  assert.deepStrictEqual(counts(), [3, 2]);
  assert.strictEqual(c.shadowRoot.querySelectorAll(".oslab.inner").length, 1, "no slab inside a floor");
  const el = tile(c, LIVING);
  resize(c, 360);
  assert.deepStrictEqual(counts(), [1, 1, 1, 1, 1]);
  assert(c.shadowRoot.querySelector(".ohouse.narrow"));
  assert.strictEqual(tile(c, LIVING), el, "the tiles themselves stay");
  resize(c, 0);
  assert.strictEqual(counts().length, 5, "hidden: nothing changes");
});

/* Pipes (#412). jsdom has no layout, so these are the places of a small one: tiles 300 wide in two columns,
   rows 200 apart. */
function withPlaces(c, single = false) {
  const root = c.shadowRoot;
  const rect = (left, top, width, height) => ({ left, top, right: left + width, bottom: top + height });
  const put = (el, r) => (el.getBoundingClientRect = () => r);
  put($(c, "sys"), rect(0, 0, 900, 900));
  put($(c, "oboiler"), rect(0, 0, 220, 300));
  const rows = root.querySelectorAll(".orow");
  if (rows.length) {
    put(root.querySelector(".ofloor"), rect(14, 0, 870, 180));
    put($(c, "bstate"), rect(80, 80, 60, 20));
    rows.forEach((row, i) => [...row.children].forEach((el, k) => put(el, rect(60 + 400 * k, 200 * i, 390, 170))));
    root.querySelectorAll(".oslab").forEach((el, i) => put(el, rect(14, 200 * i + 178, 870, 22)));
  } else {
    put($(c, "rooms"), rect(240, 0, 660, 900));
    Object.defineProperty($(c, "rooms"), "clientWidth", { value: single ? 400 : 660, configurable: true });
    const col = single ? 1 : 2;
    [...root.querySelectorAll(".otile")].forEach((el, i) =>
      put(el, rect(270 + 310 * (i % col), 46 + 200 * Math.floor(i / col), 300, 150)),
    );
  }
  c.hass = { ...c.hass };
  return c;
}
const pipes = (c, sel = "i") => [...c.shadowRoot.querySelectorAll(`.opipes ${sel}`)];
const box = (el) => ["left", "top", "width", "height"].map((k) => parseInt(el.style[k], 10) || 0);
const tiled = (h) => withPlaces(render(h, { layout: "tiles" }));

test("pipes in the tiles: water up to the last room it flows to, grey beyond", () => {
  const c = tiled(fullHouse()); // Living Room and Office flow; the Hallway's pump is off, the Attic's TRV is gone
  const order = [...c.shadowRoot.querySelectorAll(".otile")].map((x) => x.dataset.room);
  assert.deepStrictEqual(order, [ATTIC, HALL, LIVING, OFFICE]);
  // Row 1: from the boiler's side to the shaft, then on to the Attic (an unknown valve counts as open)
  const main = pipes(c, "i.supply.h.on").map(box);
  assert.deepStrictEqual(main[0], [220, 16, 81, 0], "to the Attic's riser");
  assert.deepStrictEqual(pipes(c, "i.supply.h:not(.on)").map(box), [[296, 16, 315, 0]], "on to the Hallway");
  assert.deepStrictEqual(
    pipes(c, "i.supply.v:not(.on)").map(box),
    [
      [606, 16, 0, 42],
      [366, 216, 0, 42],
    ],
    "the Hallway's riser, and that of the Living Room's closed valve",
  );
  // The shaft goes down to row 2, the return lies 9 px next to it
  assert(
    pipes(c, "i.supply.v.on")
      .map(box)
      .some((x) => String(x) === "244,16,0,205"),
  );
  assert(
    pipes(c, "i.return.v.on")
      .map(box)
      .some((x) => String(x) === "253,25,0,205"),
  );
  assert.deepStrictEqual(pipes(c, "span").map(text), ["Flow 52°", "Return 42°"]);
  assert.strictEqual(c._pipes.getAttribute("aria-hidden"), "true");
  // Two valves: two radiators, one of them closed
  const heaters = pipes(c, ".oheater").map((x) => [...box(x).slice(0, 3), x.classList.contains("on")]);
  assert.deepStrictEqual(heaters.slice(2, 4), [
    [284, 254, 62, true],
    [354, 254, 62, false],
  ]);
  assert.strictEqual(heaters.length, 5);
});

test("pipes: the return runs back to the boiler", () => {
  const c = tiled(fullHouse());
  assert(pipes(c, "i.supply.h.on").every((x) => !x.classList.contains("back")));
  assert(pipes(c, "i.return.h.on").every((x) => x.classList.contains("back")));
});

test("pipes stand still for hot water, a fault, an idle or an offline boiler", () => {
  const cases = {
    "hot water": { "binary_sensor.dhw": st("on") },
    fault: { "binary_sensor.fault": st("on") },
    idle: { "binary_sensor.ch": st("off"), "binary_sensor.flame": st("off") },
    offline: { "binary_sensor.ch": st("unavailable") },
  };
  for (const [name, states] of Object.entries(cases)) {
    const h = fullHouse();
    Object.assign(h.states, states);
    const c = tiled(h);
    assert(pipes(c).length > 0, name);
    assert.strictEqual(pipes(c, ".on").length, 0, name);
  }
});

test("pipes follow the valves: closed at 10 % or lower, and the floor pump", () => {
  const h = fullHouse();
  h.states["climate.trv_a"].attributes.valve_position = 10;
  const c = tiled(h);
  const riser = (left) => pipes(c, "i.supply.v").find((x) => String(box(x).slice(0, 2)) === `${left},216`);
  assert(!riser(296).classList.contains("on"), "both Living Room valves are closed");
  h.states["climate.trv_a"] = st("heat", { valve_position: 11 });
  c.hass = { ...h };
  assert(riser(296).classList.contains("on") && !riser(366).classList.contains("on"), "each radiator its own valve");
  h.states["climate.trv_b"] = st("heat", { hvac_action: "heating" });
  h.states["switch.pump"] = st("on");
  c.hass = { ...h };
  assert(riser(296).classList.contains("on"));
  assert.strictEqual(pipes(c, "i:not(.on)").length, 0, "with the Hallway's pump on, water flows everywhere");
});

test("pipe colours: red supply, blue return, deeper with the temperature", () => {
  const h = fullHouse();
  const c = tiled(h);
  const deep = (el, kind) => el.shadowRoot.querySelector("ha-card").style.getPropertyValue(`--${kind}-deep`);
  const shades = (kind, id, temps) =>
    temps.map((t) => {
      h.states[id] = st(t);
      c.hass = { ...h };
      return deep(c, kind);
    });
  const supply = shades("supply", "sensor.flow", [15, 25, 30, 35, 40, 45, 60, "unavailable"]);
  assert.deepStrictEqual(supply, ["0%", "0%", "25%", "50%", "75%", "100%", "100%", "50%"]);
  const back = shades("return", "sensor.return", [15, 20, 25, 30, 35, 40, 50, "unavailable"]);
  assert.deepStrictEqual(back, ["100%", "100%", "75%", "50%", "25%", "0%", "0%", "50%"]);
  assert.strictEqual(text($(c, "legend")), "FlowReturnStripes: water flowsNo flow", "no scale without sensors");
  const full = tiled(fullHouse());
  assert(text($(full, "legend")).startsWith("Flow: hotter is deeper redReturn: cooler is deeper blue"));
  const m = tiled(minimalHouse());
  assert(pipes(m, "i.on").length > 0, "a switch that is on still sends water");
  assert.strictEqual(pipes(m, "span").length, 0, "no temperatures to name");
  const none = fullHouse();
  for (const id of [LIVING, OFFICE, HALL, ATTIC]) delete none.states[id];
  for (const id of [LIVING, OFFICE, HALL, ATTIC]) delete none.entities[id];
  const e = render(none);
  assert.strictEqual(text($(e, "legend")) + pipes(e).length, "0", "no rooms, no pipes");
});

test("one tile per row: the mains run into each tile, under its radiators", () => {
  const c = withPlaces(render(fullHouse(), { layout: "tiles" }), true);
  assert($(c, "sys").classList.contains("single"));
  assert.deepStrictEqual(box(pipes(c, "i.supply.h.on")[0]), [220, 82, 81, 0], "from the boiler into the first tile");
  assert.strictEqual(pipes(c, "span").length, 0);
  // The boiler above the tiles: its pipe comes down from it
  $(c, "oboiler").getBoundingClientRect = () => ({ left: 0, right: 900, top: -340, bottom: -40 });
  c.hass = { ...c.hass };
  assert.deepStrictEqual(pipes(c, "i.supply.v.on").map(box)[0], [244, -40, 0, 127]);
});

test("pipes in the house: through the floors, a shaft on the left, a radiator per valve", () => {
  w.localStorage.clear();
  const h = withFloors(fullHouse());
  const c = render(h);
  resize(c, 1200);
  withPlaces(c); // [boiler, Attic], [Hallway, Office], [Living Room]
  assert.strictEqual(pipes(c, ".oheater").length, 5, "none for the boiler");
  assert.strictEqual(pipes(c, ".oheater.loop").length, 1, "the Hallway has a floor pump");
  assert.strictEqual(pipes(c, ".oheater.on").length, 3);
  const wet = pipes(c, "i.supply.on").map((x) => String(box(x)));
  assert(wet.includes("103,104,0,83"), `down from the boiler: ${wet.join(" ")}`);
  assert(wet.includes("40,182,68,0"), "to the shaft");
  assert(wet.includes("40,182,0,405"), "down the shaft to the ground floor");
  assert(wet.includes("40,582,281,0"), "to the Living Room's open valve");
  assert.strictEqual(
    pipes(c, "i.supply.v:not(.on)").length,
    2,
    "only the Hallway's own pipe and the closed valve's are dry",
  );
  $(c, "layout").click();
  withPlaces(c);
  assert.strictEqual(pipes(c, ".oheater").length, 5, "the same in the tiles");
  $(c, "layout").click();
  assert.strictEqual(pipes(c, ".oheater").length, 5);
});

test("radiators get narrower in a room with many valves, and stay inside it", () => {
  const h = fullHouse();
  const c = tiled(h);
  const inLiving = () =>
    pipes(c, ".oheater")
      .map(box)
      .filter(([x, y]) => y === 254 && x < 580);
  const valves = (n) => {
    const trvs = Array.from({ length: n }, () => "climate.trv_a");
    const s = h.states[LIVING];
    h.states[LIVING] = st("heat", { ...s.attributes, devices: { ...s.attributes.devices, trvs } });
    c.hass = { ...h };
    return inLiving();
  };
  for (const n of [1, 3, 6]) {
    const all = valves(n);
    assert.strictEqual(all.length, n);
    all.forEach(([x, , width], i) => {
      assert(x >= 284 && x + width <= 556, `${n}: ${x} + ${width}`);
      if (i) assert(x >= all[i - 1][0] + all[i - 1][2] + 8, "no overlap");
    });
  }
  assert(valves(20).length < 20, "never more than fit");
});

test("pipes are measured only after a change of size or layout", () => {
  const seen = { observed: new Set(), run: null };
  w.ResizeObserver = class {
    constructor(run) {
      seen.run = run;
    }
    observe(el) {
      seen.observed.add(el);
    }
    disconnect() {
      seen.observed.clear();
    }
  };
  const c = render(fullHouse(), { layout: "tiles" });
  delete w.ResizeObserver;
  assert.strictEqual(seen.observed.size, 6, "the whole, the boiler and four tiles");
  let count = 0;
  $(c, "sys").getBoundingClientRect = () => {
    count++;
    return { left: 0, top: 0, right: 900, bottom: 900 };
  };
  c.hass = { ...c.hass };
  assert.strictEqual(count, 0, "a new state measures nothing");
  Object.defineProperty($(c, "sys"), "clientWidth", { value: 900, configurable: true });
  seen.run();
  assert.strictEqual(count, 1);
});

test("the layout switch is remembered on this device, until the card's setting changes", () => {
  w.localStorage.clear();
  const plain = render(fullHouse());
  assert(!isHouse(plain), "tiles without floors");
  $(plain, "layout").click();
  assert.deepStrictEqual(rowsOf(plain).flat(), ["boiler", ATTIC, HALL, LIVING, OFFICE], "one floor with every room");
  assert(text(plain.shadowRoot.querySelector(".oloose")).includes("doesn't know your floors yet"));
  assert(isHouse(render(fullHouse())), "a new card on this device");
  assert(!isHouse(render(fullHouse(), { layout: "tiles" })), "the card's setting was changed");
  w.localStorage.clear();

  const h = withFloors(fullHouse());
  const c = render(h);
  assert.strictEqual($(c, "layout").title, "Show as tiles");
  $(c, "layout").click();
  assert(!isHouse(c));
  assert.strictEqual($(c, "layout").title, "Show as a house");
  assert.deepStrictEqual(cellsOf($(c, "sys"))[0], "boiler");
  assert.strictEqual($(c, "rooms").children.length, 4);
  assert(!isHouse(render(h)));
  w.localStorage.setItem("cloudless-overview-layout", "{broken");
  assert(isHouse(render(h)), "unreadable: as if nothing was chosen");
  w.localStorage.clear();
});

test("a phone starts with the tiles, unless the house was chosen or set", () => {
  w.localStorage.clear();
  const h = withFloors(fullHouse());
  const c = render(h);
  const at = (width) => {
    resize(c, width);
    return isHouse(c) ? "house" : "tiles";
  };
  assert.strictEqual(at(700), "house");
  assert.strictEqual(at(360), "tiles");
  assert.strictEqual($(c, "layout").title, "Show as a house");
  assert.strictEqual(at(900), "tiles", "a phone on its side");
  assert.strictEqual(at(360), "tiles");
  assert.strictEqual(at(960), "house", "a window made wide again");
  assert.strictEqual(at(360), "tiles");
  $(c, "layout").click();
  assert(isHouse(c), "the button wins");
  assert.strictEqual(at(900), "house");
  assert.strictEqual(at(360), "house");
  w.localStorage.clear();
  const set = render(h, { layout: "house" });
  resize(set, 360);
  assert(isHouse(set), "the card's setting wins");
});

test("a link to the documentation in both layouts, for everyone", () => {
  const h = withFloors(fullHouse());
  h.user = { is_admin: false };
  const c = render(h);
  const page = "https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/docs/overview-card.md";
  assert.strictEqual($(c, "help").href, `${page}#the-house`, "also when every room has a floor");
  assert.strictEqual(text($(c, "help")), "Room on the wrong floor? How to set it up");
  $(c, "layout").click();
  assert.strictEqual($(c, "help").href, page);
  assert.strictEqual(text($(c, "help")), "About this overview");
  w.localStorage.clear();
});

test("the layout switch without storage lasts until a reload", () => {
  const real = Object.getOwnPropertyDescriptor(w, "localStorage");
  Object.defineProperty(w, "localStorage", { configurable: true, get: () => assert.fail("blocked") });
  try {
    const c = render(withFloors(fullHouse()));
    $(c, "layout").click();
    c.hass = withFloors(fullHouse());
    assert(!isHouse(c));
  } finally {
    Object.defineProperty(w, "localStorage", real);
  }
});

test("card picker entry and its editor", () => {
  assert(w.customCards.some((x) => x.type === "cloudless-overview-card"));
  const ed = Card.getConfigElement();
  const names = ed._schema().map((x) => x.name);
  for (const k of ["layout", "thermostats", "flow_limit", "outdoor", "colors"]) assert(names.includes(k), k);
  for (const k of ["show_off", "history_hours"]) assert(!names.includes(k), k);
  assert.deepStrictEqual({ ...new Card().getGridOptions() }, { columns: "full", rows: "auto" });
  assert.strictEqual(new Card().getCardSize(), 12);
});

console.log(`\n${n} tests passed`);
process.exit(0);
