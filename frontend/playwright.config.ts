import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 120_000,
  globalSetup: "./tests/e2e/global-setup.ts",
  globalTeardown: "./tests/e2e/global-teardown.ts",
  fullyParallel: false,
  workers: 1,
  reporter: "list",
  use: {
    // eslint-disable-next-line @typescript-eslint/naming-convention -- Playwright requires this option name.
    baseURL: "http://localhost:5173",
    trace: "retain-on-failure",
  },
  expect: {
    timeout: 30_000,
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
