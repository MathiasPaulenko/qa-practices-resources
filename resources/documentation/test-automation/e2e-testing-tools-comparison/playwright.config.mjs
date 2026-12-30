import { defineConfig } from '@playwright/test';

const artifactMode = process.env.ARTIFACTS === '1';

export default defineConfig({
  testDir: './tests/playwright',
  timeout: 45000,
  expect: { timeout: 8000 },
  fullyParallel: true,
  retries: 0,
  workers: 1,
  reporter: process.env.BENCH_REPORTER === 'json' ? 'json' : 'line',
  use: {
    browserName: 'chromium',
    channel: 'chrome',
    headless: true,
    viewport: { width: 1366, height: 900 },
    actionTimeout: 8000,
    navigationTimeout: 20000,
    trace: artifactMode ? 'on' : 'off',
    video: artifactMode ? 'on' : 'off',
    screenshot: artifactMode ? 'on' : 'off'
  },
  outputDir: 'artifacts/playwright'
});
