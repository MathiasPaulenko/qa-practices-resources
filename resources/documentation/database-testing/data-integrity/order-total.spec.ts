import { expect, test } from '@playwright/test';

// Verifies the total rendered in the UI matches what the backend returned.
// Run mock-order-server.js first; DISPLAY_TOTAL can corrupt the UI as a negative control.
const baseURL = process.env.MOCK_ORDER_URL ?? 'http://127.0.0.1:4317';

test('order total matches backend', async ({ page }) => {
  const [response] = await Promise.all([
    page.waitForResponse((candidate) => candidate.url().endsWith('/api/orders/42') && candidate.ok()),
    page.goto(`${baseURL}/orders/42`),
  ]);

  const order = await response.json();
  await expect(page.locator('[data-testid="order-total"]')).toHaveText(
    `$${order.total.toFixed(2)}`
  );
});
