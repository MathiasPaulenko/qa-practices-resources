import { expect, test } from '@playwright/test';

const URL = 'https://qapractices.com/playground/flaky-elements/timing/?seed=42';

async function acceptCookies(page) {
  const button = page.locator('#cookie-accept');
  if ((await button.count()) > 0) await button.click();
}

test('seeded timing exercises resolve through final-state waits', async ({ page }) => {
  await page.goto(URL);
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  await acceptCookies(page);

  for (let attempt = 0; attempt < 8; attempt += 1) {
    if ((await page.locator('#flaky-race-count').textContent())?.trim() === '2') break;
    await page.locator('#flaky-race-save').click();
    await expect(page.locator('#flaky-race-save')).toBeEnabled();
  }
  await expect(page.locator('#flaky-race-count')).toHaveText('2');
  await expect(page.locator('#flaky-race-done')).toBeVisible();

  await page.locator('#flaky-anim-show').click();
  await page.locator('#flaky-anim-btn').click();
  await expect(page.locator('#flaky-anim-done')).toBeVisible();

  await page.locator('#flaky-cls-arm').click();
  await expect(page.locator('#flaky-cls-btn')).toHaveAttribute('data-cls-phase', 'settled');
  await page.locator('#flaky-cls-btn').click();

  await page.locator('#flaky-debounce-input').fill('query');
  await expect(page.locator('#flaky-debounce-results')).toBeVisible();

  await page.locator('#flaky-neg-submit').click();
  await expect(page.locator('#flaky-neg-state')).toHaveAttribute('data-neg-phase', 'resolved');
});
