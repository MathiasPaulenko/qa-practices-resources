// Automated test: verifies a user cannot access another user's account.
// Playwright 1.x APIRequestContext style — adapt `login` to your auth helper.
import { test, expect } from '@playwright/test';

async function login(user: string, password: string) {
  // Replace with your real login flow; must return { token, accountId }
  return { token: 'token-for-' + user, accountId: 'acct-' + user };
}

test('user cannot access other user account', async ({ request }) => {
  const userA = await login('userA@test.com', 'password');
  const userB = await login('userB@test.com', 'password');

  // User A tries to access User B's account details
  const response = await request.get(`/api/accounts/${userB.accountId}`, {
    headers: { Authorization: `Bearer ${userA.token}` },
  });

  expect(response.status()).toBe(403);
});
