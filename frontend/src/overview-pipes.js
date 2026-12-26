import { esc, fmt } from "./util.js";

/* ---------- Overview card: the pipes (#412) ---------- */
// Supply and return from the boiler to every room, in both layouts. The route is a drawing: nobody knows
// where the real pipes are. overview.js says where water flows; the colours and stripes are in the style.

// Thickness of a pipe, and how far the return lies from the supply, both to the right and down.
const THICK = 5;
const APART = 9;
// The house: the shaft from the wall, the supply in the slab, and the radiators above a room's bottom.
const HOUSE = { shaft: 26, slab: 4, up: 28 };
// The tiles: the shaft in the free strip on the left, the mains above a row. The radiators hang at the top of
// a tile (the style keeps that free); with one tile per row the mains run right under them.
const TILES = { shaft: 4, above: 30, top: 8, under: 36, column: 250, gap: 18, strip: 30 };
// A radiator: its size, how far its pipes reach into it, the space between two and to the tile's sides.
// They get narrower when a room has many, and there are never more than fit.
const HEATER = { width: 62, height: 24, into: 4, stub: 12, gap: 8, side: 14, min: 22 };

// The supply is red and the return blue; how strong says how warm. The whole scale lies where low
// temperature heating runs, so a few degrees show there. Outside it the colour stays the same.
const PALE_SUPPLY = 25;
const DEEP_SUPPLY = 45;
const DEEP_RETURN = 20;
const PALE_RETURN = 40;
// Without a sensor: in the middle.
const NO_SENSOR = 50;

/** How deep the red (hotter) or the blue (cooler) is, 0 to 100, in steps of 5. */
export function waterShade(kind, temp) {
  if (temp === null) return NO_SENSOR;
  const [pale, deep] = kind === "supply" ? [PALE_SUPPLY, DEEP_SUPPLY] : [PALE_RETURN, DEEP_RETURN];
  const part = (temp - pale) / (deep - pale);
  return Math.round(Math.max(0, Math.min(1, part)) * 20) * 5;
}

/**
 * Pipes along one line, away from `from` to both sides. Up to the farthest point with flow they carry
 * water, beyond it they don't.
 * @param {"h" | "v"} dir
 * @param {number} at the line's place on the other axis
 * @param {{ at: number, edge?: boolean }} from edge: it ends exactly there, else it fills the corner
 * @param {{ at: number, on: boolean, edge?: boolean }[]} points
 */
function along(dir, at, from, points) {
  const out = [];
  for (const side of [-1, 1]) {
    const far = (list) => list.reduce((a, p) => ((p.at - a.at) * side > 0 ? p : a), from);
    const wet = far(points.filter((p) => p.on));
    const end = far(points);
    const add = (a, b, on) => {
      if (a === b) return;
      const [low, high] = side > 0 ? [a, b] : [b, a];
      out.push({ dir, at, start: low.at, size: high.at - low.at + (high.edge ? 0 : THICK), on, away: side > 0 });
    };
    add(from, wet, true);
    add(wet, end, false);
  }
  return out;
}

/**
 * The supply or the return as straight pieces.
 * @param {{
 *   boiler: { row: number, x: number, from: number | null },
 *   shaft: number,
 *   rows: { y: number, heaters: { room: string, i: number, x: number, end: number }[] }[],
 * }} places boiler.from: the y its pipe comes down from, null when it leaves the boiler's side at x;
 *   shaft: x of the pipe that joins the rows; x and end: where the pipe of a heater leaves the main and ends
 * @param {(heater: { room: string, i: number }) => boolean} flows
 * @param {number} shift 0 for the supply, APART for the return
 */
function route(places, flows, shift) {
  const { boiler, shaft, rows } = places;
  const wetRow = (row) => row.heaters.some(flows);
  const others = rows.filter((row, i) => i !== boiler.row && row.heaters.length);
  const source = rows[boiler.row].y + shift;
  const side = boiler.from === null;
  const out = [];
  if (!side)
    out.push(...along("v", boiler.x + shift, { at: boiler.from, edge: true }, [{ at: source, on: rows.some(wetRow) }]));
  const main = (row, from, more = []) => {
    const ends = row.heaters.map((h) => ({ at: h.x + shift, on: flows(h) }));
    out.push(...along("h", row.y + shift, from, [...ends, ...more]));
    row.heaters.forEach((h) =>
      out.push(...along("v", h.x + shift, { at: row.y + shift }, [{ at: h.end, edge: true, on: flows(h) }])),
    );
  };
  const joint = { at: shaft + shift };
  const start = side ? { at: boiler.x, edge: true } : { at: boiler.x + shift };
  main(rows[boiler.row], start, others.length ? [{ ...joint, on: others.some(wetRow) }] : []);
  out.push(
    ...along(
      "v",
      shaft + shift,
      { at: source },
      others.map((row) => ({ at: row.y + shift, on: wetRow(row) })),
    ),
  );
  others.forEach((row) => main(row, joint));
  return out;
}

// Pipes with water on top of dry ones, and the supply on top of the return.
const order = (p) => (p.on ? 2 : 0) + (p.kind === "supply" ? 1 : 0);

/** Every piece of pipe for places from housePlaces or tilePlaces, the lowest first. */
export function pipePieces(places, flows) {
  const supply = route(places, flows, 0).map((p) => ({ ...p, kind: "supply", back: !p.away }));
  const back = route(places, flows, APART).map((p) => ({ ...p, kind: "return", back: p.away }));
  return [...supply, ...back].sort((a, b) => order(a) - order(b));
}

const px = (n) => `${fmt(n, 0)}px`;

function pieceHtml(p) {
  const [left, top] = p.dir === "h" ? [p.start, p.at] : [p.at, p.start];
  const cls = `${p.kind} ${p.dir}${p.on ? " on" : ""}${p.back ? " back" : ""}`;
  return `<i class="${esc(cls)}" style="left:${esc(px(left))};top:${esc(px(top))};${p.dir === "h" ? "width" : "height"}:${esc(px(p.size))}"></i>`;
}

const RADIATOR = "M4 3h7v17H4zM14 3h7v17h-7zM24 3h7v17h-7zM34 3h7v17h-7zM44 3h7v17h-7zM2 6h54v2.5H2zM2 14.5h54V17H2z";
const FLOOR_LOOP = "M2 20H58M3 13q5-8 10 0t10 0t10 0t10 0t10 0";

/**
 * What the water warms in a room: a radiator per valve, each with flow while its own valve is open. One loop
 * for a room with a floor pump, one radiator for a room without valves.
 * @returns {{ on: boolean, loop: boolean }[]}
 */
export function heatersOf(view) {
  const { trvs, pump } = view.devs;
  if (pump || !trvs.length) return [{ on: view.flows, loop: !!pump }];
  return trvs.map((t) => ({ on: view.flows && t.open !== false, loop: false }));
}

function heaterHtml(h, { on, loop }) {
  const cls = `oheater${loop ? " loop" : ""}${on ? " on" : ""}`;
  return `<svg class="${esc(cls)}" viewBox="0 0 62 24" preserveAspectRatio="none" style="left:${esc(px(h.left))};top:${esc(px(h.top))};width:${esc(px(h.width))}"><path d="${esc(loop ? FLOOR_LOOP : RADIATOR)}"></path></svg>`;
}

/**
 * The drawing.
 * @param {any} places
 * @param {Map<string, any>} views the rooms (overview.js)
 * @param {{ supply: string, back: string }} labels the texts at the start of the mains, empty for none
 */
export function pipesHtml(places, views, labels) {
  const all = new Map([...views].map(([id, v]) => [id, heatersOf(v)]));
  const heater = (h) => all.get(h.room)[h.i];
  const out = pipePieces(places, (h) => heater(h).on).map(pieceHtml);
  places.rows.forEach((row) => row.heaters.forEach((h) => out.push(heaterHtml(h, heater(h)))));
  const label = (text, y) =>
    out.push(`<span style="left:${esc(px(places.label.x))};top:${esc(px(y))}">${esc(text)}</span>`);
  if (places.label && labels.supply) label(labels.supply, places.label.y - 17);
  if (places.label && labels.back) label(labels.back, places.label.y + APART + THICK);
  return out.join("");
}

// Where an element is inside the box the pipes are drawn in.
function placer(box) {
  const o = box.getBoundingClientRect();
  return (el) => {
    const r = el.getBoundingClientRect();
    return { left: r.left - o.left, right: r.right - o.left, top: r.top - o.top, bottom: r.bottom - o.top };
  };
}

// Side by side in a tile t with their top at `top`: from its left, or against its right side.
function heaterPlaces(room, count, t, top, end, right) {
  const { width: full, gap, side, min } = HEATER;
  const space = t.right - t.left - 2 * side + gap;
  const n = Math.max(1, Math.min(count, Math.floor(space / (min + gap))));
  const width = Math.max(min, Math.min(full, Math.floor(space / n) - gap));
  const first = right ? t.right - side - n * (width + gap) + gap : t.left + side;
  const stub = Math.min(HEATER.stub, (width - APART - THICK) / 2);
  return Array.from({ length: n }, (_, i) => {
    const left = first + i * (width + gap);
    return { room, i, left, top, width, x: left + stub, end };
  });
}

/** Places in the house: the pipes lie in the slab under each row. plan: housePlan (overview-house.js). */
export function housePlaces(box, plan, boilerId, tiles, counts, boilerState) {
  const place = placer(box);
  const slabs = [...box.querySelectorAll(".oslab")];
  const floor = box.querySelector(".ofloor");
  const rows = plan.rows.map((row, i) => ({
    y: place(slabs[i]).top + HOUSE.slab,
    heaters: row.cells
      .filter((id) => id !== boilerId)
      .flatMap((id) => {
        const t = place(tiles.get(id));
        const top = t.bottom - HOUSE.up;
        return heaterPlaces(id, counts.get(id), t, top, top + HEATER.height - HEATER.into, true);
      }),
  }));
  const b = place(boilerState);
  return {
    boiler: {
      row: plan.rows.findIndex((row) => row.cells.includes(boilerId)),
      x: (b.left + b.right - APART - THICK) / 2,
      from: b.bottom + 4,
    },
    shaft: place(floor).left + floor.clientLeft + HOUSE.shaft,
    rows,
    label: null,
  };
}

/** Is there room for only one tile per row? The same sum as the grid in the style. */
export const oneColumn = (roomsBox) => roomsBox.clientWidth - TILES.strip < 2 * TILES.column + TILES.gap;

/** Places in the tile layout: mains above each row of tiles, or inside a tile that has the row to itself. */
export function tilePlaces(box, roomsBox, tiles, counts, boiler, single) {
  const place = placer(box);
  const rows = [];
  let top = null;
  tiles.forEach((el, id) => {
    const t = place(el);
    if (top === null || Math.abs(t.top - top) > 1)
      rows.push({ y: t.top + (single ? TILES.under : -TILES.above), heaters: [] });
    top = t.top;
    const y = t.top + TILES.top;
    const end = y + (single ? HEATER.height - HEATER.into : HEATER.into);
    rows[rows.length - 1].heaters.push(...heaterPlaces(id, counts.get(id), t, y, end, false));
  });
  const first = rows[0].heaters.filter((h) => h.room === rows[0].heaters[0].room);
  const b = place(boiler);
  const r = place(roomsBox);
  const shaft = r.left + TILES.shaft;
  const stacked = b.bottom <= r.top;
  return {
    boiler: { row: 0, x: stacked ? shaft : b.right, from: stacked ? b.bottom : null },
    shaft,
    rows,
    // Next to the pipes of the first tile
    label: single ? null : { x: first[first.length - 1].x + 24, y: rows[0].y },
  };
}
