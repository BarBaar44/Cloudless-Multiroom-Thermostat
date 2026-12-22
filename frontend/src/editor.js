import { setLanguage, tr, trMark } from "./i18n.js";
import { COLORS, COLOR_LABELS } from "./util.js";

/* ---------- Visual editor ---------- */

export const SCHEMA = [
  { name: "title", selector: { text: {} } },
  { name: "thermostats", selector: { entity: { domain: "climate", multiple: true } } },
  { name: "show_off", selector: { boolean: {} } },
  { name: "boiler", selector: { entity: { domain: "binary_sensor" } } },
  { name: "hot_water", selector: { entity: { domain: "binary_sensor" } } },
  { name: "flame", selector: { entity: { domain: "binary_sensor" } } },
  { name: "modulation", selector: { entity: { domain: "sensor" } } },
  { name: "ch_enabled", selector: { entity: { domain: ["switch", "input_boolean"] } } },
  { name: "pressure", selector: { entity: { domain: "sensor" } } },
  { name: "fault", selector: { entity: { domain: "binary_sensor" } } },
  { name: "water_flow", selector: { entity: { domain: "sensor" } } },
  { name: "flow_temp", selector: { entity: { domain: "sensor" } } },
  { name: "return_temp", selector: { entity: { domain: "sensor" } } },
  { name: "flow_setpoint", selector: { entity: { domain: ["number", "sensor", "input_number"] } } },
  { name: "history_hours", selector: { number: { min: 0, max: 168, step: 1, mode: "box", unit_of_measurement: "h" } } },
  {
    type: "expandable",
    name: "colors",
    title: trMark("Colors"),
    schema: [
      {
        type: "grid",
        name: "",
        schema: Object.keys(COLORS).map((k) => ({ name: k, label: COLOR_LABELS[k], selector: { text: {} } })),
      },
    ],
  },
  {
    type: "grid",
    name: "",
    schema: [
      {
        name: "pressure_min",
        selector: { number: { min: 0, max: 3, step: 0.1, mode: "box", unit_of_measurement: "bar" } },
      },
      {
        name: "pressure_max",
        selector: { number: { min: 0, max: 4, step: 0.1, mode: "box", unit_of_measurement: "bar" } },
      },
      { name: "step", selector: { number: { min: 0.1, max: 1, step: 0.1, mode: "box", unit_of_measurement: "°" } } },
    ],
  },
];

export const LABELS = {
  title: trMark("Title"),
  thermostats: trMark("Rooms (empty: all rooms of Cloudless Multiroom Thermostat)"),
  show_off: trMark("Show rooms that are off"),
  boiler: trMark("Central heating active"),
  hot_water: trMark("Hot water active"),
  flame: trMark("Flame on"),
  modulation: trMark("Relative modulation level"),
  ch_enabled: trMark("Central heating enabled"),
  pressure: trMark("CH water pressure"),
  fault: trMark("Boiler fault indication"),
  water_flow: trMark("Water flow (L/min, optional)"),
  flow_temp: trMark("Flow water temperature (Boiler view)"),
  return_temp: trMark("Return water temperature (Boiler view)"),
  flow_setpoint: trMark("Flow setpoint (Boiler view, optional)"),
  history_hours: trMark("Boiler view: hours of history (0: no Boiler view)"),
  pressure_min: trMark("Low pressure threshold"),
  pressure_max: trMark("High pressure threshold"),
  step: trMark("Setpoint step"),
};

export async function loadHaForm() {
  if (customElements.get("ha-form")) return;
  const helpers = await window.loadCardHelpers?.();
  if (!helpers) return;
  const card = await helpers.createCardElement({ type: "entities", entities: [] });
  await card.constructor.getConfigElement();
}

export class HeatingControlCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (setLanguage(hass && hass.language) && this._form) this._form.schema = this._schema();
    this._render();
  }

  async connectedCallback() {
    await loadHaForm();
    this._render();
  }

  // The form's schema with the section titles in the card's language.
  _schema() {
    return SCHEMA.map((item) => (item.title ? { ...item, title: tr(item.title) } : item));
  }

  _render() {
    if (!this._hass || !this._config || !customElements.get("ha-form")) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.schema = this._schema();
      this._form.computeLabel = (s) => tr(s.label || LABELS[s.name] || s.name);
      this._form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        const cfg = { ...ev.detail.value };
        if (Array.isArray(cfg.thermostats) && !cfg.thermostats.length) delete cfg.thermostats;
        if (cfg.colors) {
          const col = Object.fromEntries(Object.entries(cfg.colors).filter(([, v]) => v !== "" && v != null));
          if (Object.keys(col).length) cfg.colors = col;
          else delete cfg.colors;
        }
        this._config = cfg;
        this.dispatchEvent(
          new CustomEvent("config-changed", {
            detail: { config: this._config },
            bubbles: true,
            composed: true,
          }),
        );
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    // Objects in YAML (entity + name) show as plain entities in the editor.
    const data = { ...this._config };
    if (Array.isArray(data.thermostats))
      data.thermostats = data.thermostats.map((t) => (typeof t === "string" ? t : t.entity));
    this._form.data = data;
  }
}
