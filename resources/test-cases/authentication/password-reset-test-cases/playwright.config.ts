import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './playwright',
  timeout: 90_000,
  expect: { timeout: 20_000 },
  retries: 0,
  use: {
    baseURL: 'https://qapractices.com',
    browserName: 'chromium',
    trace: 'retain-on-failure',
  },
});
