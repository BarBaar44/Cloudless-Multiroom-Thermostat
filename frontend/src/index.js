// Entry of the card bundle (#374): registers the elements. Built by `npm run build` into
// custom_components/cloudless_multiroom_thermostat/www/heating-control-card.js.
import { HeatingControlCard } from "./card.js";
import { HeatingControlCardEditor } from "./editor.js";
import { VERSION } from "./util.js";

if (!customElements.get("heating-control-card")) {
  customElements.define("heating-control-card", HeatingControlCard);
}
if (!customElements.get("heating-control-card-editor")) {
  customElements.define("heating-control-card-editor", HeatingControlCardEditor);
}

// Once, also when a separately installed copy of the card loaded first.
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "heating-control-card"))
  window.customCards.push({
    type: "heating-control-card",
    name: "Cloudless Thermostat Card",
    description:
      "Heating control for every room of Cloudless Multiroom Thermostat (formerly Heating Control Card): the room the boiler heats for, boiler status and pressure warning.",
    preview: true,
  });

console.info(`%c HEATING-CONTROL-CARD %c ${VERSION} `, "background:#ff5722;color:#fff", "");
