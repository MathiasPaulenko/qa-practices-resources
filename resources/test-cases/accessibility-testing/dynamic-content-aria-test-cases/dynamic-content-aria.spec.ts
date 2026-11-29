// Run: npx playwright test dynamic-content-aria.spec.ts
// Loads the local fixture via file:// — no server needed.
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { fileURLToPath } from 'node:url';

const fixture = 'file://' + fileURLToPath(new URL('./live-region-demo.html', import.meta.url));

test('fixture has no critical or serious axe violations', async ({ page }) => {
  await page.goto(fixture);
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.filter(v => ['critical', 'serious'].includes(v.impact))).toHaveLength(0);
});

test('polite save status exists before mutation and receives final text', async ({ page }) => {
  await page.goto(fixture);
  const status = page.locator('#save-status');
  await expect(status).toHaveAttribute('aria-live', 'polite');
  await expect(status).toHaveAttribute('aria-atomic', 'true');

  await page.getByRole('button', { name: 'Save' }).click();
  await expect(status).toHaveText('Changes saved');

  const writes = await page.evaluate(() => (window as any).saveStatusWrites);
  expect(writes.at(-1).text).toBe('Changes saved');
});

test('cart summary is atomic enough to preserve numeric context', async ({ page }) => {
  await page.goto(fixture);
  const summary = page.locator('#cart-summary');
  await expect(summary).toHaveAttribute('aria-atomic', 'true');

  await page.getByRole('button', { name: 'Add item' }).click();
  await expect(summary).toHaveText('4 items, total $52');
});

test('high-frequency progress writes are coalesced to the final state', async ({ page }) => {
  await page.goto(fixture);
  await page.getByRole('button', { name: 'Start progress' }).click();
  await expect(page.locator('#progress-status')).toHaveText('Progress complete');

  const writes = await page.evaluate(() => (window as any).progressWrites);
  expect(writes).toHaveLength(1);
  expect(writes[0].text).toBe('Progress complete');
});
