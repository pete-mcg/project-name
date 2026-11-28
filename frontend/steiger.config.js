import { defineConfig } from "steiger";
import fsd from "@feature-sliced/steiger-plugin";

export default defineConfig([
  ...fsd.configs.recommended,
  {
    ignores: ["**/__mocks__/**", "**/*.test.*", "**/*.spec.*"],
  },
  {
    rules: {
      // why: Enforces explicit public APIs in index files rather than `export *` (docs/developer/frontend-layout.md).
      "fsd/no-wildcard-exports": "error",
    },
  },
  {
    ignores: ["src/shared/**"],
    rules: {
      // why: Enforces relative intra-slice and aliased cross-slice imports; excludes `shared/` so cross-segment `@/shared/*` imports (including shadcn) stay valid.
      "fsd/import-locality": "error",
    },
  },
]);
