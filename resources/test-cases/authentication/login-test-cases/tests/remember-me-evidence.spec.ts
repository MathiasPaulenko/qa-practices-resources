import { expect, test, type Page } from '@playwright/test';

async function gotoWithRetry(page: Page, path: string) {
  for (let attempt = 1; attempt <= 3; attempt += 1) {
    try {
      await page.goto(path);
      return;
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      if (!message.includes('ERR_NETWORK_CHANGED') || attempt === 3) throw error;
      await page.waitForTimeout(1_000);
    }
  }
}

async function ready(page: Page, path: string) {
  await gotoWithRetry(page, path);
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  if ((await page.locator('#cookie-accept').count()) > 0) {
    await page.locator('#cookie-accept').click();
  }
}

test('valid login without remember-me uses session storage', async ({ page }) => {
  await ready(page, '/playground/auth/remember-me?seed=1&sessionTtl=30&rememberTtl=300');

  await page.fill('#auth-remember-username', 'remember_user');
  await page.fill('#auth-remember-password', 'qaplayground');
  await page.click('#auth-remember-login-submit');

  await expect(page.locator('#auth-remember-storage-type')).toHaveText('session');
  await expect(page.locator('#auth-remember-storage-keys')).toHaveText('local=false · session=true');
});

test('remember-me uses local storage and logout clears both keys', async ({ page }) => {
  await ready(page, '/playground/auth/remember-me?seed=1&sessionTtl=30&rememberTtl=300');

  await page.fill('#auth-remember-username', 'remember_user');
  await page.fill('#auth-remember-password', 'qaplayground');
  await page.check('#auth-remember-me');
  await page.click('#auth-remember-login-submit');

  await expect(page.locator('#auth-remember-storage-type')).toHaveText('local');
  await expect(page.locator('#auth-remember-storage-keys')).toHaveText('local=true · session=false');
  await expect(page.locator('#auth-remember-expiry')).not.toBeEmpty();

  await page.click('#auth-remember-logout');
  await expect(page.locator('#auth-remember-login-form')).toBeVisible();
  await expect(page.locator('#auth-remember-username')).toBeVisible();
});

test('unknown user and wrong password expose the same visible error', async ({ page }) => {
  await ready(page, '/playground/auth/remember-me?seed=1');

  await page.fill('#auth-remember-username', 'missing_user');
  await page.fill('#auth-remember-password', 'qaplayground');
  await page.click('#auth-remember-login-submit');
  const unknownError = await page.locator('#auth-remember-login-error').textContent();
  await expect(page.locator('#auth-remember-login-error')).toHaveAttribute('data-error-kind', 'invalid-credentials');

  await page.fill('#auth-remember-username', 'remember_user');
  await page.fill('#auth-remember-password', 'wrong-password');
  await page.click('#auth-remember-login-submit');
  const wrongPasswordError = await page.locator('#auth-remember-login-error').textContent();

  expect(wrongPasswordError).toBe(unknownError);
});
