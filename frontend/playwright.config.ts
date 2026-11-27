import { defineConfig, devices } from "@playwright/test";

const CI_RETRIES = 2;
const LOCAL_RETRIES = 1;
const isCi = Boolean(process.env.CI);
let retries = LOCAL_RETRIES;
if (isCi) {
  retries = CI_RETRIES;
}

export default defineConfig({
  failOnFlakyTests: true,
  forbidOnly: isCi,
  globalSetup: "./tests/e2e/setup/global-setup.ts",
  globalTeardown: "./tests/e2e/setup/global-teardown.ts",
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
  retries,
  testDir: "./tests/e2e",
  timeout: 60_000,
  use: {
    // eslint-disable-next-line @typescript-eslint/naming-convention -- why: Playwright requires this option name.
    baseURL: "http://127.0.0.1:8080",
    trace: "on-first-retry",
  },
  workers: 1,
});
