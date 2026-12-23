import { test, expect } from '@playwright/test'

test('app shell loads when offline', async ({ page, context }) => {
  const swPromise = context.waitForEvent('serviceworker')
  await page.goto('/')

  const sw = await swPromise
  expect(sw.url()).toContain('sw.js')
  // The event fires at SW creation — wait until the worker actually
  // controls the page before dropping the network.
  await page.waitForFunction(() => !!navigator.serviceWorker.controller)

  await context.setOffline(true)
  await page.reload()

  await expect(page.getByTestId('app-shell')).toBeVisible()
})

test('offline fallback page renders', async ({ page, context }) => {
  const swPromise = context.waitForEvent('serviceworker')
  await page.goto('/')

  await swPromise
  await page.waitForFunction(() => !!navigator.serviceWorker.controller)
  await context.setOffline(true)

  await page.goto('/nonexistent-page', { waitUntil: 'domcontentloaded' })

  // The NetworkFirst strategy should fall back to /offline.html
  await expect(page.getByTestId('offline-banner')).toBeVisible()
})

test('cache updates when network returns', async ({ page, context }) => {
  const swPromise = context.waitForEvent('serviceworker')
  await page.goto('/')

  await swPromise
  await page.waitForFunction(() => !!navigator.serviceWorker.controller)
  await context.setOffline(true)
  await page.reload()
  await expect(page.getByTestId('app-shell')).toBeVisible()

  await context.setOffline(false)
  await page.reload()
  await expect(page.getByTestId('app-shell')).toBeVisible()
  await expect(page.getByTestId('online-indicator')).toBeVisible()
})
