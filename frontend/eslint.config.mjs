// Lint for the bundled Heating Control Card and its tests.
// Run from the repo root: npm --prefix frontend run lint (paths are relative to the root).
import js from "@eslint/js";
import { defineConfig } from "eslint/config";
import globals from "globals";

export default defineConfig([
  {
    files: ["custom_components/cloudless_multiroom_thermostat/www/*.js"],
    extends: [js.configs.recommended],
    languageOptions: { ecmaVersion: 2022, sourceType: "module", globals: { ...globals.browser } },
    // Keep every function small enough to read in one go, like the integration (ruff C90).
    // Split a function rather than raise these.
    rules: {
      complexity: ["error", 10],
      "max-lines-per-function": ["error", { max: 80, skipBlankLines: true, skipComments: true }],
    },
  },
  {
    files: ["frontend/tests/**/*.js"],
    extends: [js.configs.recommended],
    languageOptions: { ecmaVersion: 2022, sourceType: "commonjs", globals: { ...globals.node } },
  },
]);
