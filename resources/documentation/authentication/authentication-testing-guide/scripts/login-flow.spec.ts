import { test, expect } from '@playwright/test';

// Playwright 1.55+ — run against a staging environment only.
// Placeholder: replace with your staging URL.
const BASE_URL = 'https://staging.example.com';

test.describe('Login flows', () => {
  test('valid login redirects to dashboard', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);
    await page.fill('[data-testid="email"]', 'qa.valid.user@testcorp.dev');
    await page.fill('[data-testid="password"]', 'SecurePass123!');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/dashboard');
  });

  test('wrong password and unknown user return the same error', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`);

    await page.fill('[data-testid="email"]', 'qa.valid.user@testcorp.dev');
    await page.fill('[data-testid="password"]', 'definitely-wrong');
    await page.click('[data-testid="login-button"]');
    const wrongPasswordError = await page.locator('[data-testid="error"]').innerText();

    await page.fill('[data-testid="email"]', 'nobody-here@testcorp.dev');
    await page.fill('[data-testid="password"]', 'definitely-wrong');
    await page.click('[data-testid="login-button"]');
    const unknownUserError = await page.locator('[data-testid="error"]').innerText();

    // Both errors must be identical to avoid leaking which accounts exist.
    expect(unknownUserError).toEqual(wrongPasswordError);
  });

  test('logout invalidates the session server-side', async ({ page, context }) => {
    await page.goto(`${BASE_URL}/login`);
    await page.fill('[data-testid="email"]', 'qa.valid.user@testcorp.dev');
    await page.fill('[data-testid="password"]', 'SecurePass123!');
    await page.click('[data-testid="login-button"]');
    await expect(page).toHaveURL('/dashboard');

    const cookiesBefore = await context.cookies(BASE_URL);
    const sessionCookie = cookiesBefore.find((c) => c.name.includes('session'));
    expect(sessionCookie).toBeTruthy();

    await page.click('[data-testid="logout-button"]');

    // Replay the captured cookie — a real logout must reject it server-side.
    await context.clearCookies();
    if (sessionCookie) await context.addCookies([sessionCookie]);
    await page.goto(`${BASE_URL}/dashboard`);
    await expect(page).toHaveURL(/login/);
  });
});
