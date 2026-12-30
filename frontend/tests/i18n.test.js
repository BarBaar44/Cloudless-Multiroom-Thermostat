// Every text the card translates is in translations/en.json (the Weblate source file) and has its Dutch
// text with the same {placeholders}; nothing is left over.
const fs = require("fs");
const path = require("path");
const assert = require("assert");
const { cardTexts } = require("../i18n-keys.js");

const keys = cardTexts();
assert(keys.length > 300, `found only ${keys.length} texts: has the tr() call style changed?`);
const read = (f) => JSON.parse(fs.readFileSync(path.join(__dirname, "..", "translations", f), "utf8"));
const EN = read("en.json");
const NL = read("nl.json");
const holes = (t) => (t.match(/\{\w+\}/g) || []).sort().join();

const notInEn = keys.filter((k) => EN[k] !== k);
assert.deepStrictEqual(notInEn, [], `run \`npm run i18n:en\`: not in en.json: ${notInEn.join(" | ")}`);
assert.deepStrictEqual(
  Object.keys(EN).filter((k) => !keys.includes(k)),
  [],
  "run `npm run i18n:en`: en.json has texts the card no longer uses",
);
const missing = keys.filter((k) => !NL[k]);
assert.deepStrictEqual(missing, [], `no Dutch text for: ${missing.join(" | ")}`);
const extra = Object.keys(NL).filter((k) => !keys.includes(k));
assert.deepStrictEqual(extra, [], `Dutch texts nobody uses: ${extra.join(" | ")}`);
// Other languages may lack texts, but what they have keeps the placeholders
for (const f of fs.readdirSync(path.join(__dirname, "..", "translations")))
  for (const [k, v] of Object.entries(read(f)))
    if (v) assert.strictEqual(holes(v), holes(k), `${f}, placeholders differ: ${k}`);
// glossary/nl.tbx: terms the Dutch must not use
const FORBIDDEN =
  /\b(kamers?|planningen?|warmtebronnen?|warmtebron|klimaatentiteiten|klimaatentiteit|kaarten|kaart)\b/i;
for (const v of Object.values(NL)) assert(!FORBIDDEN.test(v), `forbidden Dutch term in: ${v}`);
console.log(`i18n: ${keys.length} texts, all in Dutch`);
