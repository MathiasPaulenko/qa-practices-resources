import { test, expect } from '@playwright/test';

const READY = '#playground-scenario-host[data-client-ready="true"]';

test.beforeEach(async ({ page }) => {
  await page.goto('/playground/flaky-elements/timing/?seed=42');
  await expect(page.locator(READY)).toBeVisible();
});

test('the click waits out the entrance animation on its own', async ({ page }) => {
  await page.click('#flaky-anim-show');

  const start = Date.now();
  await page.click('#flaky-anim-btn');
  const elapsed = Date.now() - start;

  // The button ignores clicks while it animates. Playwright waited for the
  // element to stop moving before clicking — no sleep written by hand.
  await expect(page.locator('#flaky-anim-done')).toBeVisible();
  console.log(`click landed after ${elapsed}ms without a single sleep`);
});

test('proof the wait is doing the work: forcing the click loses it', async ({ page }) => {
  await page.click('#flaky-anim-show');

  // force: true skips every actionability check, so the click lands while
  // the button is still sliding in — and the app drops it.
  await page.locator('#flaky-anim-btn').click({ force: true });
  await expect(page.locator('#flaky-anim-btn')).toHaveAttribute('data-settled', 'true');
  await expect(page.locator('#flaky-anim-done')).toBeHidden();
});
