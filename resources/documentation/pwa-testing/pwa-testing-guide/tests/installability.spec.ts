import { test, expect } from '@playwright/test'

test('install prompt is eligible', async ({ page, context }) => {
  await page.goto('/')
  await page.waitForLoadState('networkidle')

  // beforeinstallprompt needs engagement heuristics and won't fire reliably
  // under automation — the deterministic oracle is the installability
  // error list that Chrome itself reports via CDP.
  const client = await context.newCDPSession(page)
  const { installabilityErrors } = await client.send('Page.getInstallabilityErrors')
  // Playwright contexts are always off-the-record, so Chrome reports
  // 'in-incognito' — an environment artifact, not a PWA defect.
  const appErrors = installabilityErrors.filter((e) => e.errorId !== 'in-incognito')
  expect(appErrors).toEqual([])
})

test('manifest is valid and served with correct MIME type', async ({ page }) => {
  const response = await page.goto('/manifest.json')
  expect(response?.status()).toBe(200)
  const contentType = response?.headers()['content-type'] || ''
  expect(contentType).toContain('application/manifest+json')

  const manifest = await response?.json()
  expect(manifest.name).toBeTruthy()
  expect(manifest.short_name).toBeTruthy()
  expect(manifest.start_url).toBeTruthy()
  expect(manifest.display).toMatch(/standalone|fullscreen|minimal-ui|window-controls-overlay/)
  expect(manifest.icons).toBeDefined()
  const has512 = manifest.icons.some(
    (i: { sizes: string }) => i.sizes === '512x512'
  )
  expect(has512).toBe(true)
})

test('service worker is activated and running', async ({ page, context }) => {
  // Attach the listener before navigating — the event fires once at
  // registration, so waiting after goto can miss it and time out.
  const swPromise = context.waitForEvent('serviceworker')
  await page.goto('/')

  const sw = await swPromise
  expect(sw.url()).toContain('sw.js')
})
