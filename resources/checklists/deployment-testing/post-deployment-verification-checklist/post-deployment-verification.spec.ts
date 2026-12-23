// Post-deployment verification spec — release identity plus a minimal
// production smoke pass for the page or route the release touched.
//
// Usage:
//   BASE_URL=https://app.yourdomain.com EXPECTED_VERSION=2026.12.23 npx playwright test post-deployment-verification.spec.ts --reporter=list
//
// Requires: @playwright/test

import { test, expect } from '@playwright/test';

const baseURL = process.env.BASE_URL || 'http://localhost:3000';
const criticalPath = process.env.CRITICAL_PATH || '/';
const expectedVersion = process.env.EXPECTED_VERSION;

test.describe('post-deployment verification', () => {
  test('health endpoint reports the deployed release', async ({ request }) => {
    const res = await request.get(`${baseURL}/health`);
    expect(res.status()).toBe(200);

    const body = await res.json();
    expect(body.status).toBe('healthy');
    expect(body.version).toBeTruthy();

    if (expectedVersion) {
      expect(body.version).toBe(expectedVersion);
    }
  });

  test('critical route renders without an application error', async ({ page }) => {
    const pageErrors: string[] = [];
    page.on('pageerror', (error) => pageErrors.push(error.message));

    const response = await page.goto(new URL(criticalPath, baseURL).toString());
    expect(response?.status()).toBeLessThan(400);
    await expect(page).not.toHaveTitle(/error|maintenance/i);
    expect(pageErrors).toEqual([]);
  });
});
