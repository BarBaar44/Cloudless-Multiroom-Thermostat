// Lint for the Heating Control Card sources (src/), its build script and its tests.
// Run from the repo root: npm --prefix frontend run lint (paths are relative to the root).
import js from "@eslint/js";
import { defineConfig } from "eslint/config";
import globals from "globals";
import escapedHtml from "./eslint-rules/escaped-html.mjs";

export default defineConfig([
  {
    files: ["frontend/src/**/*.js"],
    extends: [js.configs.recommended],
    languageOptions: { ecmaVersion: 2022, sourceType: "module", globals: { ...globals.browser } },
    // Keep every function small enough to read in one go, like the integration (ruff C90).
    // Split a function rather than raise these.
    plugins: { card: { rules: { "escaped-html": escapedHtml } } },
    rules: {
      "card/escaped-html": "error",
      complexity: ["error", 10],
      "max-lines-per-function": ["error", { max: 80, skipBlankLines: true, skipComments: true }],
    },
  },
  {
    files: ["frontend/build.mjs", "frontend/eslint-rules/*.mjs"],
    extends: [js.configs.recommended],
    languageOptions: { ecmaVersion: 2022, sourceType: "module", globals: { ...globals.node } },
  },
  {
    files: ["frontend/tests/**/*.js"],
    extends: [js.configs.recommended],
    languageOptions: { ecmaVersion: 2022, sourceType: "commonjs", globals: { ...globals.node } },
  },
]);
