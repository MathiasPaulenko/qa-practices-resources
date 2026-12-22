// playwright.config.ts — commented template (Playwright 1.49+)
// Fill [bracketed] values for your project.
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  // ── 1. Tests location and parallelism ────────────────────────────
  testDir: './e2e',                     // where your specs live
  fullyParallel: true,                  // run tests in a file in parallel
  forbidOnly: !!process.env.CI,         // fail CI if test.only slipped in
  workers: process.env.CI ? '50%' : undefined, // local: all cores; CI: half

  // ── 2. Retries and timeouts ──────────────────────────────────────
  retries: process.env.CI ? 2 : 0,      // absorb flake in CI, surface it locally
  timeout: 30_000,                      // per-test cap
  expect: { timeout: 5_000 },           // per-assertion auto-wait cap

  // ── 3. Reporter ──────────────────────────────────────────────────
  reporter: process.env.CI
    ? [['junit', { outputFile: 'results/junit.xml' }], ['github']]
    : [['html', { open: 'never' }]],

  // ── 4. Shared settings for every test ────────────────────────────
  use: {
    baseURL: process.env.BASE_URL ?? 'http://localhost:[3000]',
    trace: 'retain-on-failure',         // 'on' eats CI artifact storage
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    // ignoreHTTPSErrors: true,         // only for self-signed dev certs
  },

  // ── 5. Projects: browser/device matrix ───────────────────────────
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox',  use: { ...devices['Desktop Firefox'] } },
    // Keep mobile scoped — running the full suite twice doubles CI cost:
    // { name: 'mobile', use: { ...devices['Pixel 7'] },
    //   testMatch: /smoke.*\.spec\.ts/ },
  ],

  // ── 6. Local dev server (skip if CI tests against a deployed env) ─
  webServer: {
    command: '[npm run dev]',
    url: 'http://localhost:[3000]/health',
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
