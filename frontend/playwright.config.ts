import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  failOnFlakyTests: true,
  forbidOnly: Boolean(process.env["CI"]),
  globalSetup: "./tests/e2e/setup/global-setup.ts",
  globalTeardown: "./tests/e2e/setup/global-teardown.ts",
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
  retries: 1,
  testDir: "./tests/e2e",
  use: {
    // eslint-disable-next-line @typescript-eslint/naming-convention -- why: Playwright requires this option name.
    baseURL: "http://127.0.0.1:8080",
    trace: "on-first-retry",
  },
  workers: 1,
});
