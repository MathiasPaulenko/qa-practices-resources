import { expect, test } from '@playwright/test';

// Companion to https://qapractices.com/documentation/data-integrity/
// Verifies the total rendered in the UI matches what the backend actually
// returned — catches the "stored right, displayed wrong" failure mode.
test('order total matches backend', async ({ page }) => {
  const responsePromise = page.waitForResponse('/api/orders/42');
  await page.goto('/orders/42');
  const response = await responsePromise;
  const order = await response.json();
  await expect(page.locator('[data-testid="order-total"]')).toHaveText(
    `$${order.total.toFixed(2)}`
  );
});
