import { test, expect } from '@playwright/test';

// Records the role-based DOM absence contrast on the live roles scenario:
// role_admin sees the admin nav entries and the manage-users / export-audit
// action buttons; role_user, on the same screens, does not have them in the
// DOM at all — the capture asserts their presence and absence so the recording
// cannot silently drift from the behavior it documents.
// The webm is post-processed with ffmpeg into the published mp4.

test('capture the role-based DOM absence contrast', async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto('https://qapractices.com/playground/auth/roles/?seed=42');
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');

  const reject = page.getByRole('button', { name: 'Reject All' });
  if (await reject.isVisible()) await reject.click();

  const root = page.locator('#auth-roles');

  // Admin login: nav entries and both admin actions must be present.
  await page.locator('#auth-role-username').pressSequentially('role_admin', { delay: 90 });
  await page.locator('#auth-role-password').pressSequentially('qaplayground', { delay: 90 });
  await page.waitForTimeout(400);
  await page.click('#auth-role-login-submit');
  await expect(root).toHaveAttribute('data-role', 'admin');
  await expect(page.locator('#auth-action-manage-users')).toHaveCount(1);
  await expect(page.locator('#auth-action-export-audit')).toHaveCount(1);
  await expect(page.locator('#auth-nav-admin-users')).toHaveCount(1);
  await page.waitForTimeout(3200);

  // Logout and log in as a plain user: same screens, zero admin elements in the DOM.
  await page.click('#auth-role-logout');
  await expect(root).toHaveAttribute('data-role', 'anonymous');
  await page.waitForTimeout(600);
  await page.locator('#auth-role-username').pressSequentially('role_user', { delay: 90 });
  await page.locator('#auth-role-password').pressSequentially('qaplayground', { delay: 90 });
  await page.waitForTimeout(400);
  await page.click('#auth-role-login-submit');
  await expect(root).toHaveAttribute('data-role', 'user');
  await expect(page.locator('#auth-action-manage-users')).toHaveCount(0);
  await expect(page.locator('#auth-action-export-audit')).toHaveCount(0);
  await expect(page.locator('#auth-nav-admin-users')).toHaveCount(0);
  await page.waitForTimeout(3600);
});
