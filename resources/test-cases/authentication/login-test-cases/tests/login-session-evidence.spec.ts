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

test('Enter submits a valid login', async ({ page }) => {
  await ready(page, '/playground/auth/remember-me?seed=1&sessionTtl=30');

  await page.fill('#auth-remember-username', 'remember_user');
  await page.fill('#auth-remember-password', 'qaplayground');
  await page.press('#auth-remember-password', 'Enter');

  await expect(page.locator('#auth-remember-storage-type')).toHaveText('session');
});

test('padded uppercase usernames normalize and passwords stay case-sensitive', async ({ page }) => {
  await ready(page, '/playground/auth/remember-me?seed=1&sessionTtl=30');

  await page.fill('#auth-remember-username', '  REMEMBER_USER  ');
  await page.fill('#auth-remember-password', 'qaplayground');
  await page.click('#auth-remember-login-submit');
  await expect(page.locator('#auth-remember-storage-type')).toHaveText('session');

  await page.click('#auth-remember-logout');
  await page.fill('#auth-remember-username', 'remember_user');
  await page.fill('#auth-remember-password', 'QAPLAYGROUND');
  await page.click('#auth-remember-login-submit');

  await expect(page.locator('#auth-remember-login-error')).toHaveAttribute('data-error-kind', 'invalid-credentials');
});

test('expired session interrupts a draft and resumes after reauthentication', async ({ page }) => {
  await ready(page, '/playground/auth/session-expiry?seed=1&ttl=2');
  const root = page.locator('#auth-session-expiry');
  await expect(root).toHaveAttribute('data-post-relogin', 'resume');

  await page.fill('#auth-session-username', 'session_user');
  await page.fill('#auth-session-password', 'qaplayground');
  await page.click('#auth-session-login-submit');
  await expect(root).toHaveAttribute('data-flow-step', 'dashboard');

  await page.click('#auth-session-start-order');
  await expect(root).toHaveAttribute('data-flow-step', 'details');
  await page.fill('#auth-session-vendor', 'Acme QA Supplies');
  await page.waitForTimeout(2_300);
  await page.click('#auth-session-next-review');

  await expect(root).toHaveAttribute('data-flow-step', 'login');
  await expect(root).toHaveAttribute('data-session-state', 'expired');
  await expect(root).toHaveAttribute('data-return-to', 'details');
  await expect(page.locator('#auth-session-return-notice')).toBeVisible();

  await page.fill('#auth-session-username', 'session_user');
  await page.fill('#auth-session-password', 'qaplayground');
  await page.click('#auth-session-login-submit');

  await expect(root).toHaveAttribute('data-flow-step', 'details');
  await expect(page.locator('#auth-session-vendor')).toHaveValue('Acme QA Supplies');
});

test('revoking other sessions propagates to another tab on sync', async ({ page, context }) => {
  await ready(page, '/playground/auth/session-revocation?seed=1');

  await page.fill('#auth-revocation-username', 'revoke_user');
  await page.fill('#auth-revocation-password', 'qaplayground');
  await page.click('#auth-revocation-login-submit');
  await expect(page.locator('#auth-revocation-lab')).toHaveAttribute('data-session-state', 'active');

  const second = await context.newPage();
  await ready(second, '/playground/auth/session-revocation?seed=1');
  await second.fill('#auth-revocation-username', 'revoke_user');
  await second.fill('#auth-revocation-password', 'qaplayground');
  await second.click('#auth-revocation-login-submit');
  await expect(second.locator('#auth-revocation-lab')).toHaveAttribute('data-session-state', 'active');

  await page.click('#auth-revocation-revoke-others');
  await expect(page.locator('#auth-revocation-lab')).toHaveAttribute('data-session-count', '1');

  await second.click('#auth-revocation-sync');
  await expect(second.locator('#auth-revocation-lab')).toHaveAttribute('data-session-state', 'revoked');
  await expect(second.locator('#auth-revocation-revoked-notice')).toHaveAttribute('data-error-kind', 'session-revoked');
});
