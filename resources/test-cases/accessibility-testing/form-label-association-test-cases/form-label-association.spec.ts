import { test, expect } from '@playwright/test';

test('explicit label focuses the control', async ({ page }) => {
  await page.setContent(`
    <label for="work-email">Work email</label>
    <input id="work-email" name="email" type="email">
  `);

  const input = page.getByLabel('Work email');
  await expect(input).toHaveCount(1);
  await page.getByText('Work email').click();
  await expect(input).toBeFocused();
});

test('implicit wrapping label works without for', async ({ page }) => {
  await page.setContent(`
    <label>Full name <input name="fullName" autocomplete="name"></label>
  `);

  const input = page.getByLabel('Full name');
  await input.fill('Ada Lovelace');
  await expect(input).toHaveValue('Ada Lovelace');
});

test('aria-label names an icon-only search input', async ({ page }) => {
  await page.setContent(`
    <input type="search" aria-label="Search documentation">
  `);

  await expect(page.getByLabel('Search documentation')).toBeEditable();
});

test('aria-labelledby uses existing visible text', async ({ page }) => {
  await page.setContent(`
    <h2 id="billing-heading">Billing address</h2>
    <input aria-labelledby="billing-heading" name="billing">
  `);

  await expect(page.getByLabel('Billing address')).toBeEditable();
});

test('duplicate ids are detected before trusting the association', async ({ page }) => {
  await page.setContent(`
    <label for="email">Email</label>
    <input id="email" name="first">
    <input id="email" name="second">
  `);

  await expect(page.locator('[id="email"]')).toHaveCount(2);
  await page.getByText('Email').click();
  await expect(page.locator('input[name="first"]')).toBeFocused();
});

test('broken for reference is rejected', async ({ page }) => {
  await page.setContent(`
    <label for="missing-email">Email</label>
    <input id="actual-email" name="email">
  `);

  const missing = await page.evaluate(() => document.getElementById('missing-email'));
  expect(missing).toBeNull();
  await page.getByText('Email').click();
  await expect(page.locator('#actual-email')).not.toBeFocused();
});

test('placeholder alone is not accepted as a label', async ({ page }) => {
  await page.setContent(`<input placeholder="Phone number">`);

  await expect(page.getByLabel('Phone number')).toHaveCount(0);
  const input = page.locator('input');
  await expect(input).not.toHaveAttribute('aria-label', /.+/);
  await expect(input).not.toHaveAttribute('aria-labelledby', /.+/);
});

test('visible text and aria-label mismatch is detectable', async ({ page }) => {
  await page.setContent(`
    <label for="site-search">Search</label>
    <input id="site-search" type="search" aria-label="Find articles">
  `);

  const visibleText = (await page.locator('label').innerText()).trim();
  const ariaName = await page.locator('#site-search').getAttribute('aria-label');
  expect(ariaName).toBeTruthy();
  expect(ariaName).not.toContain(visibleText);
});
