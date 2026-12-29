import { test, expect, Page } from '@playwright/test';

// Release-gate oracles for the Authentication Testing Checklist.
// One verifiable oracle per checklist area, executed against the live
// seed-deterministic QAPractices playground. The data-* attributes asserted
// here are the published machine contract of each scenario — the same
// contract the embedded snippets on each playground page document.

const PASSWORD = 'qaplayground';

async function ready(page: Page, url: string) {
  await page.goto(url);
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');
}

test('login errors stay identical for an unknown user and a wrong password', async ({ page }) => {
  // Enumeration oracle: the visible failure must not distinguish "this account
  // does not exist" from "this account exists but the password is wrong".
  await ready(page, '/playground/login-mfa/sign-in-flow/?seed=42');

  await page.fill('#mfa-username', 'definitely-not-a-user');
  await page.fill('#mfa-password', 'WrongPass1');
  await page.click('#mfa-login-submit');
  const unknownUserError = page.locator('#mfa-login-error');
  await expect(unknownUserError).toHaveAttribute('data-error-kind', 'invalid-credentials');
  const unknownUserText = (await unknownUserError.innerText()).trim();

  await page.fill('#mfa-username', 'tester');
  await page.fill('#mfa-password', 'WrongPass1');
  await page.click('#mfa-login-submit');
  const wrongPasswordError = page.locator('#mfa-login-error');
  await expect(wrongPasswordError).toHaveAttribute('data-error-kind', 'invalid-credentials');
  const wrongPasswordText = (await wrongPasswordError.innerText()).trim();

  expect(wrongPasswordText).toBe(unknownUserText);
});

test('three wrong OTP codes trigger the lockout', async ({ page }) => {
  await ready(page, '/playground/login-mfa/sign-in-flow/?seed=42');
  await page.fill('#mfa-username', 'tester');
  await page.fill('#mfa-password', PASSWORD);
  await page.click('#mfa-login-submit');
  await expect(page.locator('#mfa-flow')).toHaveAttribute('data-step', 'otp');

  for (const wrong of ['000000', '111111', '222222']) {
    await page.locator('#mfa-otp-1').pressSequentially(wrong);
    await page.click('#mfa-otp-submit');
    // measured on the live scenario: retries spaced under 3000ms are rejected
    // with a 429-style state and never consume an attempt
    await page.waitForTimeout(3100);
  }

  await expect(page.locator('#mfa-flow')).toHaveAttribute('data-step', 'locked');
  await expect(page.locator('#mfa-flow')).toHaveAttribute('data-attempts-left', '0');
});

test('remember-me picks the storage boundary the session lives in', async ({ page, context }) => {
  const url = '/playground/auth/remember-me/?seed=42&sessionTtl=1800&rememberTtl=604800';
  await ready(page, url);
  await page.evaluate(() => {
    localStorage.removeItem('qap-auth-remember-local');
    sessionStorage.removeItem('qap-auth-remember-session');
  });

  const root = page.locator('#auth-remember-lab');
  // Without remember-me the session lives in sessionStorage: it survives a
  // reload in this tab but never reaches a second tab.
  await page.fill('#auth-remember-username', 'remember_user');
  await page.fill('#auth-remember-password', PASSWORD);
  await page.click('#auth-remember-login-submit');
  await expect(root).toHaveAttribute('data-session-storage-type', 'session');

  const plainTab = await context.newPage();
  await plainTab.goto('https://qapractices.com' + url);
  await expect(plainTab.locator('#auth-remember-lab')).toHaveAttribute('data-session-state', 'none');
  await plainTab.close();

  // With remember-me the session moves to localStorage and a new tab opens authenticated.
  await page.click('#auth-remember-logout');
  await page.check('#auth-remember-me');
  await page.fill('#auth-remember-username', 'remember_user');
  await page.fill('#auth-remember-password', PASSWORD);
  await page.click('#auth-remember-login-submit');
  await expect(root).toHaveAttribute('data-session-storage-type', 'local');

  const rememberedTab = await context.newPage();
  await rememberedTab.goto('https://qapractices.com' + url);
  await expect(rememberedTab.locator('#auth-remember-lab')).toHaveAttribute('data-session-state', 'active');
  await rememberedTab.close();
});

test('a password reset kills the old password, the consumed token and every session', async ({ page }) => {
  await ready(page, '/playground/auth/password-reset/?seed=42');
  await page.evaluate(() => {
    localStorage.removeItem('qap-auth-password-reset-store');
    sessionStorage.removeItem('qap-auth-reset-session');
  });
  await page.reload();
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');

  const root = page.locator('#auth-reset-lab');
  await page.fill('#auth-reset-login-username', 'reset_user');
  await page.fill('#auth-reset-login-password', PASSWORD);
  await page.click('#auth-reset-login-submit');
  await expect(root).toHaveAttribute('data-session-state', 'active');

  await page.fill('#auth-reset-request-username', 'reset_user');
  await page.click('#auth-reset-request-submit');
  await expect(root).toHaveAttribute('data-reset-state', 'pending');

  await page.click('#auth-reset-link');
  await expect(root).toHaveAttribute('data-token-result', 'valid');
  await page.fill('#auth-reset-new-password', 'Newpass1!');
  await page.click('#auth-reset-password-submit');
  await expect(root).toHaveAttribute('data-reset-state', 'completed');

  // The session opened before the change dies silently: the workspace finds
  // out on its next interaction, the same oracle as a revoked API token.
  await page.click('#auth-reset-sync');
  await expect(root).toHaveAttribute('data-session-state', 'invalidated');

  // The old password is dead, the new one opens the account.
  await page.fill('#auth-reset-login-username', 'reset_user');
  await page.fill('#auth-reset-login-password', PASSWORD);
  await page.click('#auth-reset-login-submit');
  await expect(page.locator('#auth-reset-login-error')).toHaveAttribute('data-error-kind', 'invalid-credentials');
  await page.fill('#auth-reset-login-password', 'Newpass1!');
  await page.click('#auth-reset-login-submit');
  await expect(root).toHaveAttribute('data-session-state', 'active');
});

test('an OAuth callback with a foreign state is rejected even with a code', async ({ page }) => {
  await ready(page, '/playground/auth/oauth-dance/?seed=42');
  const root = page.locator('#auth-oauth-lab');

  // Positive correlation first: the same state and nonce round-trip through the popup.
  const popupPromise = page.waitForEvent('popup');
  await page.click('#auth-oauth-start');
  const popup = await popupPromise;
  await popup.waitForSelector('#auth-oauth-provider');
  const state = await root.getAttribute('data-state-param');
  await expect(popup.locator('#auth-oauth-provider-state')).toHaveText(state ?? '');
  await popup.click('#auth-oauth-approve');
  await expect(root).toHaveAttribute('data-oauth-step', 'authenticated');

  // Negative correlation: attacker state and nonce carrying a valid-looking code.
  await page.click('#auth-oauth-reset');
  await page.click('#auth-oauth-start');
  await page.evaluate(() => {
    window.postMessage(
      { type: 'qap-auth-oauth-callback', state: 'st_attacker', nonce: 'nc_attacker', code: 'code_attacker' },
      window.location.origin,
    );
  });
  await expect(root).toHaveAttribute('data-oauth-step', 'error');
  await expect(root).toHaveAttribute('data-error-kind', 'state-mismatch');
});

test('admin actions are absent from the DOM for a user role, not hidden', async ({ page }) => {
  await ready(page, '/playground/auth/roles/?seed=42&screen=admin-users');
  const root = page.locator('#auth-roles');

  await page.fill('#auth-role-username', 'role_user');
  await page.fill('#auth-role-password', PASSWORD);
  await page.click('#auth-role-login-submit');
  await expect(root).toHaveAttribute('data-role', 'user');
  await expect(root).toHaveAttribute('data-screen', 'admin-users');
  await expect(root).toHaveAttribute('data-authorization-result', 'denied');
  // Absence is the oracle: a hidden element would still count here.
  await expect(page.locator('#auth-action-manage-users')).toHaveCount(0);
  await expect(page.locator('#auth-action-export-audit')).toHaveCount(0);
});

test('an expired session returns to login and the re-login lands back on the interrupted step', async ({ page }) => {
  await ready(page, '/playground/auth/session-expiry/?seed=42&ttl=20');
  const root = page.locator('#auth-session-expiry');

  await page.fill('#auth-session-username', 'session_user');
  await page.fill('#auth-session-password', PASSWORD);
  await page.click('#auth-session-login-submit');
  await expect(root).toHaveAttribute('data-session-state', 'active');
  await page.click('#auth-session-start-order');
  await page.fill('#auth-session-vendor', 'Acme QA Services');
  await page.fill('#auth-session-amount', '1200');

  // Age the session instead of waiting out the TTL — the same controlled setup
  // a tester uses against a real backend when they cannot wait twenty minutes.
  await page.evaluate(() => {
    const key = 'qap-auth-session-expiry';
    const session = JSON.parse(sessionStorage.getItem(key) ?? '{}');
    session.expiresAt = Date.now() - 1000;
    sessionStorage.setItem(key, JSON.stringify(session));
  });
  await expect(root).toHaveAttribute('data-session-state', 'expired');
  await page.click('#auth-session-next-review');
  await expect(root).toHaveAttribute('data-flow-step', 'login');
  await expect(root).toHaveAttribute('data-return-to', 'details');
  await expect(page).toHaveURL(/returnTo=details/);

  await page.fill('#auth-session-username', 'session_user');
  await page.fill('#auth-session-password', PASSWORD);
  await page.click('#auth-session-login-submit');
  const behavior = await root.getAttribute('data-post-relogin');
  await expect(root).toHaveAttribute('data-flow-step', behavior === 'resume' ? 'details' : 'dashboard');
});

test('login stays closed until the registration is confirmed', async ({ page }) => {
  await ready(page, '/playground/auth/registration/?seed=42');
  const root = page.locator('#auth-registration-lab');

  await page.fill('#auth-register-username', 'new_qa_user');
  await page.fill('#auth-register-email', 'new.qa.user@qapractices.test');
  await page.fill('#auth-register-password', 'Str0ng!Pass');
  await page.click('#auth-register-submit');
  await expect(root).toHaveAttribute('data-account-state', 'pending');

  // Correct credentials, unconfirmed account: the door stays shut with a distinct reason.
  await page.fill('#auth-login-username', 'new_qa_user');
  await page.fill('#auth-login-password', 'Str0ng!Pass');
  await page.click('#auth-login-submit');
  await expect(root).toHaveAttribute('data-login-state', 'rejected');
  await expect(page.locator('#auth-login-error')).toHaveAttribute('data-error-kind', 'account-pending');

  // The confirmation link is what activates the account — after it, the same login opens.
  await page.click('#auth-confirm-link');
  await expect(root).toHaveAttribute('data-account-state', 'active');
  await page.fill('#auth-login-username', 'new_qa_user');
  await page.fill('#auth-login-password', 'Str0ng!Pass');
  await page.click('#auth-login-submit');
  await expect(root).toHaveAttribute('data-login-state', 'success');
});
