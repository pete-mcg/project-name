import { defineConfig, mergeConfig } from "vitest/config";
import viteConfig from "./vite.config.ts";

export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      clearMocks: true,
      coverage: {
        exclude: ["src/test/**", "src/**/*.d.ts"],
        include: ["src/**/*.{ts,tsx}"],
        thresholds: { branches: 85, functions: 85, lines: 85, statements: 85 },
      },
      environment: "jsdom",
      globals: true,
      include: ["src/**/*.{test,spec}.{ts,tsx}"],
      setupFiles: "./src/test/setup.ts",
    },
  }),
);
