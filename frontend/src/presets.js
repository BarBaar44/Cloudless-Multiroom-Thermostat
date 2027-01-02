import { tr } from "./i18n.js";
import { newPresetIds, presetCell, presetCellEditor, presetHeadEditor } from "./room-model.js";
import { INTEGRATION, PALETTE, PRESET_COLORS, esc, fmt, holdRepeat, num, typedTemp } from "./util.js";

/** @import { HeatingControlCard } from "./card.js" */

/** @satisfies {ThisType<HeatingControlCard>} */
export const PresetsMixin = {
  // -------------------------------------------------------- presets dialog
  // Rooms by presets: a temperature per room or not used (Off there); add,
  // rename, colour and remove presets. Saved with set_presets.
  // `back` (from the schedule editor) runs instead of closing, with what was saved, if anything.
  _presetsDialog(back = null) {
    const rooms = this._houseRooms(this._rooms()).filter((r) => {
      const s = this._state(r.entity);
      return s && Array.isArray(s.attributes.presets);
    });
    if (!rooms.length) return;
    const first = this._state(rooms[0].entity).attributes;
    const st = {
      rooms,
      presets: first.presets.map((p, i) => ({
        id: p.id,
        name: p.name,
        color: p.color || PRESET_COLORS[p.id] || PALETTE[(i - 2 + PALETTE.length) % PALETTE.length],
      })),
      temps: Object.fromEntries(
        rooms.map((r) => [
          r.entity,
          Object.fromEntries(this._state(r.entity).attributes.presets.map((p) => [p.id, p.temperature])),
        ]),
      ),
      cell: null,
      head: null,
      back,
    };
    this._pd = st;
    this._renderPresets();
  },

  _renderPresets() {
    const st = this._pd;
    const rooms = st.rooms;
    const editor = st.head !== null ? presetHeadEditor(st.presets[st.head]) : st.cell ? presetCellEditor(st) : "";
    const html = `${this._head(tr("Presets"), tr("Heating system"))}
        <div class="pgrid" style="grid-template-columns: minmax(90px,1.4fr) repeat(${st.presets.length}, minmax(64px,1fr))">
          <span></span>${st.presets.map((p, i) => `<button class="ph" data-h="${esc(i)}"><i style="background:${esc(p.color)}"></i>${esc(p.name)}</button>`).join("")}
          ${rooms.map((r) => `<span class="rn">${esc(r.label)}</span>${st.presets.map((p) => presetCell(st, r, p)).join("")}`).join("")}
        </div>
        <div class="hint">${esc(tr("Tap a temperature to change it, or a preset to rename it, pick its colour or remove it. Not used means Off in that room."))}</div>
        ${editor}
        <div class="opt" style="cursor:default"><span><b>${esc(tr("Off"))}</b><small>${esc(tr("uses the system off temperature for every room"))}</small></span></div>
        <div class="dbtns"><button class="btn addp"${st.presets.length >= 10 ? " disabled" : ""}>${esc(tr("+ Add preset"))}</button><button class="btn primary save">${esc(tr("Save"))}</button></div>`;
    this._openDialog(html, (d) => {
      this._wirePresets(d);
      if (st.back) this._dismiss = () => st.back();
    });
  },

  _wirePresets(d) {
    const st = this._pd;
    d.querySelectorAll(".cell").forEach((c) =>
      c.addEventListener("click", () => {
        st.cell = [c.dataset.e, c.dataset.p];
        st.head = null;
        this._renderPresets();
      }),
    );
    d.querySelectorAll(".ph").forEach((c) =>
      c.addEventListener("click", () => {
        st.head = Number(c.dataset.h);
        st.cell = null;
        this._renderPresets();
      }),
    );
    this._wirePresetCell(d);
    this._wirePresetHead(d);
    d.querySelector(".addp").addEventListener("click", () => this._addPreset());
    d.querySelector(".save").addEventListener("click", () => this._savePresets());
  },

  // Clamp to the room's range and snap to its step
  _presetClamp(e, v) {
    const s = this._state(e).attributes;
    const inc = s.target_temp_step || 0.5;
    const snapped = Math.round(v / inc) * inc;
    return Math.round(Math.min(s.max_temp ?? 30, Math.max(s.min_temp ?? 5, snapped)) * 100) / 100;
  },

  // The selected cell's editor: step, type, or not used.
  _wirePresetCell(d) {
    const st = this._pd;
    // Update the value in place, so a held button keeps its pointer
    const paint = () => {
      const [e, pid] = st.cell;
      const v = st.temps[e][pid];
      const inp = d.querySelector(".cval input");
      if (inp) inp.value = fmt(v);
      d.querySelectorAll(".cell.sel").forEach((c) => {
        c.textContent = `${fmt(v)}°`;
      });
    };
    const step = (dir) => {
      const [e, pid] = st.cell;
      const s = this._state(e).attributes;
      st.temps[e][pid] = this._presetClamp(e, st.temps[e][pid] + dir * (s.target_temp_step || 0.5));
      paint();
    };
    holdRepeat(d.querySelector(".cdown"), () => step(-1));
    holdRepeat(d.querySelector(".cup"), () => step(1));
    const typed = d.querySelector(".cval input");
    if (typed) {
      typed.addEventListener("focus", () => typed.select());
      typed.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") typed.blur();
      });
      typed.addEventListener("change", () => {
        const [e, pid] = st.cell;
        const v = typedTemp(typed.value);
        if (v !== null) st.temps[e][pid] = this._presetClamp(e, v);
        paint();
      });
    }
    const nu = d.querySelector(".cedit .nu");
    if (nu)
      nu.addEventListener("click", () => {
        const [e, pid] = st.cell;
        st.temps[e][pid] =
          st.temps[e][pid] === null
            ? (num(this._state(e).attributes.presets.find((p) => p.id === "eco").temperature) ?? 18)
            : null;
        this._renderPresets();
      });
  },

  // The selected preset's editor: name, colour, remove.
  _wirePresetHead(d) {
    const st = this._pd;
    const name = d.querySelector(".pname");
    if (name)
      name.addEventListener("change", () => {
        st.presets[st.head].name = name.value.trim() || st.presets[st.head].name;
        this._renderPresets();
      });
    const color = d.querySelector(".pcolor");
    if (color)
      color.addEventListener("change", () => {
        st.presets[st.head].color = color.value;
        this._renderPresets();
      });
    const rm = d.querySelector(".premove");
    if (rm)
      rm.addEventListener("click", () => {
        const p = st.presets.splice(st.head, 1)[0];
        Object.values(st.temps).forEach((t) => delete t[p.key || p.id]);
        st.head = null;
        this._renderPresets();
      });
  },

  _addPreset() {
    const st = this._pd;
    const key = `new${Date.now()}`;
    st.presets.push({
      key,
      name: tr("Preset {n}", { n: st.presets.length + 1 }),
      color: PALETTE[st.presets.length % PALETTE.length],
    });
    Object.values(st.temps).forEach((t) => {
      t[key] = null;
    });
    st.head = st.presets.length - 1;
    st.cell = null;
    this._renderPresets();
  },

  async _savePresets() {
    const st = this._pd;
    // A new preset gets its id here (as the integration would from its name), so its
    // temperatures go in the same call
    const ids = newPresetIds(st.presets);
    const presets = st.presets.map((p) => ({ id: p.key ? ids[p.key] : p.id, name: p.name, color: p.color }));
    const temperatures = Object.fromEntries(
      Object.entries(st.temps).map(([e, t]) => [
        e,
        Object.fromEntries(Object.entries(t).map(([k, v]) => [ids[k] || k, v])),
      ]),
    );
    if (!(await this._call(INTEGRATION, "set_presets", { presets, temperatures }))) return;
    if (st.back) st.back({ presets, temperatures });
    else this._closeDialog();
  },
};
