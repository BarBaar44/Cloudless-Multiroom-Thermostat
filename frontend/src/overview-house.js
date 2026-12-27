import { num } from "./util.js";

/* ---------- Overview card: the house layout (#479) ---------- */
// Which room is on which floor, from Home Assistant's own areas and floors, and how the cells are divided
// over the width. No drawing here: overview.js places the tiles, overview-style.js makes it a house.

// The boiler's cell in a row, next to the rooms' entity ids.
export const BOILER = "";
export const LAYOUTS = ["house", "tiles"];

// Below this width: one room per row, and no rooms under a sloped roof.
const NARROW = 700;
// A card that was narrow counts as wide again from here: wider than a phone on its side, so turning it changes nothing.
const WIDE_AGAIN = 960;
const MIN_CELL = 250; // the same as a tile in the tile layout
const WIDE_CELL = 470; // a room this wide has its devices next to the temperature
const GAP = 8;
// What a row loses to the walls, the floor's name and the pipes' shaft: wide and narrow screens.
const SIDES = { wide: 96, narrow: 66 };
// How far the sloped roof comes in on each side, as a part of the width (--slope in the style).
const SLOPE = 0.12;

// The floor of an entity: its own area, else its device's.
function floorOfEntity(hass, id) {
  const { entities = {}, devices = {}, areas = {}, floors = {} } = hass;
  const ent = entities[id] || {};
  const device = devices[ent.device_id] || {};
  const area = areas[ent.area_id || device.area_id] || {};
  return floors[area.floor_id] ? area.floor_id : null;
}

/** The first floor known for one of these entities, or null. */
export function floorOf(hass, ids) {
  for (const id of ids) {
    const floor = id && floorOfEntity(hass, id);
    if (floor) return floor;
  }
  return null;
}

/** A room's entities, the one that says best where it is first. */
export const roomEntities = (id, devices) => {
  const d = devices || {};
  return [id, d.sensor, ...(d.trvs || []), ...(d.windows || [])];
};

// Highest first. Levels are optional in Home Assistant: if a floor has none, its own order counts.
function sortFloors(floors) {
  const leveled = floors.every((f) => num(f.level) !== null);
  return leveled ? [...floors].sort((a, b) => b.level - a.level) : floors;
}

// The floor of a boiler nobody placed: the lowest one that is not a basement.
function boilerFloor(floors) {
  const above = floors.filter((f) => !(f.level < 0));
  return above[above.length - 1] || floors[0];
}

/**
 * The rooms on their floors, top first.
 * @param {{ entity: string, floor: string | null }[]} rooms in the order they are shown
 * @param {string | null} boiler the boiler's floor
 * @param {Record<string, any>} registry Home Assistant's floors by id
 * @returns {{ floors: { id: string, name: string, level: number, cells: string[] }[], loose: string[] }}
 *   loose: rooms without a floor while others have one
 */
export function placeRooms(rooms, boiler, registry) {
  const used = new Set(rooms.map((r) => r.floor).filter(Boolean));
  if (!used.size)
    return { floors: [{ id: "", name: "", level: 0, cells: [BOILER, ...rooms.map((r) => r.entity)] }], loose: [] };
  if (boiler) used.add(boiler);
  const known = Object.keys(registry).filter((id) => used.has(id));
  const floors = sortFloors(known.map((id) => registry[id])).map((f) => ({
    id: f.floor_id,
    name: f.name,
    level: num(f.level) ?? 0,
    cells: rooms.filter((r) => r.floor === f.floor_id).map((r) => r.entity),
  }));
  const home = floors.find((f) => f.id === boiler) || boilerFloor(floors);
  home.cells.unshift(BOILER);
  return { floors, loose: rooms.filter((r) => !r.floor).map((r) => r.entity) };
}

/** Cells over as few rows as fit, about as many in each. */
export function splitRows(cells, columns) {
  const count = Math.ceil(cells.length / columns);
  const out = [];
  for (let i = 0, at = 0; i < count; i++) {
    const n = Math.ceil((cells.length - at) / (count - i));
    out.push(cells.slice(at, at + n));
    at += n;
  }
  return out;
}

const cellWidth = (room, n) => (room - GAP * (n - 1)) / n;

/**
 * The rows of the house for a card this wide, top first.
 * @returns {{ rows: { name: string, cells: string[], wide: boolean, loft: boolean, below: boolean, last: boolean }[],
 *   loose: string[], looseWide: boolean, narrow: boolean, floors: boolean }}
 *   wide: devices next to the temperature; loft: under the sloped roof; below: under the ground;
 *   last: the bottom row of its floor
 */
export function housePlan(placed, width) {
  const { floors, loose } = placed;
  const narrow = width < NARROW;
  const room = width - (narrow ? SIDES.narrow : SIDES.wide);
  const columns = narrow ? 1 : Math.max(1, Math.floor((room + GAP) / (MIN_CELL + GAP)));
  const rows = [];
  floors.forEach((f, i) => {
    const under = width * (1 - 2 * SLOPE) - SIDES.wide / 2;
    const loft = !narrow && !i && floors.length > 1 && f.cells.length <= 2 && under >= MIN_CELL * f.cells.length;
    splitRows(f.cells, columns).forEach((cells, k, all) =>
      rows.push({
        name: k ? "" : f.name,
        cells,
        wide: cellWidth(loft ? under : room, cells.length) >= WIDE_CELL,
        loft,
        below: f.level < 0,
        last: k === all.length - 1,
      }),
    );
  });
  const looseWide = !narrow && cellWidth(width, Math.min(columns, loose.length)) >= WIDE_CELL;
  return { rows, loose, looseWide, narrow, floors: !!floors[0].id };
}

/** Whether the card is as narrow as on a phone. was: the last answer, which a phone on its side keeps. */
export const phoneWide = (width, was) => width < (was ? WIDE_AGAIN : NARROW);

/**
 * The layout to show: chosen on this device, else the card's setting, else a house once there are floors.
 * On a phone tiles: with one room per row little is left of the house's shape.
 */
export function pickLayout(chosen, setting, hasFloors, phone) {
  const own = LAYOUTS.includes(setting) ? setting : null;
  // A choice counts until the card's setting changes
  if (chosen && LAYOUTS.includes(chosen.layout) && chosen.setting === own) return chosen.layout;
  return own || (hasFloors && !phone ? "house" : "tiles");
}
