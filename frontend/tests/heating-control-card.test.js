// Tests for heating-control-card.js in a simulated browser. Run: npm test
const RU = require("../translations/ru.json");
const { JSDOM } = require("jsdom");
const fs = require("fs");
const path = require("path");
const assert = require("assert");

const dom = new JSDOM("<!doctype html><body></body>", { runScripts: "outside-only", pretendToBeVisual: true });
const w = dom.window;
const CARD = path.join(
  __dirname,
  "..",
  "..",
  "custom_components",
  "cloudless_multiroom_thermostat",
  "www",
  "heating-control-card.js",
);
// The source URL lets V8 (and so c8) count coverage on the card file
w.eval(`${fs.readFileSync(CARD, "utf8")}\n//# sourceURL=${require("url").pathToFileURL(CARD).href}`);
const Card = w.customElements.get("heating-control-card");
assert(Card, "registered");

const INT = "cloudless_multiroom_thermostat";
const B = {
  boiler: "binary_sensor.main_thermostat_central_heating_active",
  dhw: "binary_sensor.main_thermostat_domestic_hot_water_active",
  flame: "binary_sensor.diyless_thermostat_flame_on",
  mod: "sensor.thermostat_relative_modulation_level",
  ch: "switch.main_thermostat_central_heating_enabled",
  fault: "binary_sensor.main_thermostat_fault_indication",
  pressure: "sensor.thermostat_water_pressure_in_ch_circuit",
};
const st = (state, attributes = {}) => ({ state: String(state), attributes });

/* Boiler entities: mode "idle", "heating", "pumping", "dhw", "dhw_ch", "offline". */
function boiler(mode = "idle", o = {}) {
  const on = (b) => st(b ? "on" : "off");
  const off = mode === "offline";
  return {
    [B.boiler]: off ? st("unavailable") : on(["heating", "pumping", "dhw_ch"].includes(mode)),
    [B.dhw]: on(mode === "dhw" || mode === "dhw_ch"),
    [B.flame]: off ? st("unavailable") : on(["heating", "dhw", "dhw_ch"].includes(mode)),
    [B.mod]: st(o.mod ?? 40),
    [B.ch]: on(o.ch !== false),
    [B.fault]: on(!!o.fault),
    [B.pressure]: st(o.pressure ?? 1.8),
  };
}

/* A room climate. */
function room(name, cur, tgt, attrs = {}, mode = "heat") {
  return st(mode, {
    friendly_name: name,
    current_temperature: cur,
    temperature: tgt,
    hvac_modes: ["off", "heat"],
    min_temp: 5,
    max_temp: 30,
    target_temp_step: 0.5,
    ...attrs,
  });
}

function hass(states, entities = {}) {
  const calls = [];
  return { states, entities, callService: (d, s, data) => calls.push([d, s, data]), calls };
}
/* Integration rooms: every climate in `rooms` gets the integration platform. */
function intHass(rooms, mode = "idle", o = {}) {
  const entities = Object.fromEntries(Object.keys(rooms).map((id) => [id, { entity_id: id, platform: INT }]));
  return hass({ ...boiler(mode, o), ...rooms, ...(o.extra || {}) }, entities);
}

function render(h, config = {}) {
  const c = new Card();
  w.document.body.appendChild(c);
  c.setConfig(config);
  c.hass = h;
  return c;
}
function read(c) {
  const sr = c.shadowRoot;
  const cls = c._el.card.classList;
  return {
    winner: c._el.winner.textContent,
    sub: c._el.sub.textContent,
    icon: c._el.flame.getAttribute("icon"),
    sched: c._el.sched.classList.contains("show"),
    schedText: c._el.sched.textContent.trim(),
    cls: (k) => cls.contains(k),
    rows: [...sr.querySelectorAll(".row")].map((r) => ({
      name: r.querySelector(".rname").textContent,
      role: r.querySelector(".rtext").textContent,
      icon: r.querySelector(".ricon").getAttribute("icon"),
      cls: (k) => r.classList.contains(k),
      down: r.querySelector(".down").disabled,
    })),
  };
}
const row = (v, name) => v.rows.find((r) => r.name === name);

// One test at a time: async tests share the window (pointerup, timers), so they must not overlap.
let n = 0;
let chain = Promise.resolve();
function test(name, fn) {
  chain = chain.then(async () => {
    await fn();
    n++;
    console.log(`ok ${n} ${name}`);
  });
}

/* ---------------- integration rooms ---------------- */

const HALL = "climate.hallway";
const OFFICE = "climate.office";
const LIVING = "climate.living_room";

test("a button to the overview, only while the menu item is there", () => {
  const h = intHass({ "climate.living": room("Living room", 19, 20) });
  const c = render(h);
  const button = c.shadowRoot.getElementById("house");
  assert(button.hidden, "no menu item, no button");
  h.panels = { "cloudless-overview": {} };
  c.hass = h;
  assert(!button.hidden);
  const real = w.history.pushState;
  const paths = [];
  w.history.pushState = (state, title, path) => paths.push(path);
  button.click();
  w.history.pushState = real;
  assert.deepStrictEqual(paths, ["/cloudless-overview"]);
});

test("waiting room alone: header Not heating, row Waits to heat along, no demand", () => {
  const v = read(
    render(
      intHass({
        [HALL]: room("Hallway", 17.5, 19, { role: "waiting", is_winner: false }),
        [OFFICE]: room("Office", 20.5, 20, { role: "reached", is_winner: false }),
      }),
    ),
  );
  assert.strictEqual(v.winner, "Not heating");
  assert.strictEqual(v.sub, "Boiler idle · Hallway waiting");
  assert.strictEqual(v.icon, "mdi:fire-off");
  assert(!v.cls("burning"));
  const h = row(v, "Hallway");
  assert.strictEqual(h.role, "Waits to heat along");
  assert.strictEqual(h.icon, "mdi:timer-sand");
  assert(h.cls("waiting") && !h.cls("win") && !h.cls("along"));
  assert.strictEqual(row(v, "Office").role, "Reached");
});

test("two waiting rooms: count in the sub line", () => {
  const v = read(
    render(
      intHass({
        [HALL]: room("Hallway", 17.5, 19, { role: "waiting" }),
        [OFFICE]: room("Office", 18, 20, { role: "waiting" }),
      }),
    ),
  );
  assert.strictEqual(v.winner, "Not heating");
  assert.strictEqual(v.sub, "Boiler idle · 2 rooms waiting");
});

test("waiting room heats along once another room wins", () => {
  const v = read(
    render(
      intHass(
        {
          [HALL]: room("Hallway", 17.5, 19, { role: "passenger" }),
          [OFFICE]: room("Office", 18, 20, { role: "winner", is_winner: true, effective_target: 20 }),
        },
        "heating",
      ),
    ),
  );
  assert.strictEqual(v.winner, "Office");
  assert(v.sub.includes("boiler heating"));
  assert.strictEqual(row(v, "Office").role, "Heating");
  const h = row(v, "Hallway");
  assert.strictEqual(h.role, "Heating along");
  assert(h.cls("along") && !h.cls("waiting"));
});

test("passenger while pumping", () => {
  const v = read(
    render(
      intHass(
        {
          [HALL]: room("Hallway", 17.5, 19, { role: "passenger" }),
          [OFFICE]: room("Office", 18, 20, { role: "winner", is_winner: true }),
        },
        "pumping",
      ),
    ),
  );
  assert.strictEqual(row(v, "Office").role, "Pumping");
  assert.strictEqual(row(v, "Hallway").role, "Pumping along");
  assert(!row(v, "Hallway").cls("along"));
});

test("passenger with no boiler activity (switch heat source) still heats along", () => {
  const v = read(
    render(
      intHass({
        [HALL]: room("Hallway", 17.5, 19, { role: "passenger" }),
        [OFFICE]: room("Office", 18, 20, { role: "winner", is_winner: true }),
      }),
    ),
  );
  assert.strictEqual(row(v, "Hallway").role, "Heating along");
});

test("calls_for_heat without a winner: header names it", () => {
  const v = read(
    render(
      intHass({
        [HALL]: room("Hallway", 17.5, 19, { role: "waiting" }),
        [OFFICE]: room("Office", 18, 20, { role: "calls_for_heat" }),
      }),
    ),
  );
  assert.strictEqual(v.winner, "Office calls for heat");
  assert.strictEqual(v.sub, "Boiler idle");
  assert.strictEqual(row(v, "Office").role, "Calls for heat");
  assert.strictEqual(row(v, "Hallway").role, "Waits to heat along");
});

test("role follows the integration, not the card's own target test (eco preset)", () => {
  // Below `temperature`, but at its effective (eco) target: the integration says reached.
  const v = read(
    render(
      intHass(
        {
          [OFFICE]: room("Office", 18, 20, { role: "reached", effective_target: 17 }),
        },
        "heating",
      ),
    ),
  );
  assert.strictEqual(row(v, "Office").role, "Reached");
  assert.strictEqual(v.winner, "All rooms at target");
});

test("a room without a temperature is not at target", () => {
  const rooms = {
    [OFFICE]: room("Office", null, 20, { role: "reached" }),
    [HALL]: room("Hallway", 19, 19, { role: "reached" }),
  };
  const v = read(render(intHass(rooms)));
  assert.strictEqual(row(v, "Office").role, "No reading");
  assert.strictEqual(row(v, "Hallway").role, "Reached");
  assert.strictEqual(v.winner, "Office has no reading");
  rooms[HALL] = room("Hallway", null, 19);
  const both = read(render(intHass(rooms)));
  assert.strictEqual(row(both, "Hallway").role, "No reading", "also without a role from the integration");
  assert.strictEqual(both.winner, "2 rooms have no reading");
  // An off room without a reading says so and counts; a paused one says why it is held
  rooms[OFFICE] = room("Office", null, 20, { role: "off" }, "off");
  rooms[HALL] = room("Hallway", null, 19, { role: "paused", paused_reason: "window" });
  const still = read(render(intHass(rooms)));
  assert.strictEqual(row(still, "Office").role, "No reading");
  assert.strictEqual(row(still, "Hallway").role, "Paused · window open");
  assert.strictEqual(still.winner, "Heating paused");
  rooms[HALL] = room("Hallway", 19, 19, { role: "reached" });
  const off = read(render(intHass(rooms)));
  assert.strictEqual(off.winner, "Office has no reading");
  rooms[OFFICE] = room("Office", 20, 20, { role: "off" }, "off");
  assert.strictEqual(row(read(render(intHass(rooms))), "Office").role, "Off");
});

test("no role attribute: card works it out", () => {
  const v = read(
    render(
      intHass(
        {
          [HALL]: room("Hallway", 17.5, 19),
          [OFFICE]: room("Office", 18, 20, { is_winner: true }),
        },
        "heating",
      ),
    ),
  );
  assert.strictEqual(row(v, "Office").role, "Heating");
  assert.strictEqual(row(v, "Hallway").role, "Heating along");
  const v2 = read(render(intHass({ [HALL]: room("Hallway", 17.5, 19) })));
  assert.strictEqual(row(v2, "Hallway").role, "Calls for heat");
  assert.strictEqual(v2.winner, "All rooms at target");
});

test("unknown role value falls back to the card's own logic", () => {
  const v = read(render(intHass({ [HALL]: room("Hallway", 20, 19, { role: "something_new" }) })));
  assert.strictEqual(row(v, "Hallway").role, "Reached");
});

test("waiting room with the central heating switch off (the integration did that): same as without it", () => {
  const v = read(
    render(
      intHass({ [HALL]: room("Hallway", 17.5, 19, { role: "waiting", drives_heat_source: false }) }, "idle", {
        ch: false,
      }),
    ),
  );
  assert.strictEqual(v.winner, "Not heating");
  assert.strictEqual(v.sub, "Boiler idle · Hallway waiting");
  assert(!v.sched);
});

test("every room paused for away with the switch off: nobody home, no switch note", () => {
  const v = read(
    render(
      intHass(
        {
          [HALL]: room("Hallway", 17, 19, { role: "paused", paused_reason: "away" }),
          [OFFICE]: room("Office", 18, 20, { role: "paused", paused_reason: "away" }),
        },
        "idle",
        { ch: false },
      ),
    ),
  );
  assert.strictEqual(v.winner, "Heating off · nobody home");
  assert(!v.sched);
});

test("window and manual pause with the switch off: Heating paused, no switch note", () => {
  const v = read(
    render(
      intHass(
        {
          [HALL]: room("Hallway", 17, 19, { role: "paused", paused_reason: "window" }),
          [OFFICE]: room("Office", 17, 20, { role: "paused", paused_reason: "manual" }),
        },
        "idle",
        { ch: false },
      ),
    ),
  );
  assert.strictEqual(v.winner, "Heating paused");
  assert(!v.sched);
});

test("a heating room that drives, but the switch is off: Heating off with the switch note", () => {
  const v = read(
    render(
      intHass({ [OFFICE]: room("Office", 18, 20, { role: "calls_for_heat", drives_heat_source: true }) }, "idle", {
        ch: false,
      }),
    ),
  );
  assert.strictEqual(v.winner, "Heating off");
  assert(v.sched);
  assert.strictEqual(v.schedText, "Central heating switch is off");
});

test("a room that only heats along and has reached target, switch off: no switch note", () => {
  const v = read(
    render(
      intHass({ [HALL]: room("Hallway", 19.5, 19, { role: "reached", drives_heat_source: false }) }, "idle", {
        ch: false,
      }),
    ),
  );
  assert(!v.sched);
});

test("a room that only heats along gets a ring, not a filled heat button (2.0.8)", () => {
  const c = render(
    intHass({
      [HALL]: room("Hallway", 19.5, 19, { role: "reached", drives_heat_source: false }),
      [OFFICE]: room("Office", 18, 20, { role: "waiting", drives_heat_source: false }),
      [LIVING]: room("Living Room", 20, 19, { role: "reached", drives_heat_source: true }),
    }),
  );
  const v = read(c);
  assert.strictEqual(row(v, "Hallway").role, "Reached · heats along only");
  assert(row(v, "Hallway").cls("follows") && row(v, "Hallway").cls("heat"));
  assert.strictEqual(row(v, "Office").role, "Waits to heat along");
  assert(row(v, "Office").cls("follows"));
  assert.strictEqual(row(v, "Living Room").role, "Reached");
  assert(!row(v, "Living Room").cls("follows"));
  const hall = [...c.shadowRoot.querySelectorAll(".row")].find(
    (r) => r.querySelector(".rname").textContent === "Hallway",
  );
  assert(hall.querySelector(".mode").title.includes("never starts the boiler"));
  // Off: no ring, just off
  const off = read(
    render(intHass({ [HALL]: room("Hallway", 19.5, 19, { role: "off", drives_heat_source: false }, "off") })),
  );
  assert(!row(off, "Hallway").cls("follows"));
  // One room: the header button mirrors the ring
  const one = render(intHass({ [HALL]: room("Hallway", 19.5, 19, { role: "reached", drives_heat_source: false }) }));
  assert(one._el.hmode.classList.contains("follows"));
});

test("waiting room during hot water: header Hot water", () => {
  const v = read(render(intHass({ [HALL]: room("Hallway", 17.5, 19, { role: "waiting" }) }, "dhw")));
  assert.strictEqual(v.winner, "Hot water");
  assert.strictEqual(v.icon, "mdi:shower-head");
  assert.strictEqual(row(v, "Hallway").role, "Waits to heat along");
});

test("pauses keep their texts, rows editable; all away", () => {
  const v = read(
    render(
      intHass({
        [HALL]: room("Hallway", 17, 19, { role: "paused", paused_reason: "window" }),
        [OFFICE]: room("Office", 17, 20, { role: "paused", paused_reason: "manual" }),
      }),
    ),
  );
  assert.strictEqual(row(v, "Hallway").role, "Paused · window open");
  assert(!row(v, "Hallway").cls("away"));
  assert.strictEqual(row(v, "Office").role, "Paused");
  assert(!row(v, "Hallway").down);
  assert.strictEqual(v.winner, "Heating paused");
  const v2 = read(render(intHass({ [HALL]: room("Hallway", 17, 19, { role: "paused", paused_reason: "away" }) })));
  assert.strictEqual(v2.winner, "Heating off · nobody home");
  const h2 = row(v2, "Hallway");
  assert.strictEqual(h2.role, "Away");
  assert(h2.cls("away") && h2.cls("paused"));
});

test("off room shows Off; only integration climates listed, named after the room", () => {
  const h = intHass({ [HALL]: room("Hallway", 17, 19, { role: "off" }, "off") });
  h.states["climate.virtual_thermostat_attic"] = room("Attic", 15, 18);
  const v = read(render(h));
  assert.deepStrictEqual(
    v.rows.map((r) => r.name),
    ["Hallway"],
  );
  assert.strictEqual(v.rows[0].role, "Off");
  assert.strictEqual(v.winner, "Heating off");
});

test("thermostats list: header speaks for the whole house, rows stay the listed rooms", () => {
  const BED = "climate.master_bedroom";
  const rooms = {
    [LIVING]: room("Living Room", 19.2, 10, { role: "off", is_winner: false }, "off"),
    [BED]: room("Master Bedroom", 16.6, 21, { role: "winner", is_winner: true, effective_target: 21 }),
  };
  const c = render(intHass(rooms, "heating", { mod: 30 }), { thermostats: [LIVING] });
  const v = read(c);
  assert.deepStrictEqual(
    v.rows.map((r) => r.name),
    ["Living Room"],
  );
  assert.strictEqual(v.rows[0].role, "Off");
  assert.strictEqual(v.winner, "Master Bedroom");
  assert.strictEqual(v.sub, "16.6° → 21.0° · boiler heating · 30%");
  assert.strictEqual(v.icon, "mdi:fire");
  assert(v.cls("single"));
  assert.strictEqual(c._winnerEntity, BED);
  // A room that is not listed calls for heat or waits: the header names it too.
  rooms[BED] = room("Master Bedroom", 16.6, 21, { role: "calls_for_heat", is_winner: false });
  assert.strictEqual(read(render(intHass(rooms), { thermostats: [LIVING] })).winner, "Master Bedroom calls for heat");
  rooms[BED] = room("Master Bedroom", 16.6, 21, { role: "waiting", is_winner: false });
  const v3 = read(render(intHass(rooms), { thermostats: [LIVING] }));
  assert.strictEqual(v3.winner, "Not heating");
  assert.strictEqual(v3.sub, "Boiler idle · Master Bedroom waiting");
  // Everything off: still Heating off.
  rooms[BED] = room("Master Bedroom", 16.6, 21, { role: "off", is_winner: false }, "off");
  assert.strictEqual(read(render(intHass(rooms), { thermostats: [LIVING] })).winner, "Heating off");
});

/* ---------------- boiler states ---------------- */

const twoRooms = (o = {}) => ({
  [LIVING]: room("Living Room", 19, 21, {
    role: o.win ? "winner" : "calls_for_heat",
    is_winner: !!o.win,
    effective_target: 21,
  }),
  [OFFICE]: room("Office", 20.5, 20, { role: "reached" }),
});

test("heating winner and reached room", () => {
  const v = read(render(intHass(twoRooms({ win: true }), "heating")));
  assert.strictEqual(v.winner, "Living Room");
  assert(v.sub.includes("boiler heating · 40%"));
  assert.strictEqual(v.icon, "mdi:fire");
  assert(v.cls("burning"));
  assert.strictEqual(row(v, "Living Room").role, "Heating");
  assert.strictEqual(row(v, "Office").role, "Reached");
});

test("pumping winner", () => {
  assert.strictEqual(row(read(render(intHass(twoRooms({ win: true }), "pumping"))), "Living Room").role, "Pumping");
});

test("hot water + CH, offline, fault, pressure, schedule off", () => {
  assert.strictEqual(read(render(intHass(twoRooms(), "dhw_ch"))).winner, "Hot water");
  const off = read(render(intHass(twoRooms({ win: true }), "offline")));
  assert.strictEqual(off.winner, "Thermostat offline");
  assert.strictEqual(off.icon, "mdi:lan-disconnect");
  const f = read(render(intHass(twoRooms(), "idle", { fault: true })));
  assert.strictEqual(f.winner, "Boiler fault");
  assert(f.cls("fault"));
  assert.strictEqual(read(render(intHass(twoRooms(), "idle", { pressure: 1.1 }))).icon, "mdi:fire-alert");
  assert(read(render(intHass(twoRooms(), "idle", { pressure: 2.9 }))).cls("alert"));
  assert.strictEqual(read(render(intHass(twoRooms(), "idle", { ch: false }))).winner, "Heating off");
});

test("explicit list with a name; old YAML keys are ignored", () => {
  const v = read(render(intHass(twoRooms()), { thermostats: [{ entity: OFFICE, name: "Work" }] }));
  assert.deepStrictEqual(
    v.rows.map((r) => r.name),
    ["Work"],
  );
  assert(v.cls("single"));
  const v2 = read(
    render(intHass(twoRooms()), {
      climate: "climate.virtual_thermostat_living_room",
      heating_area: "sensor.delta_temperature",
    }),
  );
  assert.deepStrictEqual(
    v2.rows.map((r) => r.name),
    ["Living Room", "Office"],
  );
});

test("setpoint taps send one batched call", async () => {
  const h = intHass(twoRooms());
  const c = render(h, { thermostats: [LIVING] });
  const up = c.shadowRoot.querySelector(".row .up");
  up.click();
  up.click();
  up.click();
  return new Promise((res) =>
    setTimeout(() => {
      const sets = h.calls.filter(([, s]) => s === "set_temperature");
      assert.strictEqual(sets.length, 1);
      assert.strictEqual(sets[0][2].temperature, 22.5);
      res();
    }, 900),
  );
});

/* ---------------- v2 schedules ---------------- */

// Objects made inside the simulated window come from another realm: compare as JSON.
const same = (a, b) => assert.strictEqual(JSON.stringify(a), JSON.stringify(b));

const PRESETS = (warm = 19, sleep = null) => [
  { id: "eco", name: "Eco", color: null, temperature: 15 },
  { id: "warm", name: "Warm", color: "#ff5722", temperature: warm },
  { id: "sleep", name: "Sleep", color: null, temperature: sleep },
];
const WEEK = Array.from({ length: 7 }, () => [
  { time: "07:00", preset: "warm" },
  { time: "22:00", preset: "eco" },
]);
const todayAt = (h, m = 0) => {
  const d = new Date();
  d.setHours(h, m, 0, 0);
  return d.toISOString();
};
const sched = (o = {}) => ({
  schedule_state: "active",
  schedule: WEEK,
  schedules_suspended: false,
  presets: PRESETS(),
  preset_mode: "warm",
  next_change: { at: todayAt(22), preset: "eco" },
  override: null,
  sun_assist: null,
  ...o,
});
const schedLine = (c, name) => {
  const r = [...c.shadowRoot.querySelectorAll(".row")].find((x) => x.querySelector(".rname").textContent === name);
  return { el: r, text: r.querySelector(".stext").textContent, cls: r.querySelector(".rsched").className };
};

test("schedule line: preset now and the next change", () => {
  const c = render(intHass({ [LIVING]: room("Living Room", 20, 19, sched()) }));
  assert.strictEqual(schedLine(c, "Living Room").text, "Warm · Eco at 22:00");
  assert(schedLine(c, "Living Room").el.querySelector(".strip").classList.contains("show"));
  assert.strictEqual(schedLine(c, "Living Room").el.querySelectorAll(".strip .blk").length, 3);
});

test("schedule line: change by hand, kept when away, and until you change it", () => {
  const c = render(
    intHass({
      [LIVING]: room(
        "Living Room",
        20,
        21,
        sched({ override: { target: 21, preset: null, until: todayAt(17), keep_when_away: true } }),
      ),
      [OFFICE]: room(
        "Office",
        19,
        15,
        sched({ override: { target: 15, preset: "eco", until: null, keep_when_away: false } }),
      ),
    }),
  );
  assert.strictEqual(schedLine(c, "Living Room").text, "Manual 21° until 17:00 · stays when away");
  assert(schedLine(c, "Living Room").cls.includes("manual"));
  assert.strictEqual(schedLine(c, "Office").text, "Eco until you change it");
  assert(schedLine(c, "Living Room").el.querySelector(".strip .over"));
});

test("schedule line: sun assist, scheduling off, suspended, a preset not used", () => {
  const c = render(
    intHass({
      [LIVING]: room(
        "Living Room",
        16,
        15,
        sched({ sun_assist: { status: "holding", hold: 15, check_at: todayAt(8) } }),
      ),
      [OFFICE]: room("Office", 19, 19, sched({ schedule_state: "off", schedule: null })),
      [HALL]: room("Hallway", 17, 15, sched({ schedule_state: "suspended" })),
      "climate.gijs": room(
        "Gijs",
        17,
        10,
        sched({ preset_mode: "sleep", next_change: { at: todayAt(7), preset: "warm" } }),
      ),
    }),
  );
  assert.strictEqual(schedLine(c, "Living Room").text, "Sun assist · Warm waits, checks 08:00");
  assert.strictEqual(schedLine(c, "Office").text, "Scheduling off · you control it");
  assert.strictEqual(schedLine(c, "Hallway").text, "Suspended · holds 15°");
  assert.strictEqual(schedLine(c, "Gijs").text, "Sleep → Off (not used here) · Warm at 07:00");
});

test("decision line: away lowered to eco, frost guard; other reasons keep the schedule line (#219)", () => {
  const c = render(
    intHass({
      [LIVING]: room("Living Room", 18, 19, sched({ decision: { reason: "away_eco", target: 15, params: {} } })),
      [OFFICE]: room("Office", 9, 10, sched({ decision: { reason: "frost_guard", target: 10, params: {} } })),
      [HALL]: room("Hallway", 17, 15, sched({ schedule_state: "suspended", decision: { reason: "suspended" } })),
      "climate.gang": room("Gang", 17, 15, sched({ decision: { reason: "bypass", target: 15, params: {} } })),
    }),
  );
  assert.strictEqual(schedLine(c, "Gang").text, "Bypass · always open");
  assert.strictEqual(schedLine(c, "Living Room").text, "Away · lowered to 15°");
  assert.strictEqual(schedLine(c, "Office").text, "Frost guard · heats to 10°");
  assert.strictEqual(schedLine(c, "Hallway").text, "Suspended · holds 15°");
});

test("weekly run: valve exercise and floor heating run say why, before other lines", () => {
  const ex = (adjustments, reason = "schedule") => sched({ decision: { reason, target: 15, params: {}, adjustments } });
  const c = render(
    intHass({
      [LIVING]: room("Living Room", 18, 19, ex(["valve_exercise"])),
      [OFFICE]: room("Office", 18, 19, ex(["pump_run"])),
      [HALL]: room("Hallway", 18, 19, ex(["valve_exercise", "pump_run"], "away_eco")),
      "climate.gang": room("Gang", 18, 19, ex(["heats_along"])),
    }),
  );
  assert.strictEqual(schedLine(c, "Living Room").text, "Valve exercise · open a few minutes");
  assert.strictEqual(schedLine(c, "Office").text, "Floor heating weekly run · a few minutes");
  assert.strictEqual(schedLine(c, "Hallway").text, "Weekly run · valves and floor heating");
  assert.notStrictEqual(schedLine(c, "Gang").text, "Weekly run · valves and floor heating");
  assert(schedLine(c, "Office").cls.includes("exercise"));
});

test("Boiler view takes flow, return and flow setpoint from the integration; card options win (#343)", () => {
  const known = {
    flow_temp: "sensor.attic_flow",
    return_temp: "sensor.attic_return",
    flow_setpoint: "number.attic_main_thermostat_central_heating_flow_setpoint",
  };
  const h = intHass({ [LIVING]: room("Living Room", 20, 19) }, "idle", {
    extra: { "sensor.heating_winning_room": st("Off", { boiler_entities: known }) },
  });
  h.entities["sensor.heating_winning_room"] = { platform: INT, translation_key: "winner" };
  const c = render(h);
  assert.strictEqual(c._config.flow_temp, "sensor.attic_flow");
  assert.strictEqual(c._config.return_temp, "sensor.attic_return");
  assert.strictEqual(c._config.flow_setpoint, known.flow_setpoint);
  const own = render(h, { return_temp: "sensor.my_return" });
  assert.strictEqual(own._config.return_temp, "sensor.my_return");
  assert.strictEqual(own._config.flow_temp, "sensor.attic_flow");
  // Nothing known: the defaults stay
  const bare = render(intHass({ [LIVING]: room("Living Room", 20, 19) }));
  assert.strictEqual(bare._config.flow_temp, "sensor.thermostat_water_temperature");
});

test("v1 rooms (no schedule attributes) show no schedule line or pills", () => {
  const c = render(intHass({ [LIVING]: room("Living Room", 20, 19) }));
  assert(!schedLine(c, "Living Room").cls.includes("show"));
  assert.strictEqual(c._el.pills.style.display, "none");
});

test("room without a schedule: hatched, locked, two ways out, header count", async () => {
  const h = intHass({
    [HALL]: room(
      "Hallway",
      14.8,
      15,
      sched({ schedule_state: "none", schedule: null, preset_mode: "none", next_change: null }),
    ),
    [LIVING]: room("Living Room", 20, 19, sched()),
  });
  const c = render(h);
  const r = schedLine(c, "Hallway");
  assert.strictEqual(r.text, "No schedule · holds 15°");
  assert(r.el.classList.contains("nosched"));
  assert(r.el.querySelector(".up").disabled && r.el.querySelector(".down").disabled);
  assert(c._el.nosched.classList.contains("show"));
  assert.strictEqual(c._el.noschedText.textContent, "1 room without a schedule · holds 15°");
  r.el.querySelector(".mine").click();
  same(h.calls.pop(), [INT, "set_schedule", { entity_id: HALL, scheduling: "off" }]);
  r.el.querySelector(".make").click();
  const d = c.shadowRoot.querySelector(".dlg");
  assert(!d.querySelector('input[name="preset"]'), "no picker: the default week (2.0.1)");
  d.querySelector(".save").click();
  await new Promise((r) => setTimeout(r, 0));
  const [, svc, data] = h.calls.pop();
  assert.strictEqual(svc, "set_schedule");
  assert.strictEqual(data.week.length, 7);
  same(data.week[3], [
    { time: "00:00", preset: "eco" },
    { time: "07:00", preset: "warm" },
    { time: "22:00", preset: "eco" },
  ]);
  assert(!c.shadowRoot.querySelector(".dlg"), "dialog closes");
});

test("banner lists rooms without a schedule that the card doesn't show (2.0.1)", async () => {
  const h = intHass({
    [HALL]: room(
      "Hallway",
      14.8,
      15,
      sched({ schedule_state: "none", schedule: null, preset_mode: "none", next_change: null }),
    ),
    [OFFICE]: room(
      "Office",
      14.8,
      15,
      sched({ schedule_state: "none", schedule: null, preset_mode: "none", next_change: null }),
    ),
    [LIVING]: room("Living Room", 20, 19, sched()),
  });
  const c = render(h, { thermostats: [LIVING] });
  assert.strictEqual(c._el.noschedText.textContent, "2 rooms without a schedule · holds 15°");
  c._el.nosched.click();
  const d = c.shadowRoot.querySelector(".dlg");
  assert.strictEqual(d.querySelectorAll(".make").length, 2);
  d.querySelector(`.mine[data-e="${HALL}"]`).click();
  same(h.calls.pop(), [INT, "set_schedule", { entity_id: HALL, scheduling: "off" }]);
  c.shadowRoot.querySelector(`.dlg .make[data-e="${OFFICE}"]`).click();
  assert(c.shadowRoot.querySelector(".dlg .dtitle").textContent.includes("Office"));
  c.shadowRoot.querySelector(".dlg .save").click();
  await new Promise((r) => setTimeout(r, 0));
  const [, svc, data] = h.calls.pop();
  assert.strictEqual(svc, "set_schedule");
  assert.strictEqual(data.entity_id, OFFICE);
});

test("today: tap a room to open its schedule (2.0.1)", () => {
  const h = intHass({
    [LIVING]: room("Living Room", 20, 19, sched()),
    [OFFICE]: room("Office", 19, 19, sched()),
  });
  const c = render(h);
  c._view = "today";
  c._update();
  c.shadowRoot.querySelector(`.tlane[data-e="${OFFICE}"]`).click();
  assert.strictEqual(c._ed.entity, OFFICE);
  assert.strictEqual(c._ed.sel[0], (new Date().getDay() + 6) % 7);
});

// Week grid pointer helpers: a bar 1440 px wide, so clientX is the minute.
const edBar = (c, day) => {
  const bar = c.shadowRoot.querySelectorAll(".dlg .bar.ed")[day];
  bar.getBoundingClientRect = () => ({ left: 0, width: 1440, top: 0, height: 38 });
  return bar;
};
const ptr = (el, type, x, y = 0) =>
  el.dispatchEvent(new w.MouseEvent(type, { bubbles: true, clientX: x, clientY: y, button: 0 }));
// Every lane 1440 px wide and 40 px high, Monday at the top
const allBars = (c) =>
  [...c.shadowRoot.querySelectorAll(".dlg .bar.ed")].map((b, d) => {
    b.getBoundingClientRect = () => ({ left: 0, width: 1440, top: d * 40, height: 38 });
    return b;
  });
const tapBar = (c, day, x) => {
  const b = edBar(c, day);
  ptr(b, "pointerdown", x);
  ptr(b, "pointerup", x);
};
const dragBar = (c, day, from, to) => {
  const b = edBar(c, day);
  ptr(b, "pointerdown", from);
  ptr(b, "pointermove", (from + to) / 2);
  ptr(b, "pointermove", to);
  ptr(b, "pointerup", to);
};

const pickRoom = (c, id) => {
  const sel = c.shadowRoot.querySelector(".dlg .edroom");
  sel.value = id;
  sel.dispatchEvent(new w.Event("change"));
};

test("editor: room dropdown, asks first when there are unsaved changes (2.0.1, 2.0.2)", async () => {
  const h = intHass({
    [LIVING]: room("Living Room", 20, 19, sched()),
    [OFFICE]: room("Office", 19, 19, sched()),
  });
  const c = render(h);
  c._editor(LIVING, 0);
  pickRoom(c, OFFICE);
  assert.strictEqual(c._ed.entity, OFFICE, "nothing changed: switches straight away");
  c._ed.sel = [0, 1];
  c._renderWide();
  c.shadowRoot.querySelector('.trow .adj[data-t="0"][data-d="1"]').click();
  pickRoom(c, LIVING);
  assert.strictEqual(c._ed.entity, OFFICE, "unsaved: stays and asks");
  assert.strictEqual(c.shadowRoot.querySelector(".dlg .edroom").value, OFFICE);
  c.shadowRoot.querySelector(".swsave").click();
  await new Promise((r) => setTimeout(r, 0));
  const data = lastSchedule(h);
  assert.strictEqual(data.entity_id, OFFICE);
  same(data.week[0][1], { time: "07:15", preset: "warm" });
  assert.strictEqual(c._ed.entity, LIVING);
});

test("editor: dropdown lists rooms with scheduling off or no schedule, also unlisted ones (2.0.2)", async () => {
  const h = intHass({
    [LIVING]: room("Living Room", 20, 19, sched()),
    [OFFICE]: room("Office", 19, 19, sched({ schedule_state: "off", schedule: null })),
    [HALL]: room("Hallway", 14.8, 15, sched({ schedule_state: "none", schedule: null })),
  });
  const c = render(h, { thermostats: [LIVING] });
  c._editor(LIVING, 0);
  const opts = [...c.shadowRoot.querySelectorAll(".dlg .edroom option")].map((o) => o.textContent);
  same(opts, ["Living Room", "Office · scheduling off", "Hallway · no schedule"]);
  pickRoom(c, OFFICE);
  assert.strictEqual(c._ed.entity, OFFICE);
  // No schedule shows none: no grid, no default week until asked for
  assert(c.shadowRoot.querySelector(".dlg").textContent.includes("Office has no schedule"));
  assert(!c.shadowRoot.querySelector(".dlg .bar.ed") && !c.shadowRoot.querySelector(".dlg .save"));
  c.shadowRoot.querySelector(".dlg .mkdef").click();
  assert(c.shadowRoot.querySelector(".dlg").textContent.includes("this is the default week"));
  c.shadowRoot.querySelector(".dlg .save").click();
  await new Promise((r) => setTimeout(r, 0));
  const data = lastSchedule(h);
  assert.strictEqual(data.entity_id, OFFICE);
  same(data.week[2], [
    { time: "00:00", preset: "eco" },
    { time: "07:00", preset: "warm" },
    { time: "22:00", preset: "eco" },
  ]);
});

test("editor: scheduling off shows no schedule; its last week or the default week on request", async () => {
  const kept = Array.from({ length: 7 }, () => [
    { time: "00:00", preset: "eco" },
    { time: "08:00", preset: "warm" },
  ]);
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched({ schedule_state: "off", schedule: kept })) });
  const c = render(h);
  c._editor(LIVING, 0);
  assert(c.shadowRoot.querySelector(".dlg").textContent.includes("Living Room has no schedule"));
  assert(!c.shadowRoot.querySelector(".dlg .bar.ed"));
  c.shadowRoot.querySelector(".dlg .mklast").click();
  same(c._ed.days[0], [
    [0, 480, "eco"],
    [480, 1440, "warm"],
  ]);
  assert(c.shadowRoot.querySelector(".dlg").textContent.includes("Save turns it on"));
  c.shadowRoot.querySelector(".dlg .save").click();
  await new Promise((r) => setTimeout(r, 0));
  same(lastSchedule(h).week[0], kept[0]);
  // Start over from the default week instead
  c._editor(LIVING, 0);
  c.shadowRoot.querySelector(".dlg .mkdef").click();
  same(c._ed.days[0], [
    [0, 420, "eco"],
    [420, 1320, "warm"],
    [1320, 1440, "eco"],
  ]);
  assert(c._edDirty());
  c._closeDialog();
});

test("wide editor: copy day to, tap the day again to undo the copy (2.0.2)", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  c._ed.days[6] = [[0, 1440, "eco"]];
  c._ed.days[0] = [[0, 1440, "warm"]];
  c._ed.sel = [0, 0];
  c._renderWide();
  c.shadowRoot.querySelector(".copyday").click();
  c.shadowRoot.querySelector('[data-also="6"]').click();
  same(c._ed.days[6], [[0, 1440, "warm"]]);
  assert(c.shadowRoot.querySelector('[data-also="6"]').classList.contains("pick"));
  c.shadowRoot.querySelector('[data-also="6"]').click();
  same(c._ed.days[6], [[0, 1440, "eco"]], "back to what Sunday had");
  assert(!c.shadowRoot.querySelector('[data-also="6"]').classList.contains("pick"));
});

test("a room that doesn't drive the heat source is labelled heats along only (2.0.2)", () => {
  const h = intHass({
    [LIVING]: room("Living Room", 20, 19, sched({ drives_heat_source: true })),
    [HALL]: room("Hallway", 17, 18, sched({ drives_heat_source: false })),
  });
  const c = render(h);
  c._editor(HALL, 0);
  assert(c.shadowRoot.querySelector(".dlg .along").textContent.includes("never starts the boiler"));
  const opts = [...c.shadowRoot.querySelectorAll(".dlg .edroom option")].map((o) => o.textContent);
  assert(opts.includes("Hallway · heats along only") && opts.includes("Living Room"));
  c._editor(LIVING, 0);
  assert(!c.shadowRoot.querySelector(".dlg .along"));
  c._closeDialog();
  c._weekRoom = HALL;
  c._view = "week";
  c._update();
  assert(c._el.weekv.querySelector(".along"));
});

test("week grid: drag a switch point, drag a block, tap twice to split (2.0.3)", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  same(c._ed.days[0], [
    [0, 420, "eco"],
    [420, 1320, "warm"],
    [1320, 1440, "eco"],
  ]);
  // Every switch point has a grip, also on days that are not selected
  assert.strictEqual(c.shadowRoot.querySelectorAll(".dlg .bar.ed")[3].querySelectorAll(".g").length, 2);
  // Press near 07:00 (within 16 px) and drag: the switch point moves, snapped
  dragBar(c, 0, 425, 482);
  same(c._ed.days[0], [
    [0, 480, "eco"],
    [480, 1320, "warm"],
    [1320, 1440, "eco"],
  ]);
  // Press in the middle of Warm and drag: the whole block moves an hour later
  dragBar(c, 0, 900, 960);
  same(c._ed.days[0], [
    [0, 540, "eco"],
    [540, 1380, "warm"],
    [1380, 1440, "eco"],
  ]);
  // A switch point dragged onto the next one removes the block in between
  dragBar(c, 0, 1380, 1440);
  same(c._ed.days[0], [
    [0, 540, "eco"],
    [540, 1440, "warm"],
  ]);
  // Tap selects, a second tap on the same block splits it there
  tapBar(c, 1, 900);
  same(c._ed.sel, [1, 1]);
  tapBar(c, 1, 900);
  same(c._ed.days[1], [
    [0, 420, "eco"],
    [420, 900, "warm"],
    [900, 1440, "eco"],
  ]); // the Eco half joins the Eco after it
});

test("week grid: paint by dragging, down over more days (2.0.3)", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  c.shadowRoot.querySelector('[data-tool="off"]').click();
  assert(c.shadowRoot.querySelector(".dlg").textContent.includes("Painting Off"));
  // Monday 12:00 to 14:00, dragged down to Wednesday
  const bars = allBars(c);
  ptr(bars[0], "pointerdown", 720, 19);
  ptr(bars[0], "pointermove", 800, 60);
  ptr(bars[0], "pointermove", 840, 99);
  ptr(bars[0], "pointerup", 840, 99);
  for (const d of [0, 1, 2])
    same(c._ed.days[d], [
      [0, 420, "eco"],
      [420, 720, "warm"],
      [720, 840, "off"],
      [840, 1320, "warm"],
      [1320, 1440, "eco"],
    ]);
  same(c._ed.days[3], [
    [0, 420, "eco"],
    [420, 1320, "warm"],
    [1320, 1440, "eco"],
  ]);
  assert.strictEqual(c._ed.tool, null, "one stroke per tap on a preset");
  // Dragging right to left paints too
  c.shadowRoot.querySelector('[data-tool="warm"]').click();
  dragBar(c, 6, 1440, 1320);
  same(c._ed.days[6], [
    [0, 420, "eco"],
    [420, 1440, "warm"],
  ]);
});

test("week grid: drag a preset onto a day drops an hour of it", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  allBars(c);
  // From the palette onto Wednesday, centred on 12:10: 11:45 to 12:45
  const chip = c.shadowRoot.querySelector('.dlg [data-tool="off"]');
  ptr(chip, "pointerdown", 5, -40);
  ptr(chip, "pointermove", 400, 40);
  ptr(chip, "pointermove", 730, 99);
  assert(c.shadowRoot.querySelector(".dlg .pghost"), "ghost while dragging");
  ptr(chip, "pointerup", 730, 99);
  chip.click(); // the click after a drag is not a tap
  assert.strictEqual(c._ed.tool, null);
  assert(!c.shadowRoot.querySelector(".dlg .pghost"));
  same(c._ed.days[2], [
    [0, 420, "eco"],
    [420, 705, "warm"],
    [705, 765, "off"],
    [765, 1320, "warm"],
    [1320, 1440, "eco"],
  ]);
  same(c._ed.days[1], [
    [0, 420, "eco"],
    [420, 1320, "warm"],
    [1320, 1440, "eco"],
  ]);
  same(c._ed.sel, [2, 2]);
  // From the side panel, near midnight: clamped to 23:00 to 24:00
  allBars(c);
  const tile = c.shadowRoot.querySelector('.dlg .choice[data-p="warm"]');
  ptr(tile, "pointerdown", 2000, -40);
  ptr(tile, "pointermove", 1440, 259);
  ptr(tile, "pointerup", 1440, 259);
  same(c._ed.days[6], [
    [0, 420, "eco"],
    [420, 1320, "warm"],
    [1320, 1380, "eco"],
    [1380, 1440, "warm"],
  ]);
  // Dropped outside the days: nothing changes
  allBars(c);
  const before = JSON.stringify(c._ed.days);
  const eco = c.shadowRoot.querySelector('.dlg [data-tool="eco"]');
  ptr(eco, "pointerdown", 5, -40);
  ptr(eco, "pointermove", 700, 60);
  ptr(eco, "pointermove", 700, 600);
  ptr(eco, "pointerup", 700, 600);
  assert.strictEqual(JSON.stringify(c._ed.days), before);
  // A plain tap on a palette preset still picks it
  const warm = c.shadowRoot.querySelector('.dlg [data-tool="warm"]');
  c._dragEnd = 0;
  ptr(warm, "pointerdown", 5, -40);
  ptr(warm, "pointerup", 5, -40);
  warm.click();
  assert.strictEqual(c._ed.tool, "warm");
});

test("week grid: drag a day's name onto other days to copy it (2.0.3)", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  c._ed.days[0] = [[0, 1440, "warm"]];
  c._renderWide();
  [...c.shadowRoot.querySelectorAll(".dlg .lane")].forEach((l, d) => {
    l.getBoundingClientRect = () => ({ left: 0, width: 1500, top: d * 40, height: 38 });
  });
  const lab = c.shadowRoot.querySelector('.dlg .dl[data-d="0"]');
  ptr(lab, "pointerdown", 10, 19);
  ptr(lab, "pointermove", 10, 100);
  ptr(lab, "pointermove", 10, 179);
  ptr(lab, "pointerup", 10, 179);
  for (const d of [1, 2, 3, 4]) same(c._ed.days[d], [[0, 1440, "warm"]]);
  same(c._ed.days[5], [
    [0, 420, "eco"],
    [420, 1320, "warm"],
    [1320, 1440, "eco"],
  ]);
  // A tap on a day's name selects that day
  const sat = c.shadowRoot.querySelector('.dlg .dl[data-d="5"]');
  ptr(sat, "pointerdown", 10, 219);
  ptr(sat, "pointerup", 10, 219);
  same(c._ed.sel, [5, 0]);
});

test("editor: undo and redo, a whole drag is one step (2.0.3)", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  const start = JSON.stringify(c._ed.days);
  assert(c.shadowRoot.querySelector(".dlg .undo").disabled);
  dragBar(c, 0, 425, 482);
  const afterDrag = JSON.stringify(c._ed.days);
  c.shadowRoot.querySelector(".dlg .split").click();
  c.shadowRoot.querySelector(".dlg .undo").click();
  assert.strictEqual(JSON.stringify(c._ed.days), afterDrag);
  c.shadowRoot.querySelector(".dlg .undo").click();
  assert.strictEqual(JSON.stringify(c._ed.days), start, "the drag went back in one step");
  assert(c.shadowRoot.querySelector(".dlg .undo").disabled);
  // Ctrl+Y redoes
  c.shadowRoot
    .querySelector(".dlg")
    .dispatchEvent(new w.KeyboardEvent("keydown", { key: "y", ctrlKey: true, bubbles: true }));
  assert.strictEqual(JSON.stringify(c._ed.days), afterDrag);
  // A new change drops what could be redone
  dragBar(c, 0, 900, 960);
  assert(c.shadowRoot.querySelector(".dlg .redo").disabled);
});

test("week grid: moving the first block hands its time to the next one", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  dragBar(c, 0, 200, 260);
  same(c._ed.days[0], [
    [0, 60, "warm"],
    [60, 480, "eco"],
    [480, 1320, "warm"],
    [1320, 1440, "eco"],
  ]);
});

test("editor: split a whole day block, tool off after one block, drag to midnight (2.0.1)", () => {
  const allDay = Array.from({ length: 7 }, () => [{ time: "00:00", preset: "warm" }]);
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched({ schedule: allDay })) });
  const c = render(h);
  c._editor(LIVING, 0);
  assert(!c.shadowRoot.querySelector(".trow"), "no steppers that can't move");
  c.shadowRoot.querySelector(".split").click();
  same(c._ed.days[0], [
    [0, 720, "warm"],
    [720, 1440, "eco"],
  ]);
  assert(
    c.shadowRoot.querySelectorAll(".dlg .bar.ed")[0].querySelectorAll(".g").length === 1,
    "a switch point to drag",
  );
  c.shadowRoot.querySelector('[data-tool="off"]').click();
  tapBar(c, 1, 0);
  assert.strictEqual(c._ed.tool, null);
  // The Warm block's end dragged all the way: the Eco block goes, Warm runs to 24:00
  c._ed.sel = [0, 0];
  c._shift(1, 0, 1440);
  c._renderWide();
  same(c._ed.days[0], [[0, 1440, "warm"]]);
});

test("tap the target: Keep this until sends set_override", () => {
  const h = intHass({ [LIVING]: room("Living Room", 18.7, 19, sched()) });
  const c = render(h);
  c.shadowRoot.querySelector(".row .rtgt").click();
  const d = c.shadowRoot.querySelector(".dlg");
  assert(d.querySelector('input[value="next_change"]').checked);
  d.querySelector(".dup").click();
  d.querySelector(".dup").click();
  d.querySelector('input[value="3"]').checked = true;
  d.querySelector(".keep").checked = true;
  d.querySelector(".set").click();
  same(h.calls.pop(), [
    INT,
    "set_override",
    { entity_id: LIVING, temperature: 20, keep_when_away: true, duration: { hours: 3 } },
  ]);
  c.shadowRoot.querySelector(".row .rtgt").click();
  c.shadowRoot.querySelector('.dlg input[value="permanent"]').checked = true;
  c.shadowRoot.querySelector(".dlg .set").click();
  assert.strictEqual(h.calls.pop()[2].until, "permanent");
  c.shadowRoot.querySelector(".row .rtgt").click();
  c.shadowRoot.querySelector(".dlg .back").click();
  same(h.calls.pop(), [INT, "resume_schedule", { entity_id: LIVING }]);
});

test("schedule pill suspends and resumes", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  assert.strictEqual(c._el.spillText.textContent, "Schedule");
  c._el.spill.click();
  same(h.calls.pop(), [INT, "suspend_schedules", {}]);
  h.states[LIVING] = room("Living Room", 20, 15, sched({ schedule_state: "suspended", schedules_suspended: true }));
  c.hass = h;
  assert.strictEqual(c._el.spillText.textContent, "Suspended");
  c._el.spill.click();
  same(h.calls.pop(), [INT, "resume_schedules", {}]);
});

test("guest pill only with the guest switch; dialog starts and stops it", () => {
  const GUEST = "switch.heating_someone_is_home_guest_mode";
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) }, "idle", {
    extra: { [GUEST]: st("off", { until: null }) },
  });
  const c0 = render(h);
  assert.strictEqual(c0._el.gpill.style.display, "none", "not an integration entity yet");
  h.entities[GUEST] = { entity_id: GUEST, platform: INT, translation_key: "guest_mode" };
  const c = render(h);
  assert.strictEqual(c._el.gpill.style.display, "");
  c._el.gpill.click();
  c.shadowRoot.querySelector(".dlg .start").click();
  same(h.calls.pop(), [INT, "set_guest_mode", { on: true }]);
  h.states[GUEST] = st("on", { until: todayAt(23) });
  c.hass = h;
  assert.strictEqual(c._el.gpillText.textContent, "Guest · until 23:00");
  c._el.gpill.click();
  c.shadowRoot.querySelector(".dlg .stop").click();
  same(h.calls.pop(), [INT, "set_guest_mode", { on: false }]);
});

test("accent and override colours are configurable", () => {
  const c = render(intHass({ [LIVING]: room("Living Room", 20, 19, sched()) }), {
    colors: { accent: "#3366ff", override: "teal" },
  });
  assert.strictEqual(c.style.getPropertyValue("--hc-accent"), "#3366ff");
  assert.strictEqual(c.style.getPropertyValue("--hc-override"), "teal");
});

test("a refused call shows its message", async () => {
  const h = intHass({ [HALL]: room("Hallway", 15, 15, sched({ schedule_state: "none" })) });
  h.callService = () => Promise.reject(new Error("Hallway has no schedule: make one or turn scheduling off"));
  const c = render(h);
  let msg = null;
  c.addEventListener("hass-notification", (ev) => {
    msg = ev.detail.message;
  });
  await c._call(INT, "set_schedule", { entity_id: HALL, scheduling: "off" });
  assert.strictEqual(msg, "Hallway has no schedule: make one or turn scheduling off");
});

/* ---------------- v2 editor ---------------- */

const lastSchedule = (h) => {
  const c = [...h.calls].reverse().find(([, s]) => s === "set_schedule");
  return c && JSON.parse(JSON.stringify(c[2]));
};

test("week view: tabs, seven lanes, a lane opens the editor", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()), [OFFICE]: room("Office", 19, 19, sched()) });
  const c = render(h);
  assert.notStrictEqual(c._el.tabs.style.display, "none");
  c.shadowRoot.querySelector('.tab[data-v="week"]').click();
  assert.strictEqual(c._el.rooms.style.display, "none");
  assert.strictEqual(c._el.weekv.querySelectorAll(".lane").length, 7);
  assert.strictEqual(c._el.weekv.querySelectorAll(".lane")[0].querySelectorAll(".bar b").length, 3);
  c._el.weekv.querySelectorAll(".lane")[2].click();
  assert(c.shadowRoot.querySelector(".dlg .edgrid"), "wide editor");
  assert(c.shadowRoot.querySelector(".dlg .panel .dtitle").textContent.startsWith("Wed"));
});

test("wide editor: move a switch point by 15 minutes, change a preset, save", async () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  // Select the Warm block (07:00 to 22:00) through the editor state, then step its start
  c._ed.sel = [0, 1];
  c._renderWide();
  c.shadowRoot.querySelector('.trow .adj[data-t="0"][data-d="1"]').click();
  assert(c.shadowRoot.querySelector(".panel .dtitle").textContent.includes("07:15 to 22:00"));
  c.shadowRoot.querySelector('.choice[data-p="sleep"]').click();
  c.shadowRoot.querySelector(".save").click();
  await new Promise((r) => setTimeout(r, 0));
  const data = lastSchedule(h);
  same(data.week[0], [
    { time: "00:00", preset: "eco" },
    { time: "07:15", preset: "sleep" },
    { time: "22:00", preset: "eco" },
  ]);
  same(data.week[1], [
    { time: "00:00", preset: "eco" },
    { time: "07:00", preset: "warm" },
    { time: "22:00", preset: "eco" },
  ]);
  assert(!c.shadowRoot.querySelector(".dlg"), "closes after saving");
});

test("wide editor: palette paints a block, copy day, remove block", async () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  c.shadowRoot.querySelector('[data-tool="off"]').click();
  tapBar(c, 0, 0);
  assert.strictEqual(c._ed.days[0][0][2], "off");
  c.shadowRoot.querySelector(".copyday").click();
  c.shadowRoot.querySelector('[data-also="6"]').click();
  same(c._ed.days[6], c._ed.days[0]);
  c._ed.sel = [0, 0];
  c._renderWide();
  assert(c.shadowRoot.querySelector(".rmblock").disabled === false);
  c.shadowRoot.querySelector(".save").click();
  await new Promise((r) => setTimeout(r, 0));
  same(lastSchedule(h).week[6][0], { time: "00:00", preset: "off" });
});

test("more than 12 switch points on a day can't be saved", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  c._ed.days[0] = Array.from({ length: 13 }, (_, i) => [
    i * 60,
    i === 12 ? 1440 : (i + 1) * 60,
    i % 2 ? "warm" : "eco",
  ]);
  c._renderWide();
  assert(c.shadowRoot.querySelector(".save").disabled);
  assert(c.shadowRoot.querySelector(".warnline").textContent.includes("Mon"));
});

test("phone: one day as a list, also for other days", async () => {
  const before = w.innerWidth;
  w.innerWidth = 400;
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 5);
  w.innerWidth = before; // the other tests run on a wide screen
  {
    const d = c.shadowRoot.querySelector(".dlg");
    assert(!d.querySelector(".edgrid"), "list, not the grid");
    assert.strictEqual(d.querySelectorAll(".pt").length, 3);
    const sel = d.querySelectorAll(".pt select")[1];
    sel.value = "sleep";
    sel.dispatchEvent(new w.Event("change"));
    c.shadowRoot.querySelector('[data-also="6"]').click();
    assert(c.shadowRoot.querySelector(".save").textContent.includes("Sat + Sun"));
    const t = c.shadowRoot.querySelectorAll(".pt input[type=time]")[1];
    t.value = "08:10";
    t.dispatchEvent(new w.Event("change"));
    c.shadowRoot.querySelector(".save").click();
    await new Promise((r) => setTimeout(r, 0));
    const week = lastSchedule(h).week;
    same(week[5], [
      { time: "00:00", preset: "eco" },
      { time: "08:15", preset: "sleep" },
      { time: "22:00", preset: "eco" },
    ]);
    same(week[6], week[5]);
  }
});

test("copy to rooms warns about presets the other room doesn't use", async () => {
  const sleepWeek = Array.from({ length: 7 }, () => [
    { time: "07:00", preset: "warm" },
    { time: "22:00", preset: "sleep" },
  ]);
  const h = intHass({
    [LIVING]: room("Living Room", 20, 19, sched({ schedule: sleepWeek, presets: PRESETS(19, 16) })),
    [OFFICE]: room("Office", 19, 19, sched({ presets: PRESETS(19, null) })),
  });
  const c = render(h);
  c._copyDialog(LIVING);
  c.shadowRoot.querySelector(`.dlg [data-e="${OFFICE}"]`).click();
  assert(c.shadowRoot.querySelector(".warnline").textContent.includes("Office doesn't use Sleep"));
  assert.strictEqual(c.shadowRoot.querySelector(".go").textContent, "Copy anyway");
  c.shadowRoot.querySelector(".go").click();
  await new Promise((r) => setTimeout(r, 0));
  const data = lastSchedule(h);
  assert.strictEqual(data.entity_id, OFFICE);
  same(data.week, sleepWeek);
});

test("the schedule line opens the editor", () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c.shadowRoot.querySelector(".row .rsched").click();
  assert(c.shadowRoot.querySelector(".dlg .edgrid"));
});

/* ---------------- v2 today and presets ---------------- */

test("today view: every room on one timeline, coming up grouped", () => {
  const later = Array.from({ length: 7 }, () => [
    { time: "00:00", preset: "eco" },
    { time: "23:45", preset: "warm" },
  ]);
  const h = intHass({
    [LIVING]: room("Living Room", 20, 15, sched({ schedule: later })),
    [OFFICE]: room("Office", 19, 15, sched({ schedule: later })),
    [HALL]: room("Hallway", 15, 15, sched({ schedule_state: "none", schedule: null })),
  });
  const c = render(h);
  c.shadowRoot.querySelector('.tab[data-v="today"]').click();
  const v = c._el.todayv;
  assert.strictEqual(v.querySelectorAll(".tlane").length, 3);
  assert(v.querySelector(".nosch").textContent.startsWith("No schedule"));
  const items = [...v.querySelectorAll(".citem")].map((x) => x.textContent);
  if (new Date().getHours() * 60 + new Date().getMinutes() < 23 * 60 + 45) {
    assert.strictEqual(items.length, 1, "two rooms at the same time and preset share a line");
    assert(items[0].includes("Living Room, Office") && items[0].includes("Eco → Warm 19.0°"));
  }
});

test("presets dialog: change a temperature, add a preset, not used, save in one call", async () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()), [OFFICE]: room("Office", 19, 19, sched()) });
  const c = render(h);
  c._presetsDialog();
  const d = () => c.shadowRoot.querySelector(".dlg");
  assert.strictEqual(d().querySelectorAll(".ph").length, 3);
  d().querySelector(`.cell[data-e="${LIVING}"][data-p="warm"]`).click();
  d().querySelector(".cup").click();
  d().querySelector(".addp").click();
  const name = d().querySelector(".pname");
  name.value = "Comfort Plus";
  name.dispatchEvent(new w.Event("change"));
  const newCell = d().querySelector(`.cell[data-e="${OFFICE}"][data-p^="new"]`);
  newCell.click();
  d().querySelector(".cedit .nu").click();
  d().querySelector(".save").click();
  await new Promise((r) => setTimeout(r, 0));
  const [, svc, data] = JSON.parse(JSON.stringify(h.calls.pop()));
  assert.strictEqual(svc, "set_presets");
  same(
    data.presets.map((p) => p.id),
    ["eco", "warm", "sleep", "comfort_plus"],
  );
  assert.strictEqual(data.temperatures[LIVING].warm, 19.5);
  assert.strictEqual(data.temperatures[OFFICE].comfort_plus, 15);
  assert.strictEqual(data.temperatures[LIVING].comfort_plus, null);
  assert(!c.shadowRoot.querySelector(".dlg"));
});

test("presets dialog: type a temperature, clamped and snapped to the step", () => {
  const c = render(intHass({ [LIVING]: room("Living Room", 20, 19, sched()) }));
  c._presetsDialog();
  const d = () => c.shadowRoot.querySelector(".dlg");
  d().querySelector(`.cell[data-e="${LIVING}"][data-p="eco"]`).click();
  const inp = d().querySelector(".cval input");
  inp.value = "21,3";
  inp.dispatchEvent(new w.Event("change"));
  assert.strictEqual(inp.value, "21.5");
  assert.strictEqual(d().querySelector(".cell.sel").textContent, "21.5°");
  inp.value = "99";
  inp.dispatchEvent(new w.Event("change"));
  assert.strictEqual(inp.value, "30.0");
  inp.value = "abc";
  inp.dispatchEvent(new w.Event("change"));
  assert.strictEqual(inp.value, "30.0");
});

test("presets dialog: holding + keeps raising until released", async () => {
  const c = render(intHass({ [LIVING]: room("Living Room", 20, 19, sched()) }));
  c._presetsDialog();
  const d = () => c.shadowRoot.querySelector(".dlg");
  d().querySelector(`.cell[data-e="${LIVING}"][data-p="eco"]`).click();
  const start = Number(d().querySelector(".cval input").value);
  const up = d().querySelector(".cup");
  up.dispatchEvent(new w.Event("pointerdown", { bubbles: true }));
  // Real timers: wait for the repeats instead of a fixed time, so a busy runner doesn't fail it
  const value = () => Number(d().querySelector(".cval input").value);
  for (let t = 0; t < 5000 && value() < start + 1.5; t += 50) await new Promise((r) => setTimeout(r, 50));
  w.dispatchEvent(new w.Event("pointerup"));
  const held = value();
  assert(held >= start + 1.5, `held ${held} from ${start}`);
  await new Promise((r) => setTimeout(r, 300));
  assert.strictEqual(Number(d().querySelector(".cval input").value), held, "stops on release");
});

test("presets dialog: Eco and Warm can't be removed, others can", () => {
  const c = render(intHass({ [LIVING]: room("Living Room", 20, 19, sched()) }));
  c._presetsDialog();
  c.shadowRoot.querySelector('.ph[data-h="0"]').click();
  assert(!c.shadowRoot.querySelector(".premove"));
  c.shadowRoot.querySelector('.ph[data-h="2"]').click();
  c.shadowRoot.querySelector(".premove").click();
  assert.strictEqual(c.shadowRoot.querySelectorAll(".ph").length, 2);
});

// ------------------------------------------------ 2.0.6: changes by hand
const mineAttrs = (o = {}) =>
  sched({
    schedule_state: "off",
    schedule: null,
    next_change: null,
    preset_mode: "none",
    manual: null,
    manual_change_hours: 3,
    ...o,
  });

test("an off room shows its room temperature as target and can be raised (2.0.6)", async () => {
  const BED = "climate.virtual_thermostat_bedroom";
  const h = intHass({ [BED]: room("Bedroom", 15.4, 19, mineAttrs(), "off") });
  const c = render(h);
  const r = c.shadowRoot.querySelector(".row");
  assert.strictEqual(r.querySelector(".rtgt").textContent, "15.5°", "room temperature on the step");
  assert(!r.querySelector(".up").disabled, "+ works on an off room");
  assert(r.querySelector(".down").disabled, "lowering an off room does nothing");
  r.querySelector(".up").click();
  assert.strictEqual(r.querySelector(".rtgt").textContent, "16.0°");
  await new Promise((res) => setTimeout(res, 900));
  same(h.calls.pop(), ["climate", "set_temperature", { entity_id: BED, temperature: 16 }]);
});

test("holding + on a room row keeps raising, one call after release (2.0.6)", async () => {
  const h = intHass({ [LIVING]: room("Living Room", 18, 19, sched()) });
  const c = render(h);
  const r = c.shadowRoot.querySelector(".row");
  r.querySelector(".up").dispatchEvent(new w.Event("pointerdown", { bubbles: true }));
  const target = () => Number(r.querySelector(".rtgt").textContent.replace("°", ""));
  for (let t = 0; t < 5000 && target() < 20.5; t += 50) await new Promise((res) => setTimeout(res, 50));
  w.dispatchEvent(new w.Event("pointerup"));
  const held = target();
  assert(held >= 20.5, `held ${held}`);
  await new Promise((res) => setTimeout(res, 900));
  assert.strictEqual(h.calls.length, 1);
  same(h.calls.pop(), ["climate", "set_temperature", { entity_id: LIVING, temperature: held }]);
});

test("scheduling off: tap the target, type a value, keep it for the room's time (2.0.6)", () => {
  const BED = "climate.virtual_thermostat_bedroom";
  const h = intHass({ [BED]: room("Bedroom", 15.4, 19, mineAttrs(), "off") });
  const c = render(h);
  c.shadowRoot.querySelector(".row .rtgt").click();
  const d = c.shadowRoot.querySelector(".dlg");
  assert(d.querySelector('input[value="next_change"]').checked, "the room setting first");
  assert(!d.querySelector(".keep"), "keep when away is for scheduled rooms");
  const input = d.querySelector(".dv input");
  assert.strictEqual(input.value, "15.5");
  input.value = "19,3";
  input.dispatchEvent(new w.Event("change"));
  assert.strictEqual(input.value, "19.5", "snapped to the step");
  assert.strictEqual(d.querySelector(".set").textContent, "Heat to 19.5°");
  d.querySelector(".set").click();
  same(h.calls.pop(), [INT, "set_override", { entity_id: BED, temperature: 19.5, until: "next_change" }]);
  c.shadowRoot.querySelector(".row .rtgt").click();
  c.shadowRoot.querySelector('.dlg input[value="1"]').checked = true;
  c.shadowRoot.querySelector(".dlg .set").click();
  same(h.calls.pop(), [INT, "set_override", { entity_id: BED, temperature: 15.5, duration: { hours: 1 } }]);
});

test("scheduling off: a running change shows when it ends and what comes back (2.0.6)", () => {
  const BED = "climate.virtual_thermostat_bedroom";
  const until = todayAt(23);
  const h = intHass({
    [BED]: room("Bedroom", 17, 19, mineAttrs({ manual: { until, restore: { on: false, target: 15, preset: null } } })),
  });
  const c = render(h);
  assert.strictEqual(schedLine(c, "Bedroom").text, "Until 23:00, then Off");
  assert(schedLine(c, "Bedroom").el.classList.contains("manual"));
  c.shadowRoot.querySelector(".row .rtgt").click();
  c.shadowRoot.querySelector(".dlg .back").click();
  same(h.calls.pop(), [INT, "resume_schedule", { entity_id: BED }]);
});

test("card settings: entity fields and colors keep their own labels", () => {
  if (!w.customElements.get("ha-form")) w.customElements.define("ha-form", class extends w.HTMLElement {});
  const ed = w.document.createElement("heating-control-card-editor");
  ed.setConfig({});
  ed.hass = hass({});
  const label = ed._form.computeLabel;
  const field = (name) => ed._form.schema.find((s) => s.name === name);
  const color = (name) =>
    ed._form.schema.find((s) => s.name === "colors").schema[0].schema.find((s) => s.name === name);
  assert.strictEqual(label(field("hot_water")), "Hot water active");
  assert.strictEqual(label(field("fault")), "Boiler fault indication");
  assert.strictEqual(label(color("hot_water")), "Hot water");
  assert.strictEqual(label(color("fault")), "Fault");
  assert.strictEqual(label(color("accent")), "Accent (buttons, selection)");
});

test("registers once, also when another copy of the card loaded first", () => {
  const before = w.customCards.length;
  w.eval(fs.readFileSync(CARD, "utf8").replace(/^const /gm, "var "));
  assert.strictEqual(w.customCards.filter((c) => c.type === "heating-control-card").length, 1);
  assert.strictEqual(w.customCards.length, before);
});

test("comfort times: warm by on the schedule line and in the editor (#155)", async () => {
  const byWeek = Array.from({ length: 7 }, () => [
    { time: "00:00", preset: "eco" },
    { time: "07:00", preset: "warm", mode: "by" },
    { time: "22:00", preset: "eco" },
  ]);
  const comfort = (started, learned) => ({
    at: todayAt(7),
    preset: "warm",
    starts: todayAt(6),
    minutes_early: 60,
    learned,
    why: learned ? null : "not_learned_yet",
    started,
  });
  const h = intHass({
    [LIVING]: room(
      "Living Room",
      18,
      15,
      sched({
        schedule: byWeek,
        preset_mode: "eco",
        next_change: { at: todayAt(7), preset: "warm", mode: "by" },
        comfort: comfort(false, false),
      }),
    ),
    [OFFICE]: room("Office", 18, 19, sched({ schedule: byWeek, comfort: comfort(true, true) })),
    [HALL]: room("Hallway", 17, 15, sched({ next_change: { at: todayAt(7), preset: "warm", mode: "by" } })),
  });
  const c = render(h);
  assert.strictEqual(schedLine(c, "Living Room").text, "Eco · Warm by 07:00 · starts 06:00 (not learned yet)");
  assert.strictEqual(schedLine(c, "Office").text, "Warm by 07:00 · warming up since 06:00");
  assert(schedLine(c, "Hallway").text.endsWith("Warm by 07:00"));

  // The editor keeps warm by, and the side panel switches it
  c._editor(LIVING, 0);
  same(c._ed.days[0][1], [420, 1320, "warm", true]);
  c._ed.sel = [0, 2];
  c._renderWide();
  const chk = c.shadowRoot.querySelector(".bytoggle .bychk");
  assert(chk && !chk.checked);
  chk.checked = true;
  chk.dispatchEvent(new w.Event("change"));
  same(c._ed.days[0][2], [1320, 1440, "eco", true]);
  c.shadowRoot.querySelector(".save").click();
  await new Promise((r) => setTimeout(r, 0));
  const week = lastSchedule(h).week;
  same(week[0][1], { time: "07:00", preset: "warm", mode: "by" });
  same(week[0][2], { time: "22:00", preset: "eco", mode: "by" });
  same(week[1][2], { time: "22:00", preset: "eco" });
});

test("comfort times: the phone list has a by switch per point (#155)", async () => {
  const before = w.innerWidth;
  w.innerWidth = 400;
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  c._editor(LIVING, 0);
  w.innerWidth = before;
  const d = c.shadowRoot.querySelector(".dlg");
  const chk = d.querySelectorAll(".pt .bychk")[1];
  chk.checked = true;
  chk.dispatchEvent(new w.Event("change"));
  same(c._ed.days[0][1], [420, 1320, "warm", true]);
  // Off has nothing to warm up to: choosing it drops warm by
  const sel = c.shadowRoot.querySelectorAll(".pt select")[1];
  sel.value = "off";
  sel.dispatchEvent(new w.Event("change"));
  same(c._ed.days[0][1], [420, 1320, "off"]);
  assert(c.shadowRoot.querySelectorAll(".pt .bychk")[1].disabled);
  c.shadowRoot.querySelector(".save").click();
  await new Promise((r) => setTimeout(r, 0));
  same(lastSchedule(h).week[0][1], { time: "07:00", preset: "off" });
});

test("editor: dragging a warm by block keeps its warm by (#577)", async () => {
  const c = render(intHass({ [LIVING]: room("Living Room", 20, 19, sched()) }));
  c._editor(LIVING, 0);
  c._ed.days[0][1] = [420, 1320, "warm", true];
  c._renderWide();
  const bar = c.shadowRoot.querySelector('.bar.ed[data-d="0"]');
  bar.getBoundingClientRect = () => ({ left: 0, top: 0, width: 1440, height: 30 });
  const ev = (type, x) => Object.assign(new w.Event(type), { button: 0, clientX: x, clientY: 0 });
  bar.dispatchEvent(ev("pointerdown", 800));
  bar.dispatchEvent(ev("pointermove", 860));
  bar.dispatchEvent(ev("pointerup", 860));
  same(c._ed.days[0][1], [480, 1380, "warm", true]);
});

test("editor: ✕ and a tap beside the window ask first with unsaved changes (#577)", async () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  const q = (sel) => c.shadowRoot.querySelector(`.dlg ${sel}`);
  const beside = () => c.shadowRoot.querySelector(".dlg").click();
  const change = () => {
    c._ed.sel = [0, 1];
    c._renderWide();
    q('.trow .adj[data-t="0"][data-d="1"]').click();
  };
  c._editor(LIVING, 0);
  beside();
  assert(!c._dlg, "nothing changed: closes straight away");

  c._editor(LIVING, 0);
  change();
  beside();
  assert(q(".swsave").textContent === "Save and close");
  beside();
  assert(q(".swstay"), "still asking");
  q(".swstay").click();
  assert(c._dlg && !q(".swstay"));
  q(".dclose").click();
  q(".swdrop").click();
  assert(!c._dlg && !lastSchedule(h));

  c._editor(LIVING, 0);
  change();
  q(".dclose").click();
  q(".swsave").click();
  await new Promise((r) => setTimeout(r, 0));
  same(lastSchedule(h).week[0][1], { time: "07:15", preset: "warm" });
  assert(!c._dlg);
});

test("editor: Presets comes back to the editor with its unsaved changes (#577)", async () => {
  const h = intHass({ [LIVING]: room("Living Room", 20, 19, sched()) });
  const c = render(h);
  const q = (sel) => c.shadowRoot.querySelector(`.dlg ${sel}`);
  c._editor(LIVING, 0);
  c._ed.days[0][1] = [420, 1320, "sleep"];
  c._renderWide();

  q(".openpresets").click();
  q(".dclose").click();
  same(c._ed.days[0][1], [420, 1320, "sleep"]);
  assert(q(".edgrid"), "back in the editor");

  // A removed preset that only an unsaved block used becomes Eco
  q(".openpresets").click();
  const i = c._pd.presets.findIndex((p) => p.id === "sleep");
  q(`.ph[data-h="${i}"]`).click();
  q(".premove").click();
  q(".save").click();
  await new Promise((r) => setTimeout(r, 0));
  assert(q(".edgrid") && !c._ed.P.sleep);
  same(c._ed.days[0], [[0, 1440, "eco"]]);
});

/* ---------------- learning view (#119) ---------------- */

const LEARN = {
  "sensor.heating_learning_progress": [
    "learn_progress",
    st(1, {
      features: 3,
      gas: { proven: true, text: "30 days, steady" },
      night: { proven: false, text: "Night model: 12 of 30 predicted nights, 0 of 1 outdoor bands confirmed" },
      pid: { proven: false, text: "PID advice: 1 of 3 outdoor bands confirmed" },
    }),
  ],
  "sensor.heating_warm_up": [
    "learn_warm_up",
    st("warming_up", { room: "Living Room", start: todayAt(6, 15), start_temperature: 18.2, target: 21 }),
  ],
  "sensor.heating_pid_advice": ["learn_recommendation", st("lower Ki", { check: "2 of 2 warm-ups on the new Ki" })],
  "sensor.heating_night_prediction": ["learn_night_prediction", st("06:15", { last_error: -0.3 })],
  "sensor.heating_heat_up_model": ["learn_heat_up_model", st(2, { text: "- Living Room: 2 bands fitted" })],
  "sensor.heating_hold_profile": [
    "learn_hold_profile",
    st(5, {
      text: "- Coast after top-ups",
      rooms: [
        {
          room: "Living Room",
          top_ups: 5,
          blocks: {
            "0_10": { coasts: 3, median: 0.25, errors: [0.1, -0.2] },
            "15_24": { coasts: 2, median: 0.77, errors: [] },
          },
        },
      ],
    }),
  ],
  "event.heating_learning_events": ["learning", st("2026-12-11T06:00:00+00:00", { event_type: "warm_up_finished" })],
};
const daysAgo = (d, h = 6, m = 10) => {
  const x = new Date();
  x.setDate(x.getDate() - d);
  x.setHours(h, m, 0, 0);
  return x.toISOString();
};
const WARM_UPS = [
  {
    start: daysAgo(3),
    area: "Living Room",
    valid: true,
    kind: "warm_up",
    start_temp: 18,
    target: 21,
    rise_min: 55,
    overshoot: 0.3,
    outdoor_avg: 4,
    params: { kp: 70, ki: 0.3 },
  },
  {
    start: daysAgo(2),
    area: "Living Room",
    valid: false,
    kind: "warm_up",
    invalid_reasons: ["too_short", "odd_reason", "schedule_changed"],
    start_temp: 18,
    target: 21,
    rise_min: 40,
    outdoor_avg: 9,
  },
  {
    start: daysAgo(1),
    area: "Living Room",
    valid: true,
    kind: "warm_up",
    start_temp: 18,
    target: 21,
    rise_min: 45,
    overshoot: 0.1,
    outdoor_avg: 10,
    params: { kp: 70, ki: 0.27 },
  },
  { start: todayAt(14), area: "Office", valid: true, start_temp: 20.7, target: 21, rise_min: 9, overshoot: -0.1 },
];
// The switch from the firmware PID to Flow from the integration (#455): Ki 0.0075 at a flow limit of 40
// and Ki 0.3 at an output scale of 1 are the same effective gain, so no PID change.
const SWITCH_UPS = [
  {
    start: daysAgo(3),
    area: "Living Room",
    valid: true,
    overshoot: 0.2,
    params: { kp: 1.9, ki: 0.0075 },
    schema: 3,
    max_ch: 40,
  },
  {
    start: daysAgo(2),
    area: "Living Room",
    valid: true,
    overshoot: 0.2,
    params: { kp: 76, ki: 0.3 },
    schema: 4,
    max_ch: 40,
  },
  {
    start: daysAgo(1),
    area: "Living Room",
    valid: true,
    overshoot: 0.1,
    params: { kp: 76, ki: 0.5 },
    schema: 4,
    max_ch: 40,
  },
];
const HEAT_UP = [
  { start: daysAgo(3), band: "0_8", prediction: { reach_min: 58 } },
  { start: daysAgo(1), band: "8_15", prediction: { reach_min: 34 } },
];
const NIGHTS = [
  { start: daysAgo(4, 22, 0), valid: true, prediction_error: 0.2 },
  { start: daysAgo(3, 22, 0), valid: true, prediction_error: -0.4 },
  { start: daysAgo(2, 22, 0), valid: false, prediction_error: 0.1 },
];
const CURVE = [
  { start: daysAgo(3), hold_flow: 44 },
  { start: daysAgo(2), hold_flow: 40 },
  { start: daysAgo(1), hold_flow: 36 },
];

function learnHass(o = {}) {
  const h = intHass({ [LIVING]: room("Living Room", 20, 21) });
  Object.entries(LEARN).forEach(([id, [key, state]]) => {
    h.states[id] = state;
    h.entities[id] = { entity_id: id, platform: INT, translation_key: key, device_id: "dev1" };
  });
  h.devices = { dev1: { config_entries: o.entries || ["entry1"] } };
  h.ws = [];
  h.callWS = async (msg) => {
    h.ws.push(msg);
    if (o.fail) throw new Error("no learning");
    const kind = msg.service_data.kind;
    const records = { warm_ups: o.records || WARM_UPS, heat_up: HEAT_UP, nights: NIGHTS, heating_curve: CURVE }[kind];
    return { response: { kind, records } };
  };
  return h;
}
const tabsShown = (c) =>
  [...c.shadowRoot.querySelectorAll(".tab")].filter((t) => t.style.display !== "none").map((t) => t.dataset.v);

test("learning view: a tab only with the learning features, next to Rooms without schedules", () => {
  const noBoiler = { history_hours: 0 };
  assert.strictEqual(
    render(intHass({ [LIVING]: room("Living Room", 20, 21) }), noBoiler)._el.tabs.style.display,
    "none",
  );
  const c = render(learnHass(), noBoiler);
  assert.strictEqual(c._el.tabs.style.display, "");
  same(tabsShown(c), ["rooms", "learning"]);
  c._view = "week"; // not offered without schedules
  c.hass = c._hass;
  assert.strictEqual(c._view, "rooms");
});

test("learning view: the switch from firmware PID to Flow is no PID change, a real change is (#455)", async () => {
  const show = async (records) => {
    const c = render(learnHass({ records }));
    c.shadowRoot.querySelector('.tab[data-v="learning"]').click();
    await new Promise((r) => setTimeout(r, 0));
    return c._el.learnv;
  };
  // Ki 0.0075 at a flow limit of 40 -> Ki 0.3 in Flow: the same effective gain, nothing marked
  const same2 = await show(SWITCH_UPS.slice(0, 2));
  assert.strictEqual(same2.querySelectorAll(".obar").length, 2);
  assert.strictEqual(same2.querySelectorAll(".mark").length, 0);
  assert(!same2.textContent.includes("Since Ki"), same2.textContent);
  // Ki 0.3 -> 0.5 afterwards is a real change: marked, and the average splits there
  const real = await show(SWITCH_UPS);
  same([...real.querySelectorAll(".mark")].length, 1);
  assert.strictEqual(real.querySelector(".mark small").textContent, "Ki 0.30 → 0.50");
  assert(
    real.textContent.includes("Since Ki 0.30 → 0.50: 1 warm-up, average overshoot 0.1° (before: 0.2°)."),
    real.textContent,
  );
});

test("learning view: now, progress bars, graphs with a caption, what it learned", async () => {
  const h = learnHass();
  const c = render(h);
  c.shadowRoot.querySelector('.tab[data-v="learning"]').click();
  assert.strictEqual(c._el.learnv.style.display, "");
  assert.strictEqual(c._el.rooms.style.display, "none");
  assert(c._el.learnv.textContent.includes("Loading"));
  await new Promise((r) => setTimeout(r, 0));
  same(
    h.ws.map((m) => m.service_data.kind),
    ["warm_ups", "heat_up", "nights", "heating_curve"],
  );
  same(h.ws[0], {
    type: "call_service",
    domain: INT,
    service: "get_learning_history",
    service_data: { kind: "warm_ups", days: 60, config_entry_id: "entry1" },
    return_response: true,
  });
  const t = c._el.learnv.textContent;
  assert(t.includes("Living Room warming up from 18.2° to 21.0° since 06:15"), t);
  assert(t.includes("PID advice: lower Ki") && t.includes("2 of 2 warm-ups on the new Ki"));
  assert(
    t.includes("Night model: start the morning warm-up at 06:15") &&
      t.includes("Last night ended 0.3° below the prediction"),
  );
  // Progress: a bar per feature, the count from its text
  const bars = [...c._el.learnv.querySelectorAll(".lbar")];
  same(
    bars.map((b) => b.textContent),
    ["Gas per degree-dayproven", "Night cooldown model12/30", "PID advice1/3"],
  );
  assert.strictEqual(bars[1].querySelector("b").style.width, "40%");
  assert(bars[0].classList.contains("proven"));
  // Warm-ups: a dot per warm-up with a rise time and an outdoor temperature (not the top-up, not the one
  // without outdoor), hollow when not used, the model as a dashed line per band
  const dots = c._el.learnv.querySelectorAll(".lplot .dot[data-g=warm]");
  assert.strictEqual(dots.length, 3);
  assert.strictEqual(c._el.learnv.querySelectorAll(".lplot .dot.hollow").length, 1);
  assert.strictEqual(c._el.learnv.querySelectorAll(".lplot path.mdl").length, 2);
  dots[1].click();
  const detail = c._el.learnv.querySelector('.ldetail[data-g="warm"]').textContent;
  // The main reason first (causes before consequences), the rest after it
  assert(detail.includes("Living Room: 18.0° to 21.0° in 40 min") && detail.includes("9.0° outside"), detail);
  assert(detail.includes("Not used: schedule changed and 2 more (schedule changed, too short, odd reason)"), detail);
  assert(t.includes("Dashed line: what the model expects per outdoor band."), t);
  assert(t.includes("1 not used, mostly: schedule changed."), t);
  // Overshoot: a bar per valid warm-up, the Ki change marked, the caption says what happened since
  assert.strictEqual(c._el.learnv.querySelectorAll(".obar").length, 2);
  assert(c._el.learnv.querySelector(".mark small").textContent === "Ki 0.30 → 0.27");
  assert(t.includes("Since Ki 0.30 → 0.27: 1 warm-up, average overshoot 0.1° (before: 0.3°)."), t);
  // Nights: only valid nights with an error; the caption has the average and the worst
  assert.strictEqual(c._el.learnv.querySelectorAll(".dot.night").length, 2);
  assert(t.includes("Average error 0.3°, inside the 0.3° target. Worst night 0.4°. Above 0: ended warmer"), t);
  // Dates under the dots instead of 1 and 30; the last one stands under the last dot
  const nightTicks = [...c._el.learnv.querySelectorAll(".ticks")][2].querySelectorAll("span");
  assert.strictEqual(nightTicks.length, 2);
  assert(nightTicks[1].style.marginRight.endsWith("%"));
  assert(!/^1$/.test(nightTicks[0].textContent));
  assert(t.includes("2 of 30 nights"));
  // Heating curve: points with the fitted line
  assert.strictEqual(c._el.learnv.querySelectorAll(".dot.curve").length, 3);
  const curveBox = c._el.learnv.querySelector(".dot.curve").parentNode;
  assert(c._el.learnv.querySelector("path.fit"));
  assert(curveBox.lastChild.tagName === "svg", "the fitted line is drawn over the dots");
  assert(t.includes("Heating curve: flow °C"));
  assert(t.includes("Estimated flow temperature the room holds at 5° outside"), t);
  assert(t.includes("Living Room: 2 bands fitted") === false);
  // Overshoot: two rooms, so a legend with a colour each and a line at 0
  assert(c._el.learnv.querySelector(".obar").style.cssText.includes("--c"));
  assert(c._el.learnv.querySelectorAll(".lplot .zero").length >= 2);
  // What it learned: the coast as a table per room, not the text
  const holdBox = c._el.learnv.querySelector(".lhold");
  assert(holdBox.textContent.startsWith("Living Room, 5 top-ups"), holdBox.textContent);
  same([...holdBox.querySelectorAll(".ltable span")].map((x) => x.textContent).slice(4, 12), [
    "before 10:00",
    "0.25°",
    "3",
    "0.15°",
    "after 15:00",
    "0.77°",
    "2",
    "",
  ]);
  assert(!t.includes("- Coast after top-ups"));
  // Same states: nothing fetched or drawn again; a tap opens the sensor
  c.hass = h;
  assert.strictEqual(h.ws.length, 4);
  const seen = [];
  c.addEventListener("hass-more-info", (ev) => seen.push(ev.detail.entityId));
  c._el.learnv.querySelector(".litem").click();
  same(seen, ["sensor.heating_warm_up"]);
  // The warm-up ends: fetched again
  h.states["sensor.heating_warm_up"] = st("idle", {});
  c.hass = h;
  assert.strictEqual(h.ws.length, 8);
  assert(c._el.learnv.textContent.includes("No warm-up right now"));
  h.states["sensor.heating_night_prediction"] = st("learning", {});
  c.hass = h;
  assert(c._el.learnv.textContent.includes("Night model: learning"));
});

test("learning view: zoom the graphs like the boiler graph, the window survives a re-render (#464)", async () => {
  const h = learnHass();
  const c = render(h);
  c.shadowRoot.querySelector('.tab[data-v="learning"]').click();
  await new Promise((r) => setTimeout(r, 0));
  const box = c._el.learnv;
  const plot = (g) => {
    const el = box.querySelector(`.lplot[data-zg="${g}"]`);
    el.getBoundingClientRect = () => ({ left: 0, width: 100, top: 0, height: 150 });
    return el;
  };
  const ptr = (el, type, x) => el.dispatchEvent(new w.MouseEvent(type, { clientX: x, bubbles: true }));
  assert(box.textContent.includes("Drag across the chart to zoom in"));
  assert(!box.querySelector(".bzoom"), "no zoom bar before zooming");
  const [f0, f1] = c._learnRanges.warm.full;
  const width = f1 - f0;
  const dotsIn = () => box.querySelectorAll(".lplot .dot[data-g=warm]").length;
  assert.strictEqual(dotsIn(), 3);
  // A short press on a dot is a tap: it shows the details, nothing zooms
  let el = plot("warm");
  const dot = box.querySelector(".dot[data-g=warm]");
  ptr(el, "pointerdown", 40);
  ptr(el, "pointerup", 42);
  dot.click();
  assert(box.querySelector('.ldetail[data-g="warm"]').textContent.includes("outside"));
  assert(!c._learnZoom.warm);
  // A drag to the first third zooms to it; a click at the end of a drag is swallowed
  ptr(el, "pointerdown", 0);
  ptr(el, "pointermove", 20);
  assert.strictEqual(el.querySelector(".bsel").style.width, "20px");
  ptr(el, "pointerup", 20);
  same(c._learnZoom.warm, [f0, f0 + width * 0.2]);
  assert(box.querySelector(".bzoom").textContent.includes("°"), box.querySelector(".bzoom").textContent);
  assert(dotsIn() < 3);
  // The window survives the re-render that follows every learning event
  c._learnKey = null;
  c._renderLearning(c._learningEntities());
  same(c._learnZoom.warm, [f0, f0 + width * 0.2]);
  assert(box.querySelector(".bzoom"));
  // A drag that began on a dot doesn't open its details
  const shown = box.querySelector('.ldetail[data-g="warm"]');
  shown.textContent = "";
  el = plot("warm");
  ptr(el, "pointerdown", 10);
  ptr(el, "pointermove", 60);
  ptr(el, "pointerup", 60);
  el.dispatchEvent(new w.MouseEvent("click", { bubbles: true, cancelable: true }));
  assert.strictEqual(box.querySelector('.ldetail[data-g="warm"]').textContent, "");
  // Pan, zoom out, ctrl + scroll, reset
  const before = c._learnZoom.warm.slice();
  box.querySelector('[data-zb="warm"] [data-z="right"]').click();
  assert(c._learnZoom.warm[0] > before[0]);
  box.querySelector('[data-zb="warm"] [data-z="out"]').click();
  plot("warm").dispatchEvent(new w.WheelEvent("wheel", { deltaY: -1, clientX: 50, cancelable: true }));
  const unchanged = c._learnZoom.warm.slice();
  plot("warm").dispatchEvent(new w.WheelEvent("wheel", { deltaY: -1, ctrlKey: true, clientX: 50, cancelable: true }));
  assert(c._learnZoom.warm[1] - c._learnZoom.warm[0] < unchanged[1] - unchanged[0]);
  box.querySelector('[data-zb="warm"] [data-z="reset"]').click();
  assert(!c._learnZoom.warm && !box.querySelector(".bzoom"));
  // Never narrower than 2°
  c._setLearnZoom("warm", [0, 0.1]);
  assert(Math.abs(c._learnZoom.warm[1] - c._learnZoom.warm[0] - 2) < 1e-9);
  c._setLearnZoom("warm", null);
  // The heating curve has its own window
  c._setLearnZoom("curve", [f0, f0 + 5]);
  assert(!c._learnZoom.warm && c._learnZoom.curve);
  assert.strictEqual(box.querySelectorAll(".bzoom").length, 1);
  c._setLearnZoom("curve", null);
  // The night graph zooms on whole nights (30 slots, at least 5), the bars on whole warm-ups
  el = plot("night");
  ptr(el, "pointerdown", 0);
  ptr(el, "pointermove", 20);
  ptr(el, "pointerup", 20);
  same(c._learnZoom.night, [0, 6]);
  assert.strictEqual(box.querySelectorAll(".dot.night").length, 2);
  c._setLearnZoom("night", [10, 16]);
  assert.strictEqual(box.querySelectorAll(".dot.night").length, 0);
  assert(box.querySelector('[data-zb="night"]'));
  c._setLearnZoom("night", null);
  // Two bars are fewer than the narrowest window: nothing to zoom
  c._setLearnZoom("over", [0, 1]);
  assert(!c._learnZoom.over && !box.querySelector('[data-zb="over"]'));
  // Without warm-ups the windows are gone
  c._setLearnZoom("warm", [f0, f0 + 5]);
  h.callWS = async () => ({ response: { records: [] } });
  await c._fetchHistory(c._learningEntities());
  same(c._learnZoom, {});
});

test("learning view: a full bar that isn't proven says why; one room names itself; hold falls back to its text", async () => {
  const h = learnHass({ records: WARM_UPS.slice(0, 4) });
  h.states["sensor.heating_learning_progress"] = st(1, {
    features: 3,
    gas: { proven: true, text: "30 days, steady" },
    night: { proven: false, text: "Night model: 30 of 30 predicted nights, 0 of 1 outdoor bands confirmed" },
    pid: { proven: false, text: "PID advice: 3 of 3 outdoor bands confirmed" },
  });
  h.states["sensor.heating_hold_profile"] = st(5, { text: "- Coast after top-ups: Living Room" });
  const c = render(h);
  c.shadowRoot.querySelector('.tab[data-v="learning"]').click();
  await new Promise((r) => setTimeout(r, 0));
  const bars = [...c._el.learnv.querySelectorAll(".lbar")];
  assert(bars[1].classList.contains("stalled") && bars[2].classList.contains("stalled"));
  assert(!bars[0].classList.contains("stalled"));
  assert(bars[1].textContent.includes("Enough nights, not accurate enough yet"), bars[1].textContent);
  assert(bars[2].textContent.includes("Enough data, not proven yet"), bars[2].textContent);
  const t = c._el.learnv.textContent;
  assert(t.includes("Overshoot per warm-up: Living Room"), t);
  assert(!c._el.learnv.querySelector(".lhold"));
  assert(t.includes("Coast after top-ups: Living Room"), t);
});

test("learning view: two systems on one device ask without an entry; errors and no records are said", async () => {
  const h = learnHass({ entries: ["a", "b"], fail: true });
  const c = render(h);
  c._view = "learning";
  c.hass = h;
  await new Promise((r) => setTimeout(r, 0));
  assert.strictEqual(h.ws[0].service_data.config_entry_id, undefined);
  assert(c._el.learnv.textContent.includes("Couldn't load the warm-ups: no learning"));
  const h2 = learnHass({ records: [] });
  const c2 = render(h2);
  c2._view = "learning";
  c2.hass = h2;
  await new Promise((r) => setTimeout(r, 0));
  assert(c2._el.learnv.textContent.includes("No warm-ups recorded yet."));
});

/* ---------------- boiler view (#317) ---------------- */

const FLOW = "sensor.thermostat_water_temperature";
const RET = "sensor.thermostat_return_water_temperature";
const SET = "number.thermostat_central_heating_flow_setpoint";

// History points: [minutes before now, state] -> compressed recorder rows
function hist(rows, attr) {
  const now = Date.now() / 1000;
  return rows.map(([min, s]) => (attr ? { s: "heat", a: { role: s }, lu: now - min * 60 } : { s, lu: now - min * 60 }));
}

function boilerHass(o = {}) {
  const h = intHass({ [LIVING]: room("Living Room", 20, 21), [OFFICE]: room("Office", 19, 20) }, "heating", {
    extra: { [FLOW]: st(45), [RET]: st(35), [SET]: st(50) },
  });
  // 8 short burns of 5 min in the last 2 hours; hot water in the first one; demand all along
  const flame = [[1440, "off"]];
  for (let i = 0; i < 8; i++) flame.push([120 - i * 15, "on"], [115 - i * 15, "off"]);
  const data = {
    [B.boiler]: hist([
      [1440, "off"],
      [125, "on"],
    ]),
    [B.flame]: hist(flame),
    [B.dhw]: hist([
      [1440, "off"],
      [120, "on"],
      [115, "off"],
    ]),
    [FLOW]: hist([
      [1440, "30"],
      [120, "50"],
      [60, "unavailable"],
      [55, "45"],
    ]),
    [RET]: hist([
      [1440, "25"],
      [120, "40"],
      [90, "60"],
      [70, "38"],
    ]),
    [SET]: hist([[1440, "50"]]),
    [B.mod]: hist([
      [1440, "0"],
      [120, "40"],
    ]),
  };
  const rooms = {
    [LIVING]: hist(
      [
        [1440, "reached"],
        [125, "winner"],
      ],
      true,
    ),
    [OFFICE]: hist(
      [
        [1440, "off"],
        [125, "passenger"],
        [30, "calls_for_heat"],
      ],
      true,
    ),
  };
  h.ws = [];
  h.callWS = async (msg) => {
    h.ws.push(msg);
    if (o.fail) throw new Error("no recorder");
    if (msg.no_attributes) return o.data || data;
    return o.rooms || rooms;
  };
  return h;
}

test("boiler view: a tab with the boiler entities, none with history_hours 0", () => {
  same(tabsShown(render(boilerHass())), ["rooms", "boiler"]);
  assert.strictEqual(render(boilerHass(), { history_hours: 0 })._el.tabs.style.display, "none");
});

test("boiler view: burns, short cycling, condensing, spread, rooms that drove and heated along", async () => {
  const h = boilerHass();
  const c = render(h);
  c.shadowRoot.querySelector('.tab[data-v="boiler"]').click();
  assert(c._el.boilv.textContent.includes("Loading"));
  await new Promise((r) => setTimeout(r, 0));
  assert.strictEqual(h.ws.length, 2);
  const [b, r] = h.ws;
  assert.strictEqual(b.type, "history/history_during_period");
  assert(b.minimal_response && b.no_attributes && !r.no_attributes && !r.minimal_response);
  same(b.entity_ids.slice().sort(), [B.boiler, B.dhw, B.flame, B.mod, SET, FLOW, RET].sort());
  same(r.entity_ids, [LIVING, OFFICE]);
  assert(Math.abs(new Date(b.end_time) - new Date(b.start_time) - 24 * 3600000) < 1000);
  const t = c._el.boilv.textContent;
  assert(t.includes("Burner on 40 min · 8 starts"), t);
  assert(t.includes("On average 5 min a burn: short cycling"), t);
  // Heating burns (not hot water): 35 min with a return; 10 min of it at 60°
  assert(t.includes("Condensing 71 % of the heating time"), t);
  assert(t.includes("Flow above return") || /Flow \d+\.\d° above return/.test(t), t);
  assert(t.includes("Drove the boiler: Living Room 2 h 05 min"), t);
  assert(t.includes("Heated along: Office 1 h 35 min"), t);
  assert.strictEqual(c._el.boilv.querySelectorAll(".rlane").length, 2);
  assert(c._el.boilv.querySelector("path.flow").getAttribute("d").split("M").length > 2, "line breaks at unavailable");
  assert(c._el.boilv.querySelector("path.set") && c._el.boilv.querySelector("path.mod"));
  assert(c._el.boilv.querySelector('i.dhw[data-s="dhw"]') && c._el.boilv.querySelector("b.cond"));
  // One tap hides a series, another shows it; kept over a new render
  const lg = () => c._el.boilv.querySelector('.lg[data-k="passenger"]');
  lg().click();
  assert(c._el.boilv.classList.contains("off-passenger") && lg().classList.contains("off"));
  c._boilerKey = null;
  c.hass = h;
  assert(c._el.boilv.classList.contains("off-passenger") && lg().getAttribute("aria-pressed") === "false");
  lg().click();
  assert(!c._el.boilv.classList.contains("off-passenger"));
  // Same states: nothing fetched again; a tap opens the entity
  c.hass = h;
  assert.strictEqual(h.ws.length, 2);
  const seen = [];
  c.addEventListener("hass-more-info", (ev) => seen.push(ev.detail.entityId));
  c._el.boilv.querySelector(".rlane").click();
  same(seen, [LIVING]);
  // Another period: fetched again, with days on the time axis
  c._el.boilv.querySelector('.chip[data-h="72"]').click();
  await new Promise((res) => setTimeout(res, 0));
  assert.strictEqual(h.ws.length, 4);
  assert(Math.abs(new Date(h.ws[2].end_time) - new Date(h.ws[2].start_time) - 72 * 3600000) < 1000);
  assert(c._el.boilv.querySelector('.chip.on[data-h="72"]'));
  assert(/\S+ \d+ \d\d:\d\d/.test(c._el.boilv.querySelector(".ticks span").textContent));
  // After a few minutes open: fetched again
  c._boilerAt -= 6 * 60 * 1000;
  c.hass = h;
  assert.strictEqual(h.ws.length, 6);
});

test("boiler view: one Floor pump band while any room's pump is on, with a legend toggle (#443)", async () => {
  const P1 = "switch.living_pump";
  const P2 = "switch.office_pump";
  const NOPE = "switch.gone_pump";
  const pumpHass = (data) => {
    const h = boilerHass({ data });
    h.states[LIVING].attributes.devices = { pump: P1 };
    h.states[OFFICE].attributes.devices = { pump: P2 };
    h.states[P1] = st("off");
    h.states[P2] = st("off");
    return h;
  };
  const fetched = async (h) => {
    const c = render(h);
    c._view = "boiler";
    c.hass = h;
    await new Promise((r) => setTimeout(r, 0));
    return c;
  };
  // Overlapping and touching runs merge into one band: 100 to 60 min ago, and 30 to 10 min ago
  const data = {
    [B.boiler]: hist([[1440, "off"]]),
    [B.flame]: hist([[1440, "off"]]),
    [P1]: hist([
      [1440, "off"],
      [100, "on"],
      [80, "off"],
    ]),
    [P2]: hist([
      [1440, "off"],
      [90, "on"],
      [60, "off"],
      [30, "on"],
      [10, "off"],
    ]),
  };
  const h = pumpHass(data);
  const c = await fetched(h);
  const ask = h.ws[0].entity_ids;
  assert(ask.includes(P1) && ask.includes(P2) && !ask.includes(NOPE));
  const bars = c._el.boilv.querySelectorAll('i.pump[data-s="pump"]');
  assert.strictEqual(bars.length, 2);
  assert(c._el.boilv.querySelector('.lg[data-k="pump"]').textContent.includes("Floor pump"));
  // The bars have their own strip under the temperature lines, two rows with a floor pump
  assert(c._el.boilv.querySelector(".blane.bstrip.two > .bchart > i.pump"));
  // Zoomed (#471), the band is placed in the same window as the flow lines and the flame
  const { start } = c._boilerHist;
  const at = (min) => start + (1440 - min) * 60000;
  c._setBoilerView([at(80), at(40)]);
  const zoomed = c._el.boilv.querySelectorAll('i.pump[data-s="pump"]');
  assert.strictEqual(zoomed.length, 1);
  assert(Math.abs(parseFloat(zoomed[0].style.left)) < 0.1, zoomed[0].style.left);
  assert(Math.abs(parseFloat(zoomed[0].style.width) - 50) < 0.1, zoomed[0].style.width);
  c._setBoilerView(null);
  c._el.boilv.querySelector('.lg[data-k="pump"]').click();
  assert(c._el.boilv.classList.contains("off-pump"));
  // Pumps that never ran, or rooms without one: no band, no legend item
  const quiet = await fetched(pumpHass({ ...data, [P1]: hist([[1440, "off"]]), [P2]: hist([[1440, "off"]]) }));
  assert(!quiet._el.boilv.querySelector("i.pump") && !quiet._el.boilv.querySelector('.lg[data-k="pump"]'));
  const none = await fetched(boilerHass({ data }));
  assert(!none._el.boilv.querySelector("i.pump"));
  assert(none._el.boilv.querySelector(".blane.bstrip:not(.two)"));
});

test("boiler view: errors, no burner history, no flame, no rooms, no temperatures are said", async () => {
  const run = async (o, config = {}) => {
    const h = boilerHass(o);
    const c = render(h, config);
    c._view = "boiler";
    c.hass = h;
    await new Promise((r) => setTimeout(r, 0));
    return c._el.boilv;
  };
  assert((await run({ fail: true })).textContent.includes("Couldn't load the boiler history: no recorder"));
  const empty = await run({ data: {}, rooms: {} });
  assert(empty.textContent.includes("No burner history in the recorder."));
  assert(!empty.querySelector(".rlanes") && !empty.querySelector("path"));
  // Without a flame entity: central heating on counts, no pumping or condensing line
  const now = hist([
    [1440, "off"],
    [60, "on"],
  ]);
  const ch = await run({ data: { [B.boiler]: now }, rooms: {} }, { flame: null });
  assert(ch.textContent.includes("Central heating on 1 h 00 min · 1 start"), ch.textContent);
  assert(!ch.textContent.includes("Condensing"));
  // Rooms that never drove: says so
  const along = await run({
    data: { [B.boiler]: now },
    rooms: {
      [LIVING]: hist(
        [
          [1440, "off"],
          [60, "passenger"],
        ],
        true,
      ),
    },
  });
  assert(along.textContent.includes("No room drove the boiler"), along.textContent);
});

test("boiler view: drag to zoom, tap opens, pan, zoom out, ctrl + scroll, reset; numbers follow (#317)", async () => {
  const h = boilerHass();
  const c = render(h);
  c._view = "boiler";
  c.hass = h;
  await new Promise((r) => setTimeout(r, 0));
  const box = c._el.boilv;
  assert(box.textContent.includes("Drag across the chart to zoom in"));
  const chart = () => {
    const el = box.querySelector(".bchart");
    el.getBoundingClientRect = () => ({ left: 0, width: 100, top: 0, height: 150 });
    return el;
  };
  const ptr = (el, type, x) => el.dispatchEvent(new w.MouseEvent(type, { clientX: x, bubbles: true }));
  const { start, end } = c._boilerHist;
  const day = end - start;
  // A tap opens the flow temperature
  const seen = [];
  c.addEventListener("hass-more-info", (ev) => seen.push(ev.detail.entityId));
  let el = chart();
  ptr(el, "pointerdown", 10);
  ptr(el, "pointerup", 12);
  same(seen, [FLOW]);
  // A drag shows the stretch, then zooms to it: the last quarter, the short burns
  el = chart();
  ptr(el, "pointerdown", 75);
  ptr(el, "pointermove", 100);
  assert(el.querySelector(".bsel").style.width === "25px");
  ptr(el, "pointerup", 100);
  same(c._boilerView, [start + day * 0.75, end]);
  assert(box.querySelector(".bzoom").textContent.includes("now"), box.querySelector(".bzoom").textContent);
  assert(box.textContent.includes("Burner on 40 min · 8 starts"), box.textContent);
  assert.strictEqual(h.ws.length, 2, "no new fetch");
  // Earlier: the burns are out of view, the numbers say so
  box.querySelector('[data-z="left"]').click();
  same(c._boilerView, [start + day * 0.625, start + day * 0.875]);
  assert(box.textContent.includes("Burner on 0 min · 0 starts"), box.textContent);
  assert(!box.querySelector(".ticks").textContent.includes("now"));
  box.querySelector('[data-z="right"]').click();
  box.querySelector('[data-z="right"]').click();
  same(c._boilerView, [start + day * 0.75, end]);
  box.querySelector('[data-z="out"]').click();
  same(c._boilerView, [start + day * 0.5, end]);
  // ctrl + scroll zooms around the pointer; a plain scroll is left to the page
  el = chart();
  el.dispatchEvent(new w.WheelEvent("wheel", { deltaY: -1, clientX: 100, cancelable: true }));
  same(c._boilerView, [start + day * 0.5, end]);
  chart().dispatchEvent(new w.WheelEvent("wheel", { deltaY: -1, ctrlKey: true, clientX: 100, cancelable: true }));
  assert(Math.abs(end - c._boilerView[0] - (day * 0.5) / 1.25) < 1000, c._boilerView);
  chart().dispatchEvent(new w.WheelEvent("wheel", { deltaY: 1, ctrlKey: true, clientX: 0, cancelable: true }));
  // Never narrower than 10 minutes; a cancelled drag leaves no selection
  c._setBoilerView([start + 1000, start + 2000]);
  assert.strictEqual(c._boilerView[1] - c._boilerView[0], 10 * 60 * 1000);
  el = chart();
  ptr(el, "pointerdown", 10);
  ptr(el, "pointermove", 40);
  ptr(el, "pointercancel", 40);
  assert(!el.querySelector(".bsel"));
  ptr(el, "pointermove", 50);
  ptr(el, "pointerup", 50);
  // The whole period back; another period starts unzoomed
  box.querySelector('[data-z="reset"]').click();
  assert.strictEqual(c._boilerView, null);
  c._setBoilerView([start, start + day / 2]);
  box.querySelector('.chip[data-h="6"]').click();
  assert.strictEqual(c._boilerView, null);
});

/* ---------------- shadow mode (#282) ---------------- */

const SHADOW = "sensor.heating_shadow_report";
function shadowHass(attrs = {}) {
  const h = intHass({ [LIVING]: room("Living Room", 20, 21) });
  h.states[SHADOW] = st(9, {
    started: "2026-12-10",
    heating_from: "flame",
    week: {
      house: {
        days: 7,
        actual_min: 600,
        shadow_min: 480,
        starts: 30,
        starts_per_hour: 3,
        closed_valves_min: 40,
        nobody_home_min: 0,
        start_diff_min: 40,
        stop_diff_min: -20,
        estimate: { m3_per_hour: 1.25, difference_m3: -3.4 },
      },
      rooms: {
        r1: { name: "Living Room", miss_min: 35, over_min: 50, over_max: 0.6, off_heat_min: 0, trv_diff_min: 12 },
        r2: { name: "Office", miss_min: 0, over_min: 0, over_max: 0, off_heat_min: 5, trv_diff_min: 0 },
      },
    },
    estimates: true,
    today: {
      _house: Array.from({ length: 96 }, (_, i) => (i === 26 ? [15, 10] : [0, 0])),
      r1: Array.from({ length: 96 }, (_, i) => (i === 26 ? [15, 0] : i === 27 ? [0, 15] : [0, 0])),
      gone: Array.from({ length: 96 }, () => [0, 0]),
    },
    flags: [{ kind: "closed_valves", start: "2026-12-15T14:10", end: "2026-12-15T14:50" }],
    would: [
      {
        at: "2026-12-18T06:40:00+01:00",
        entity_id: "climate.trv_living",
        service: "climate.set_temperature",
        value: 21,
      },
    ],
    ...attrs,
  });
  h.entities[SHADOW] = { entity_id: SHADOW, platform: INT, translation_key: "shadow_report" };
  return h;
}

test("shadow mode: a banner with the trial day, and the report in its own view", () => {
  const c = render(shadowHass(), { history_hours: 0 });
  assert(c._el.shadown.classList.contains("show"));
  assert(c._el.shadownText.textContent.startsWith("Shadow mode, day 9 of your trial: nothing is controlled"));
  same(tabsShown(c), ["rooms", "shadow"]);
  c._el.shadown.click();
  assert.strictEqual(c._view, "shadow");
  assert.strictEqual(c._el.shadowv.style.display, "");
  const t = c._el.shadowv.textContent;
  assert(t.includes("Last 7 days, measured"), t);
  assert(t.includes("Heating on 10 h 00 min, it would have asked for 8 h 00 min"), t);
  assert(t.includes("30 burner starts, 3.0 an hour"), t);
  assert(t.includes("40 min into closed valves"), t);
  assert(t.includes("On average it would start 40 min later and would stop 20 min earlier"), t);
  assert(t.includes("35 min below target · 50 min over target, up to 0.6°"), t);
  assert(t.includes("TRV target different for 12 min"), t);
  assert(t.includes("5 min heated while off") && t.includes("TRV targets as it would set them"), t);
  assert(t.includes("14:10 to 14:50") && t.includes("heating on while every valve was closed"), t);
  assert(t.includes("climate.trv_living · 21"), t);
  assert(t.includes("Estimate: about 3.4 m³ less gas, from your 1.25 m³ per hour of heating"), t);
  // Today: the house first, then the rooms by name; a room no longer in the report by its key
  const strips = [...c._el.shadowv.querySelectorAll(".sstrip")];
  assert.strictEqual(strips.length, 3);
  const labels = strips.map((x) => x.parentElement.querySelector("b").textContent);
  same(labels, ["House", "Living Room", "gone"]);
  assert.strictEqual(strips[0].querySelectorAll("rect.sw").length, 1);
  assert.strictEqual(strips[0].querySelector("rect.sd").getAttribute("opacity"), "0.67");
  assert.strictEqual(strips[1].querySelectorAll("rect").length, 2);
  // Rendered once per change
  const before = c._el.shadowv.innerHTML;
  c.hass = c._hass;
  assert.strictEqual(c._el.shadowv.innerHTML, before);
  let opened = null;
  c._moreInfo = (e) => (opened = e);
  c._el.shadowv.querySelector("[data-e]").click();
  assert.strictEqual(opened, "climate.trv_living");
});

test("shadow mode: without a heating sensor only room temperatures, and nothing sent yet", () => {
  const c = render(
    shadowHass({
      heating_from: null,
      would: [],
      flags: [],
      today: {},
      week: {
        house: { days: 1 },
        rooms: { r1: { name: "Living Room", miss_min: 0, over_min: 0, off_heat_min: 0, trv_diff_min: 0 } },
      },
    }),
    { history_hours: 0 },
  );
  c._view = "shadow";
  c.hass = c._hass;
  const t = c._el.shadowv.textContent;
  assert(t.includes("Last 1 day, measured"), t);
  assert(t.includes("No sensor says when your heating is on"), t);
  assert(t.includes("No comfort misses or overshoot"), t);
  assert(t.includes("Nothing yet"), t);
  assert(!t.includes("Flags"), t);
  assert(!t.includes("Today"), t);
  // Estimates wait for gas per degree-day, then for an hour of heating with gas
  const est = (estimates, estimate) => {
    const h = shadowHass({ estimates });
    h.states[SHADOW].attributes.week.house.estimate = estimate;
    const x = render(h, { history_hours: 0 });
    x._view = "shadow";
    x.hass = x._hass;
    return x._el.shadowv.textContent;
  };
  assert(est(false, null).includes("Gas estimate once gas per degree-day is proven"));
  assert(est(true, null).includes("Gas estimate after an hour of heating with a gas meter"));
  assert(est(true, { m3_per_hour: 1, difference_m3: 0 }).includes("Estimate: about the same gas"));
  assert(est(true, { m3_per_hour: 1, difference_m3: 2 }).includes("about 2.0 m³ more gas"));
  const none = render(intHass({ [LIVING]: room("Living Room", 20, 21) }), { history_hours: 0 });
  assert(!none._el.shadown.classList.contains("show"));
});

test("shadow mode: what is missing before Control, or ready (#312)", () => {
  const view = (readiness) => {
    const x = render(shadowHass({ readiness }), { history_hours: 0 });
    x._view = "shadow";
    x.hass = x._hass;
    return x._el.shadowv.textContent;
  };
  const waiting = view({
    ready: false,
    missing: ["no_heating_sensor", "learning_off"],
    rooms: [{ room: "Office", warm_ups: 3 }],
    needed: 5,
  });
  assert(waiting.includes("Before Control"), waiting);
  assert(waiting.includes("add a CH active or burner flame sensor"), waiting);
  assert(waiting.includes("switch them on"), waiting);
  assert(waiting.includes("Office3 of 5 warm-ups learned"), waiting);
  const ready = view({ ready: true, missing: [], rooms: [], needed: 5 });
  assert(ready.includes("Ready for Control"), ready);
  assert(!ready.includes("Before Control"), ready);
  assert(!view(undefined).includes("Control, or") && !view(undefined).includes("Ready for Control"));
});

test("translations: the card follows hass.language, Dutch first, English for anything else (#332)", () => {
  const h = intHass({ [LIVING]: room("Living Room", 17, 20, { role: "waiting", is_winner: false }) });
  const en = render(h);
  assert.strictEqual(read(en).rows[0].role, "Waits to heat along");
  assert.strictEqual(en._el.title.textContent, "Heating");
  h.language = "nl-NL";
  const nl = render(h);
  assert.strictEqual(read(nl).rows[0].role, "Wacht om mee te verwarmen");
  assert.strictEqual(nl._el.title.textContent, "Verwarming");
  assert(read(nl).sub.includes("Ketel in rust"), read(nl).sub);
  // A title typed in the card settings stays as typed
  assert.strictEqual(render(h, { title: "Huis" })._el.title.textContent, "Huis");
  h.language = "ru";
  assert.strictEqual(read(render(h)).rows[0].role, RU["Waits to heat along"]);
  // A language without a translation: English
  h.language = "fr";
  assert.strictEqual(read(render(h)).rows[0].role, "Waits to heat along");
  // The language can change while the card is open: texts and the open tab follow
  h.language = "nl";
  const live = render(h);
  live._view = "learning";
  h.language = "en";
  live.hass = h;
  assert.strictEqual(read(live).rows[0].role, "Waits to heat along");
  h.language = "nl";
  live.hass = h;
  assert.strictEqual(read(live).rows[0].role, "Wacht om mee te verwarmen");
  h.language = undefined;
  render(h);
});

test("translations: dialogs, week days and the editor labels in Dutch (#332)", () => {
  const h = intHass({
    [LIVING]: room("Living Room", 17, 20, {
      schedule_state: "active",
      schedule: Array.from({ length: 7 }, () => [{ time: "00:00", preset: "eco" }]),
      presets: [
        { id: "eco", name: "Eco", temperature: 17 },
        { id: "warm", name: "Warm", temperature: 21 },
      ],
      preset_mode: "eco",
    }),
  });
  h.language = "nl";
  const c = render(h, { history_hours: 0 });
  const tabs = [...c.shadowRoot.querySelectorAll(".tab")].map((t) => t.textContent);
  assert(tabs.includes("Ruimtes") && tabs.includes("Week"), tabs.join());
  c._view = "week";
  c.hass = h;
  const week = c._el.weekv.textContent;
  assert(week.includes("ma") && week.includes("zo") && week.includes("Voorinstellingen"), week);
  c._targetTap(LIVING);
  const dlg = c.shadowRoot.querySelector(".dlg").textContent;
  assert(dlg.includes("Aanhouden tot") && dlg.includes("Volgende schemawijziging"), dlg);
  c._closeDialog();
  const Editor = w.customElements.get("heating-control-card-editor");
  const ed = new Editor();
  ed.hass = h;
  assert.strictEqual(ed._schema().find((x) => x.name === "colors").title, "Kleuren");
  h.language = undefined;
  render(h);
});

chain.then(
  () => {
    console.log(`\n${n} tests passed`);
    process.exit(0);
  },
  (err) => {
    console.error(err);
    process.exit(1);
  },
);
