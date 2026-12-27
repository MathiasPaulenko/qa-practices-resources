import { test, expect } from '@playwright/test';

const READY = '#playground-scenario-host[data-client-ready="true"]';

test.beforeEach(async ({ page }) => {
  await page.goto('/playground/flaky-elements/locator-rot/?seed=42');
  await expect(page.locator(READY)).toBeVisible();
});

test('data-testid survives the mutating id', async ({ page }) => {
  const morph = page.getByTestId('flaky-morph');
  const initialId = await morph.getAttribute('id');

  await morph.click();
  // Every click mutates the id — a locator cached on it is already dead.
  await expect(morph).not.toHaveAttribute('id', initialId!);

  await morph.click();
  await expect(page.locator('#flaky-morph-done')).toBeVisible();
});

test('a locator cached on the id finds nothing after one click', async ({ page }) => {
  const initialId = await page.getByTestId('flaky-morph').getAttribute('id');
  await page.getByTestId('flaky-morph').click();

  // The element is still there — but the id you saved no longer exists.
  await expect(page.locator(`#${initialId}`)).toHaveCount(0);
});

test('identity survives changing button text', async ({ page }) => {
  const chameleon = page.getByTestId('flaky-chameleon');
  // The label cycles through Submit / Send / Confirm / Save on every click,
  // so getByText('Submit') dies on the first mutation. The testid does not.
  for (let i = 0; i < 3; i++) {
    await chameleon.click();
  }
  await expect(page.locator('#flaky-chameleon-done')).toBeVisible();
});

test('finds the zebra no matter where the shuffle puts it', async ({ page }) => {
  // The list order is shuffled per seed — position means nothing here.
  await page.getByTestId('order-item-zebra').click();
  await expect(page.locator('#flaky-order-done')).toBeVisible();
});

test('strict mode rejects a locator that matches 20+ buttons', async ({ page }) => {
  let message = '';
  try {
    await page.locator('button').click({ timeout: 1500 });
  } catch (error) {
    message = (error as Error).message;
  }
  // Playwright refuses to guess which button you meant — and tells you
  // the better locator in the error itself.
  expect(message).toContain('strict mode violation');
});
