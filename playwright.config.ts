import { defineConfig, devices } from "@playwright/test";

const baseURL = process.env.FRONTEND_URL ?? process.env.E2E_BASE_URL ?? "http://localhost:3000";

export default defineConfig({
  testDir: "./e2e/specs",
  fullyParallel: false, // workflows share demo accounts; keep deterministic ordering
  workers: 1,
  retries: 0, // never mask flaky behaviour
  forbidOnly: !!process.env.CI,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [["list"], ["html", { open: "never", outputFolder: "e2e/report" }]],
  outputDir: "e2e/test-results",
  use: {
    ignoreHTTPSErrors: !!process.env.E2E_IGNORE_HTTPS_ERRORS, // self-signed certificate in CI and local Docker
    baseURL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    // PW_CHROMIUM_PATH points at an installed Chromium when the pinned Playwright build is not downloaded.
    { name: "chromium", use: { ...devices["Desktop Chrome"], launchOptions: { executablePath: process.env.PW_CHROMIUM_PATH || undefined } } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
  ],
});
