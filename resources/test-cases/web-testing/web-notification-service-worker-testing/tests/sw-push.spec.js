import { expect, test } from '@playwright/test';

const ORIGIN = 'http://127.0.0.1:41737';
const SCOPE_URL = `${ORIGIN}/`;

async function openHarness(context, page) {
  const cdp = await context.newCDPSession(page);
  const registrations = [];
  cdp.on('ServiceWorker.workerRegistrationUpdated', (event) => {
    registrations.push(...event.registrations);
  });
  await cdp.send('ServiceWorker.enable');

  await page.goto('/');
  await expect(page.locator('#sw-oracle')).toHaveAttribute('data-sw-state', 'activated');
  await expect
    .poll(() => registrations.some((entry) => entry.scopeURL === SCOPE_URL && !entry.isDeleted))
    .toBe(true);

  const registration = registrations.find((entry) => entry.scopeURL === SCOPE_URL && !entry.isDeleted);
  return { cdp, registration };
}

test('TC-09/10 registers, activates and precaches the shell', async ({ context, page }) => {
  const { registration } = await openHarness(context, page);

  expect(registration.registrationId).toMatch(/^\d+$/);
  await expect
    .poll(() => page.evaluate(() => Boolean(navigator.serviceWorker.controller)))
    .toBe(true);

  const cachedPaths = await page.evaluate(async () => {
    const cache = await caches.open('shell-v1');
    const keys = await cache.keys();
    return keys.map((request) => new URL(request.url).pathname);
  });
  expect(cachedPaths).toEqual(expect.arrayContaining([
    '/',
    '/index.html',
    '/app.css',
    '/app.js',
    '/offline.html',
    '/icon-192.png',
    '/badge-72.png',
  ]));
});

test('TC-04 delivers a Chromium CDP push to the active registration', async ({ context, page }) => {
  const { cdp, registration } = await openHarness(context, page);

  await cdp.send('ServiceWorker.deliverPushMessage', {
    origin: ORIGIN,
    registrationId: registration.registrationId,
    data: JSON.stringify({
      title: 'Order shipped',
      body: '#A-1042 left the warehouse',
      url: '/orders/A-1042',
    }),
  });

  await expect(page.locator('#push-oracle')).toHaveAttribute('data-push-state', 'rendered');
  await expect(page.locator('#push-oracle')).toHaveAttribute('data-last-title', 'Order shipped');
  await expect(page.locator('#push-oracle')).toHaveAttribute('data-last-url', '/orders/A-1042');
});

test('TC-05 malformed CDP payload falls back without killing the worker', async ({ context, page }) => {
  const { cdp, registration } = await openHarness(context, page);

  await cdp.send('ServiceWorker.deliverPushMessage', {
    origin: ORIGIN,
    registrationId: registration.registrationId,
    data: '<not-json{{',
  });

  await expect(page.locator('#push-oracle')).toHaveAttribute('data-push-state', 'rendered');
  await expect(page.locator('#push-oracle')).toHaveAttribute('data-last-title', 'New update');
  await expect(page.locator('#sw-oracle')).toHaveAttribute('data-sw-state', 'activated');
});

test('TC-14 controlled navigation uses the offline fallback', async ({ context, page }) => {
  await openHarness(context, page);
  await expect
    .poll(() => page.evaluate(() => Boolean(navigator.serviceWorker.controller)))
    .toBe(true);

  await context.setOffline(true);
  const response = await page.goto('/orders/offline-only');

  expect(response?.status()).toBe(200);
  await expect(page.locator('h1')).toHaveText('Offline fallback');
  await expect(page.locator('[data-offline-state]')).toHaveAttribute('data-offline-state', 'served');
});
