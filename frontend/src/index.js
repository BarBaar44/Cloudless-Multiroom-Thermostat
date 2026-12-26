// Entry of the card bundle (#374): registers the elements. Built by `npm run build` into
// custom_components/cloudless_multiroom_thermostat/www/heating-control-card.js.
import { HeatingControlCard } from "./card.js";
import { HeatingControlCardEditor } from "./editor.js";
import { CloudlessOverviewCard, CloudlessOverviewCardEditor } from "./overview.js";
import { VERSION } from "./util.js";

if (!customElements.get("heating-control-card")) {
  customElements.define("heating-control-card", HeatingControlCard);
}
if (!customElements.get("heating-control-card-editor")) {
  customElements.define("heating-control-card-editor", HeatingControlCardEditor);
}
if (!customElements.get("cloudless-overview-card")) {
  customElements.define("cloudless-overview-card", CloudlessOverviewCard);
}
if (!customElements.get("cloudless-overview-card-editor")) {
  customElements.define("cloudless-overview-card-editor", CloudlessOverviewCardEditor);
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
if (!window.customCards.some((c) => c.type === "cloudless-overview-card"))
  window.customCards.push({
    type: "cloudless-overview-card",
    name: "Cloudless Overview Card",
    description:
      "The whole system of Cloudless Multiroom Thermostat on one screen: the boiler, every room with its sensors and valves, and why each room is heating. For a dashboard view of type Panel.",
    preview: false,
  });

console.info(`%c HEATING-CONTROL-CARD %c ${VERSION} `, "background:#ff5722;color:#fff", "");
