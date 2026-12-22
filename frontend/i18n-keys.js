// The English texts of the card: every tr("..."), trMark("...") and trPlural(n, "one", "many") in src/.
// `npm run i18n:en` writes them to translations/en.json, the source file of the Weblate component.
const fs = require("fs");
const path = require("path");

const S = '"((?:[^"\\\\]|\\\\.)*)"';

function cardTexts(srcDir = path.join(__dirname, "src")) {
  const keys = new Set();
  for (const f of fs.readdirSync(srcDir)) {
    if (!f.endsWith(".js") || f === "i18n.js") continue;
    const code = fs.readFileSync(path.join(srcDir, f), "utf8");
    for (const m of code.matchAll(new RegExp(`\\b(?:tr|trMark)\\(\\s*${S}`, "g"))) keys.add(JSON.parse(`"${m[1]}"`));
    for (const m of code.matchAll(new RegExp(`\\btrPlural\\([^"]*?${S}\\s*,\\s*${S}`, "g"))) {
      keys.add(JSON.parse(`"${m[1]}"`));
      keys.add(JSON.parse(`"${m[2]}"`));
    }
  }
  return [...keys];
}

module.exports = { cardTexts };

if (require.main === module) {
  const en = Object.fromEntries(cardTexts().map((k) => [k, k]));
  fs.writeFileSync(path.join(__dirname, "translations", "en.json"), `${JSON.stringify(en, null, 2)}\n`);
  console.log(`translations/en.json: ${Object.keys(en).length} texts`);
}
