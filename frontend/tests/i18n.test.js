// Every text the card translates has its Dutch text, with the same {placeholders}, and no Dutch text is left over.
const fs = require("fs");
const path = require("path");
const assert = require("assert");

const SRC = path.join(__dirname, "..", "src");
const S = '"((?:[^"\\\\]|\\\\.)*)"';
const keys = new Set();
for (const f of fs.readdirSync(SRC)) {
  if (!f.endsWith(".js") || f.startsWith("i18n")) continue;
  const code = fs.readFileSync(path.join(SRC, f), "utf8");
  for (const m of code.matchAll(new RegExp(`\\b(?:tr|trMark)\\(\\s*${S}`, "g"))) keys.add(JSON.parse(`"${m[1]}"`));
  for (const m of code.matchAll(new RegExp(`\\btrPlural\\([^"]*?${S}\\s*,\\s*${S}`, "g"))) {
    keys.add(JSON.parse(`"${m[1]}"`));
    keys.add(JSON.parse(`"${m[2]}"`));
  }
}
assert(keys.size > 300, `found only ${keys.size} texts: has the tr() call style changed?`);

const nlSource = fs.readFileSync(path.join(SRC, "i18n-nl.js"), "utf8");
// The file is an ES module: its object literal is read by evaluating just that
const NL = new Function(`return ${nlSource.slice(nlSource.indexOf("{"), nlSource.lastIndexOf("}") + 1)}`)();
const holes = (t) => (t.match(/\{\w+\}/g) || []).sort().join();

const missing = [...keys].filter((k) => !(k in NL));
assert.deepStrictEqual(missing, [], `no Dutch text for: ${missing.join(" | ")}`);
const extra = Object.keys(NL).filter((k) => !keys.has(k));
assert.deepStrictEqual(extra, [], `Dutch texts nobody uses: ${extra.join(" | ")}`);
for (const [k, v] of Object.entries(NL)) assert.strictEqual(holes(v), holes(k), `placeholders differ: ${k}`);
// glossary/nl.tbx: terms the Dutch must not use
const FORBIDDEN =
  /\b(kamers?|planningen?|warmtebronnen?|warmtebron|klimaatentiteiten|klimaatentiteit|kaarten|kaart)\b/i;
for (const v of Object.values(NL)) assert(!FORBIDDEN.test(v), `forbidden Dutch term in: ${v}`);
console.log(`i18n: ${keys.size} texts, all in Dutch`);
