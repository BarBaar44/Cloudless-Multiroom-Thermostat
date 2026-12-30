// Card translations (#332). The English text is the key: `tr("Heating off")`. A language is one file
// (translations/nl.json: { "English text": "vertaling" }, kept in Weblate) added to LANGS below; a text it
// lacks shows in English. translations/en.json is the Weblate source file: `npm run i18n:en` writes it.
// {name} in a text is filled from the second argument: tr("{room} waiting", { room }).
// The HTML of the card is built from strings, so wrap every tr() in esc() there (lint rule card/escaped-html).
import NL from "../translations/nl.json";
import RU from "../translations/ru.json";

const LANGS = { nl: NL, ru: RU };
let lang = "en";

/** Follow Home Assistant's language (hass.language, e.g. "nl" or "nl-BE"). True when it changed. */
export function setLanguage(code) {
  const base = String(code || "en")
    .toLowerCase()
    .split(/[-_]/)[0];
  const next = LANGS[base] ? base : "en";
  const changed = next !== lang;
  lang = next;
  return changed;
}

/** Locale for dates: Home Assistant's language, or the browser's own while the card is in English. */
export const dateLocale = () => (lang === "en" ? undefined : lang);

/** The text in the card's language, English when there is no translation. */
export function tr(text, params) {
  const found = LANGS[lang] && LANGS[lang][text];
  // Weblate can leave an empty text in a new language: English then, not a blank.
  const s = found || text;
  return params ? s.replace(/\{(\w+)\}/g, (m, k) => (k in params ? String(params[k]) : m)) : s;
}

/** Marks a text that is translated later (a table of texts); returns it unchanged. */
export const trMark = (text) => text;

/** One or many: two texts, each with {n} (and the other params). */
export const trPlural = (n, one, many, params) => tr(n === 1 ? one : many, { ...params, n });
