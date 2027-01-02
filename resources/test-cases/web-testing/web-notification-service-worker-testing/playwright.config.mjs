import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.spec.js',
  timeout: 15000,
  retries: 0,
  use: {
    baseURL: 'http://127.0.0.1:41737',
    permissions: ['notifications'],
    channel: 'chromium',
  },
  webServer: {
    command: 'node serve.mjs',
    url: 'http://127.0.0.1:41737/',
    reuseExistingServer: false,
    timeout: 10000,
  },
});
