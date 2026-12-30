import { expect, test } from '@playwright/test';

const URL = 'https://qapractices.com/playground/network/rest-crud/?seed=42';

async function prepare(page, url = URL) {
  await page.goto(url);
  await expect(page.locator('#playground-scenario-host[data-client-ready=true]')).toBeVisible();
  const cookie = page.locator('#cookie-accept');
  if ((await cookie.count()) > 0) await cookie.click();
  const root = page.locator('#net-rest-crud');
  await expect(root).toHaveAttribute('data-sw-state', 'active');
  if ((await root.getAttribute('data-sw-lifecycle')) === 'uncontrolled-reload-required') {
    await page.locator('#net-reload-controlled').click();
    await expect(root).toHaveAttribute('data-sw-lifecycle', 'controlled');
  }
  return root;
}

test('seeded REST CRUD traffic can be observed', async ({ page }) => {
  const root = await prepare(page);
  const listResponse = page.waitForResponse((response) => response.url().includes('/api/items') && response.request().method() === 'GET');
  await page.locator('#net-items-refresh').click();
  const response = await listResponse;
  expect(response.status()).toBe(200);
  const payload = await response.json();
  expect(payload.total).toBe(23);
  await expect(root).toHaveAttribute('data-items-count', '23');
  await expect(root).toHaveAttribute('data-pending-requests', '0');
});
