import { defineConfig } from "steiger";
import fsd from "@feature-sliced/steiger-plugin";

export default defineConfig([
  ...fsd.configs.recommended,
  {
    ignores: ["**/__mocks__/**", "**/*.test.*", "**/*.spec.*", "src/test/**"],
  },
  {
    rules: {
      // why: Slices in this project are intentionally scaffolded as reusable units
      // even when only one page currently composes them. Disabling avoids
      // inlining every widget/feature into its sole caller.
      "fsd/insignificant-slice": "off",
    },
  },
]);
