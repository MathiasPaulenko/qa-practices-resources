import { defineConfig } from '@playwright/test';

// Capture config: records the MFA lockout sequence as a webm video.
// Run with: npx playwright test --config=playwright.capture.config.ts
export default defineConfig({
  testDir: './capture',
  timeout: 120_000,
  retries: 0,
  workers: 1,
  use: {
    baseURL: 'https://qapractices.com',
    browserName: 'chromium',
    video: { mode: 'on', size: { width: 1280, height: 800 } },
    launchOptions: { slowMo: 120 },
  },
});
