import { expect, test } from '@playwright/test';

test('registration produces repeatable testing evidence', async ({ page }) => {
  await page.goto('/playground/auth/registration?seed=42');
  await expect(page.locator('#playground-scenario-host')).toHaveAttribute('data-client-ready', 'true');

  if ((await page.locator('#cookie-accept').count()) > 0) {
    await page.locator('#cookie-accept').click();
  }

  const root = page.locator('#auth-registration-lab');
  const duplicateUsername = await page.locator('[data-existing-username]').first().textContent();

  await page.fill('#auth-register-username', 'new_qa_user');
  await page.fill('#auth-register-email', 'not-an-email');
  await page.fill('#auth-register-password', 'Str0ng!Pass');
  await page.click('#auth-register-submit');
  await expect(root).toHaveAttribute('data-error-kind', 'invalid-email');

  await page.fill('#auth-register-email', 'new.qa.user@qapractices.test');
  await page.fill('#auth-register-password', 'weak');
  await page.click('#auth-register-submit');
  await expect(root).toHaveAttribute('data-error-kind', 'password-rules');

  await page.fill('#auth-register-username', duplicateUsername ?? '');
  await page.fill('#auth-register-email', 'unique@qapractices.test');
  await page.fill('#auth-register-password', 'Str0ng!Pass');
  await page.click('#auth-register-submit');
  await expect(root).toHaveAttribute('data-account-state', 'duplicate-rejected');
  await expect(root).toHaveAttribute('data-error-kind', 'duplicate-username');

  await page.fill('#auth-register-username', 'new_qa_user');
  await page.fill('#auth-register-email', 'new.qa.user@qapractices.test');
  await page.fill('#auth-register-password', 'Str0ng!Pass');
  await page.click('#auth-register-submit');
  await expect(root).toHaveAttribute('data-account-state', 'pending');
  await expect(page.locator('#auth-confirm-link')).toHaveAttribute('data-confirmation-token', 'cfm_7aba2e6a7b');

  await page.fill('#auth-login-username', 'new_qa_user');
  await page.fill('#auth-login-password', 'Str0ng!Pass');
  await page.click('#auth-login-submit');
  await expect(page.locator('#auth-login-error')).toHaveAttribute('data-error-kind', 'account-pending');
  await expect(root).toHaveAttribute('data-login-state', 'rejected');

  const confirmationHref = await page.locator('#auth-confirm-link').getAttribute('href');
  await page.goto(new URL(confirmationHref ?? '', page.url()).toString());
  await expect(root).toHaveAttribute('data-account-state', 'active');

  await page.fill('#auth-login-username', 'new_qa_user');
  await page.fill('#auth-login-password', 'Str0ng!Pass');
  await page.click('#auth-login-submit');
  await expect(root).toHaveAttribute('data-login-state', 'success');
});
