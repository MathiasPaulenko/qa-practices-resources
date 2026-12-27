import { test, expect } from '@playwright/test';

// qapractices.com is a prerendered site: the HTML looks complete before
// Angular finishes hydrating, and clicks that land too early hit static
// markup. The site publishes its own readiness contract — wait for it.
const READY = '#playground-scenario-host[data-client-ready="true"]';

test.beforeEach(async ({ page }) => {
  await page.goto('/playground/login-mfa/sign-in-flow/?seed=42');
  await expect(page.locator(READY)).toBeVisible();
});

test('rejects a wrong password', async ({ page }) => {
  await page.fill('#mfa-username', 'tester');
  await page.fill('#mfa-password', 'wrongpass');
  await page.click('#mfa-login-submit');

  await expect(page.locator('#mfa-login-error')).toBeVisible();
  await expect(page.locator('#mfa-login-error')).toHaveAttribute(
    'data-error-kind',
    'invalid-credentials',
  );
});

test('signs in through the MFA flow', async ({ page }) => {
  await page.fill('#mfa-username', 'tester');
  // The demo account accepts any username with this password —
  // it is printed on the scenario itself.
  await page.fill('#mfa-password', 'qaplayground');
  await page.click('#mfa-login-submit');

  await expect(page.locator('#mfa-flow')).toHaveAttribute('data-step', 'otp');

  // Real apps never show the OTP. Practice scenarios do, in a test hook,
  // so your test can read the code the way a user reads their phone.
  const otp = (await page.locator('#mfa-expected-code').textContent())!.trim();
  for (let i = 0; i < 6; i++) {
    await page.fill(`#mfa-otp-${i + 1}`, otp[i]);
  }
  await page.click('#mfa-otp-submit');

  await expect(page.locator('#mfa-session-panel')).toBeVisible();
  await expect(page.locator('#mfa-welcome')).toContainText('tester');
});
