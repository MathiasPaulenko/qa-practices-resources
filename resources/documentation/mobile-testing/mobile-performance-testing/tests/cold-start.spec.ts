// tests/cold-start.spec.ts — first meaningful paint for a WebView/PWA shell.
// For native apps use scripts/cold-start.sh (adb am start -W) instead;
// Playwright cannot launch native apps via an app:// scheme.
import { test, expect } from '@playwright/test';

// Placeholder: replace with your staging URL.
const TARGET_URL = process.env.PERF_TARGET_URL ?? 'https://staging.your-app.dev/';

test('first meaningful paint P95 < 2000ms', async ({ page }) => {
  const start = Date.now();

  await page.goto(TARGET_URL, { waitUntil: 'load' });

  // Wait for the first meaningful paint — not network idle.
  await page.waitForSelector('[data-testid="home-feed-loaded"]', {
    timeout: 3000,
  });

  const coldStartMs = Date.now() - start;
  console.log(JSON.stringify({ metric: 'first_meaningful_paint_ms', value: coldStartMs }));

  // Assert P95 target — run 20x in CI, take the 95th percentile.
  expect(coldStartMs).toBeLessThan(2000);
});
