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

test('injects a 503 into the pass-through REST lane', async ({ page }) => {
  await prepare(page);
  await page.route('**/playground/network/api/items**', async (route) => {
    await route.fulfill({
      status: 503,
      contentType: 'application/json',
      body: JSON.stringify({ status: 503, error: { code: 'injected-by-test' } })
    });
  });
  await prepare(page, `${URL}&injectable=1`);
  await page.locator('#net-items-refresh').click();
  await expect(page.locator('#net-rest-crud')).toHaveAttribute('data-last-request', /→ 503/);
  await page.unroute('**/playground/network/api/items**');
});
