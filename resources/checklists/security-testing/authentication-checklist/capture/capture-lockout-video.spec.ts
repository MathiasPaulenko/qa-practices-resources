import { test, expect } from '@playwright/test';

// Records the MFA lockout sequence on the live sign-in-flow scenario:
// valid credentials, then three wrong OTP codes spaced past the 3s rate
// limiter, draining the attempts counter until the factor locks.
// The webm is post-processed with ffmpeg into the published mp4.

test('capture the lockout sequence', async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto('https://qapractices.com/playground/login-mfa/sign-in-flow/?seed=42');
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');

  const reject = page.getByRole('button', { name: 'Reject All' });
  if (await reject.isVisible()) await reject.click();

  await page.fill('#mfa-username', 'tester');
  await page.fill('#mfa-password', 'qaplayground');
  await page.click('#mfa-login-submit');
  await expect(page.locator('#mfa-flow')).toHaveAttribute('data-step', 'otp');
  await page.waitForTimeout(1200);

  for (const wrong of ['000000', '111111', '222222']) {
    await page.locator('#mfa-otp-1').pressSequentially(wrong, { delay: 120 });
    await page.waitForTimeout(500);
    await page.click('#mfa-otp-submit');
    await page.waitForTimeout(3100);
  }

  await expect(page.locator('#mfa-flow')).toHaveAttribute('data-step', 'locked');
  await page.waitForTimeout(2500);
});
