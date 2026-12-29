import { test, expect } from '@playwright/test';

// Records the remember-me storage boundary on the live remember-me scenario:
// the same credentials produce a session that lands in sessionStorage when the
// box is unchecked and in localStorage when it is checked — the session panel
// flips its storage type and key-presence readout between the two logins.
// The webm is post-processed with ffmpeg into the published mp4.

test('capture the remember-me storage boundary', async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto('https://qapractices.com/playground/auth/remember-me/?seed=42&sessionTtl=1800&rememberTtl=604800');
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');

  const reject = page.getByRole('button', { name: 'Reject All' });
  if (await reject.isVisible()) await reject.click();

  const root = page.locator('#auth-remember-lab');

  // First login without remember-me: the panel must read session storage.
  await page.locator('#auth-remember-username').pressSequentially('remember_user', { delay: 90 });
  await page.locator('#auth-remember-password').pressSequentially('qaplayground', { delay: 90 });
  await page.waitForTimeout(400);
  await page.click('#auth-remember-login-submit');
  await expect(root).toHaveAttribute('data-session-storage-type', 'session');
  await expect(page.locator('#auth-remember-storage-keys')).toContainText('local=false');
  await page.waitForTimeout(3200);

  // Logout, tick remember-me, log in again: the panel must flip to local storage.
  await page.click('#auth-remember-logout');
  await expect(root).toHaveAttribute('data-session-state', 'none');
  await page.waitForTimeout(600);
  await page.check('#auth-remember-me');
  await page.waitForTimeout(700);
  await page.locator('#auth-remember-username').pressSequentially('remember_user', { delay: 90 });
  await page.locator('#auth-remember-password').pressSequentially('qaplayground', { delay: 90 });
  await page.waitForTimeout(400);
  await page.click('#auth-remember-login-submit');
  await expect(root).toHaveAttribute('data-session-storage-type', 'local');
  await expect(page.locator('#auth-remember-storage-keys')).toContainText('local=true');
  await page.waitForTimeout(3600);
});
