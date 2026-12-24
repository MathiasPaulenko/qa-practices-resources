import { expect, test, type Page } from '@playwright/test';

const STORE_KEY = 'qap-auth-password-reset-store';
const RESET_PATH = '/playground/auth/password-reset?seed=42';
const USERNAME = 'reset_user';
const INITIAL_PASSWORD = 'qaplayground';
const NEW_PASSWORD = 'Newpass1!';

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

async function ready(page: Page, path = RESET_PATH) {
  await gotoWithRetry(page, path);
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
  if ((await page.locator('#cookie-accept').count()) > 0) {
    await page.locator('#cookie-accept').click();
  }
  await expect(page.locator('#auth-reset-lab')).toBeVisible();
}

async function requestToken(page: Page, username = USERNAME) {
  await page.fill('#auth-reset-request-username', username);
  await page.click('#auth-reset-request-submit');
  await expect(page.locator('#auth-reset-request-ack')).toBeVisible();
}

async function openNewestToken(page: Page) {
  await expect(page.locator('#auth-reset-link')).toBeVisible();
  await page.click('#auth-reset-link');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-token-result', 'valid');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-reset-state', 'ready');
}

async function completeReset(page: Page, password = NEW_PASSWORD) {
  await page.fill('#auth-reset-new-password', password);
  await page.click('#auth-reset-password-submit');
}

async function login(page: Page, password: string) {
  await page.fill('#auth-reset-login-username', USERNAME);
  await page.fill('#auth-reset-login-password', password);
  await page.click('#auth-reset-login-submit');
}

test('unknown user gets the same visible acknowledgement but no mailbox token', async ({ page }) => {
  await ready(page);

  await requestToken(page, 'missing_user');
  const unknownAck = await page.locator('#auth-reset-request-ack').textContent();
  await expect(page.locator('#auth-reset-request-ack')).toHaveAttribute('data-request-result', 'unknown-user');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-token-count', '0');
  await expect(page.locator('#auth-reset-mailbox-empty')).toBeVisible();

  await page.fill('#auth-reset-request-username', USERNAME);
  await page.click('#auth-reset-request-submit');
  const knownAck = await page.locator('#auth-reset-request-ack').textContent();

  expect(knownAck).toBe(unknownAck);
  await expect(page.locator('#auth-reset-request-ack')).toHaveAttribute('data-request-result', 'issued');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-token-count', '1');
});

test('a valid request issues a seeded active token and enters pending state', async ({ page }) => {
  await ready(page);
  await requestToken(page);

  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-reset-state', 'pending');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-token-count', '1');
  const token = await page.locator('#auth-reset-link').getAttribute('data-token-value');
  expect(token).toMatch(/^rst_[a-f0-9]{10}$/);
  await expect(page.locator('[data-reset-mail]').first()).toHaveAttribute('data-row-token-status', 'active');
});

test('a valid token completes the reset, consumes itself and does not auto-login', async ({ page }) => {
  await ready(page);
  await requestToken(page);
  await openNewestToken(page);
  await completeReset(page);

  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-reset-state', 'completed');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-session-state', 'none');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-password-version', '2');
  await expect(page.locator('#auth-reset-completed')).toHaveAttribute('data-reset-result', 'completed');
  await expect(page.locator('[data-reset-mail]').first()).toHaveAttribute('data-row-token-status', 'consumed');
});

test('the old password dies and the new password signs in after reset', async ({ page }) => {
  await ready(page);
  await requestToken(page);
  await openNewestToken(page);
  await completeReset(page);

  await login(page, INITIAL_PASSWORD);
  await expect(page.locator('#auth-reset-login-error')).toHaveAttribute('data-error-kind', 'invalid-credentials');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-session-state', 'none');

  await login(page, NEW_PASSWORD);
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-session-state', 'active');
  await expect(page.locator('#auth-reset-sync')).toBeVisible();
});

test('an existing session discovers invalidation on the next interaction', async ({ page }) => {
  await ready(page);
  await login(page, INITIAL_PASSWORD);
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-session-state', 'active');

  await requestToken(page);
  await openNewestToken(page);
  await completeReset(page);

  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-session-state', 'active');
  await page.click('#auth-reset-sync');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-session-state', 'invalidated');
  await expect(page.locator('#auth-reset-invalidated-notice')).toHaveAttribute('data-error-kind', 'session-invalidated');
});

test('replaying a consumed token is rejected as consumed', async ({ page }) => {
  await ready(page);
  await requestToken(page);
  await openNewestToken(page);
  const consumedToken = await page.locator('#auth-reset-link').getAttribute('data-token-value');
  await completeReset(page);

  await page.click('#auth-reset-link');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-token-result', 'consumed');
  await expect(page.locator('#auth-reset-token-error')).toHaveAttribute('data-error-kind', 'token-consumed');
  expect(consumedToken).toBeTruthy();
});

test('a newer request supersedes the older mailbox token', async ({ page }) => {
  await ready(page);
  await requestToken(page);
  const olderToken = await page.locator('#auth-reset-link').getAttribute('data-token-value');

  await requestToken(page);
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-token-count', '2');
  const rows = page.locator('[data-reset-mail]');
  await expect(rows.nth(0)).toHaveAttribute('data-row-token-status', 'active');
  await expect(rows.nth(1)).toHaveAttribute('data-row-token-status', 'superseded');

  await page.click(`[data-reset-mail="${olderToken}"] a`);
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-token-result', 'superseded');
  await expect(page.locator('#auth-reset-token-error')).toHaveAttribute('data-error-kind', 'token-superseded');
});

test('aging the stored token beyond its TTL reproduces expiry', async ({ page }) => {
  await ready(page);
  await requestToken(page);

  await page.evaluate((storeKey) => {
    const raw = window.localStorage.getItem(storeKey);
    if (!raw) throw new Error('reset store missing');
    const store = JSON.parse(raw);
    store.tokens = store.tokens.map((token: { issuedAt: number; expiresAt: number }) => ({
      ...token,
      issuedAt: token.issuedAt - 121_000,
      expiresAt: token.expiresAt - 121_000,
    }));
    window.localStorage.setItem(storeKey, JSON.stringify(store));
  }, STORE_KEY);

  await page.click('#auth-reset-link');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-token-result', 'expired');
  await expect(page.locator('#auth-reset-token-error')).toHaveAttribute('data-error-kind', 'token-expired');
});

test('weak and current passwords are rejected while the same token stays usable', async ({ page }) => {
  await ready(page);
  await requestToken(page);
  await openNewestToken(page);

  await completeReset(page, 'weak');
  await expect(page.locator('#auth-reset-password-error')).toHaveAttribute('data-error-kind', 'password-rules');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-reset-state', 'ready');

  await page.fill('#auth-reset-new-password', INITIAL_PASSWORD);
  await page.click('#auth-reset-password-submit');
  await expect(page.locator('#auth-reset-password-error')).toHaveAttribute('data-error-kind', 'same-password');
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-reset-state', 'ready');

  await completeReset(page);
  await expect(page.locator('#auth-reset-lab')).toHaveAttribute('data-reset-state', 'completed');
});
