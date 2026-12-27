// The boiler PID's settings (#411): the Kp, Ki and Kd numbers of the boiler's thermostat (thermostat.yaml),
// in a window of the overview card. The numbers are the ones chosen on the integration's learning page.
import { esc, num } from "./util.js";
import { tr, trMark } from "./i18n.js";

const GAINS = [
  ["kp", "Kp", trMark("How hard it heats for each degree a room is short")],
  ["ki", "Ki", trMark("How fast it adds heat while a room stays short")],
  ["kd", "Kd", trMark("How much it holds back while a room warms up fast")],
];

/** The gains that have a readable number: [{ id, name, why, value, min, max }]. */
export function pidGains(known, stateOf) {
  return GAINS.flatMap(([key, name, why]) => {
    const s = known[key] && stateOf(known[key]);
    const value = s ? num(s.state) : null;
    if (value === null) return [];
    return [{ id: known[key], name, why, value, min: num(s.attributes.min), max: num(s.attributes.max) }];
  });
}

/** The window's content below its title. Without `edit` (not an administrator) the values only show. */
export function pidHtml(gains, edit) {
  const rows = gains
    .map((g) => {
      const range = g.min === null || g.max === null ? "" : tr("{min} to {max}", { min: g.min, max: g.max });
      return `<label class="opid"><span><b>${esc(g.name)}</b><small>${esc(tr(g.why))}</small></span>
        <span><input type="number" step="any" inputmode="decimal" data-id="${esc(g.id)}" value="${esc(g.value)}"${edit ? "" : " disabled"}><small>${esc(range)}</small></span></label>`;
    })
    .join("");
  const note = `<div class="hint">${esc(tr("These set how the boiler reacts for the whole house. Change one at a time, a little, and watch a few warm-ups before the next."))}</div>`;
  return `${rows}${note}<div class="dbtns"><button class="btn cancel">${esc(edit ? tr("Cancel") : tr("Close"))}</button>${
    edit ? `<button class="btn primary save">${esc(tr("Save"))}</button>` : ""
  }</div>`;
}

/** What was typed: the changed gains as [{ id, value }], or null when a value is empty or out of range. */
export function pidChanges(gains, typed) {
  const out = gains.map((g) => ({ g, value: num(typed(g.id)) }));
  const wrong = ({ g, value }) => value === null || value < (g.min ?? -Infinity) || value > (g.max ?? Infinity);
  if (out.some(wrong)) return null;
  return out.filter(({ g, value }) => value !== g.value).map(({ g, value }) => ({ id: g.id, value }));
}
