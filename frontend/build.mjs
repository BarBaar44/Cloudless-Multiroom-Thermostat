// Builds the card: bundles the ES modules in src/ into the one file the integration serves
// (#374). Run from frontend/: `npm run build`. `npm run build:check` fails when the committed
// file is not what the sources build to (CI runs it).
import { build } from "esbuild";
import { readFileSync, writeFileSync } from "node:fs";

const OUT = "../custom_components/cloudless_multiroom_thermostat/www/heating-control-card.js";
const BANNER = `/*
 * Cloudless Thermostat Card: https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat (MIT)
 * Built file, do not edit. The sources are in frontend/src/; build with \`npm run build\` in frontend/.
 */`;

const result = await build({
  entryPoints: ["src/index.js"],
  bundle: true,
  format: "iife",
  target: "es2022",
  charset: "utf8",
  legalComments: "none",
  banner: { js: BANNER },
  write: false,
  logLevel: "warning",
});
const code = result.outputFiles[0].text;

if (process.argv.includes("--check")) {
  if (readFileSync(OUT, "utf8") !== code) {
    console.error(`${OUT} is out of date: run \`npm run build\` in frontend/ and commit the result.`);
    process.exit(1);
  }
  console.log(`${OUT} matches the sources.`);
} else {
  writeFileSync(OUT, code);
  console.log(`Built ${OUT}`);
}
