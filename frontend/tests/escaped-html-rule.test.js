// Checks the card/escaped-html lint rule: it must catch a missing esc() and let safe values through.
const assert = require("node:assert/strict");
const path = require("node:path");

async function main() {
  const { ESLint } = require("eslint");
  const rule = (await import(path.join(__dirname, "..", "eslint-rules", "escaped-html.mjs"))).default;
  const eslint = new ESLint({
    overrideConfigFile: true,
    overrideConfig: [
      {
        files: ["**/*.js"],
        languageOptions: { ecmaVersion: 2022, sourceType: "module" },
        plugins: { card: { rules: { "escaped-html": rule } } },
        rules: { "card/escaped-html": "error" },
      },
    ],
  });
  const count = async (code) => (await eslint.lintText(code, { filePath: "x.js" }))[0].messages.length;

  const bad = [
    "const f = (room) => `<b>${room.name}</b>`;",
    "const f = (n) => `<b>${n}</b>`;",
    'const f = (r) => `<i title="${r.label}"></i>`;',
    "const f = (r) => `<b>${r.a || r.name}</b>`;",
    "const f = (r) => `<b>${r.ok ? esc(r.a) : r.name}</b>`;",
    "const f = (r) => `<b>${`<i>${r.name}</i>`}</b>`;",
    "const f = (r) => `<b>${r.name + esc(r.a)}</b>`;",
    "const f = (r) => `<b>${helper(r.name)}</b>`;",
  ];
  for (const code of bad) assert.equal(await count(code), 1, `should fail: ${code}`);

  const good = [
    "const f = (r) => `<b>${esc(r.name)}</b>`;",
    "const f = (r) => `<b>${fmt(r.t)}°</b>`;",
    'const f = (r) => `<b class="x${r.on ? " on" : ""}">${r.n.toFixed(1)}</b>`;',
    'const f = (r) => `<b style="left:${(r.a / 1440) * 100}%">${r.rows.length}</b>`;',
    'const f = (r) => `<ul>${r.items.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>`;',
    'const f = (r) => `<b>${r.ok ? `<i>${esc(r.a)}</i>` : ""}</b>`;',
    "const f = (r) => `<b>${this._head(r.a, r.b)}</b>`;",
    "const f = (r) => `${r.name} has no markup`;",
    "const f = (r) => html`<b>${r.name}</b>`;",
  ];
  for (const code of good) assert.equal(await count(code), 0, `should pass: ${code}`);
  console.log(`escaped-html rule: ${bad.length} bad, ${good.length} good cases ok`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
