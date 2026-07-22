// Settings using `!!process.env.CI` are kept for future workflows; GitHub Actions does not run E2E tests yet.
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 5 * 60_000,
  forbidOnly: !!process.env.CI,
  failOnFlakyTests: true,
  retries: process.env.CI ? 2 : 1,
  globalSetup: "./tests/e2e/setup/global-setup.ts",
  globalTeardown: "./tests/e2e/setup/global-teardown.ts",
  workers: 1,
  use: {
    // eslint-disable-next-line @typescript-eslint/naming-convention -- Playwright requires this option name.
    baseURL: "http://localhost:5173",
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
});
