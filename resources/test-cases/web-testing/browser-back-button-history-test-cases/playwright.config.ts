import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  testMatch: /history-contract\.spec\.ts/,
  timeout: 20_000,
  retries: 0,
  workers: 1,
  reporter: [['list']],
  use: {
    baseURL: 'http://localhost:4173',
    trace: 'off',
    screenshot: 'off',
    video: 'off',
  },
  webServer: {
    command: 'node fixture/server.mjs',
    url: 'http://localhost:4173/__health',
    reuseExistingServer: false,
    timeout: 10_000,
  },
});
