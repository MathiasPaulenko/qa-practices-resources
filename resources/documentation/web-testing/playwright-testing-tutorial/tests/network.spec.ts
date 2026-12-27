import { test, expect } from '@playwright/test';

const READY = '#playground-scenario-host[data-client-ready="true"]';

test('observes the real API call with waitForResponse', async ({ page }) => {
  await page.goto('/playground/network/rest-crud/?seed=42');
  await expect(page.locator(READY)).toBeVisible();

  // This scenario serves its API through a service worker. On the very
  // first visit the worker cannot control the already-open page, so the
  // app asks for one reload — and says so through its own data attributes.
  await expect(page.locator('#net-rest-crud')).toHaveAttribute('data-sw-state', 'active', {
    timeout: 15000,
  });
  const reloadButton = page.locator('#net-reload-controlled');
  if (await reloadButton.isVisible()) {
    await reloadButton.click();
    await expect(page.locator(READY)).toBeVisible();
  }
  await expect(page.locator('#net-rest-crud')).toHaveAttribute('data-sw-lifecycle', 'controlled');

  // Register the wait BEFORE the click that triggers the request,
  // or the response can arrive before you start listening.
  const responsePromise = page.waitForResponse(
    (response) => response.url().includes('/api/items') && response.request().method() === 'GET',
  );
  await page.click('#net-items-refresh');
  const response = await responsePromise;

  expect(response.status()).toBe(200);
  await expect(page.locator('[id^="net-item-row-"]').first()).toBeVisible();
});

test('mocks the API with page.route and renders controlled data', async ({ page }) => {
  // Register routes BEFORE navigating — a route added after goto()
  // misses requests the page makes while loading.
  await page.route('**/api/items**', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: [
          { id: 101, name: 'Mocked keyboard', status: 'active', priority: 'high', revision: 1, notes: '' },
          { id: 102, name: 'Mocked mouse', status: 'paused', priority: 'low', revision: 3, notes: '' },
        ],
        total: 2,
      }),
    });
  });

  await page.goto('/playground/network/rest-crud/?seed=42');
  await expect(page.locator(READY)).toBeVisible();
  await page.click('#net-items-refresh');

  await expect(page.locator('#net-item-row-101')).toBeVisible();
  await expect(page.locator('#net-rest-crud')).toContainText('Mocked mouse');
});

test('a controlling service worker bypasses page.route — block it', async ({ browser }) => {
  // Once the scenario's service worker controls the page, it answers API
  // calls itself and page.route never sees them. For deterministic mocks,
  // block service workers in the test context.
  const context = await browser.newContext({ serviceWorkers: 'block' });
  const page = await context.newPage();

  await page.route('**/api/items**', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: [{ id: 101, name: 'Mocked keyboard', status: 'active', priority: 'high', revision: 1, notes: '' }],
        total: 1,
      }),
    });
  });

  await page.goto('/playground/network/rest-crud/?seed=42');
  await expect(page.locator(READY)).toBeVisible();
  await page.click('#net-items-refresh');

  await expect(page.locator('#net-item-row-101')).toBeVisible();
  await context.close();
});
