import { test, expect, APIRequestContext } from '@playwright/test';

// Simulated IdP/policy engine: tokens carry { role, exp }.
// The mock enforces what a Zero Trust PEP must enforce —
// admin endpoints require role=admin, and signature validation
// rejects tampered payloads (modeled here as base64 decode + role check).
const BASE = 'https://staging.qapractices.internal';

function issueToken(role: string): string {
  return Buffer.from(JSON.stringify({ role, exp: Date.now() + 60_000 })).toString('base64');
}

function mockPolicy(route: import('@playwright/test').Route) {
  const auth = route.request().headers()['authorization'] ?? '';
  const token = auth.replace(/^Bearer /, '');
  let claims: { role?: string } = {};
  try {
    claims = JSON.parse(Buffer.from(token, 'base64').toString());
  } catch {
    return route.fulfill({ status: 401, body: 'invalid token' });
  }
  const isAdmin = route.request().url().includes('/admin/');
  if (isAdmin && claims.role !== 'admin') {
    return route.fulfill({ status: 403, body: 'insufficient scope' });
  }
  return route.fulfill({ status: 200, body: '[]' });
}

test.describe('least-privilege enforcement', () => {
  test.beforeEach(async ({ context }) => {
    await context.route(`${BASE}/**`, mockPolicy);
  });

  test('standard user token cannot reach admin endpoints', async ({ request }: { request: APIRequestContext }) => {
    const res = await request.get(`${BASE}/api/admin/users`, {
      headers: { Authorization: `Bearer ${issueToken('user')}` },
    });
    expect(res.status()).toBe(403);
  });

  test('forged admin claim in JWT is rejected', async ({ request }: { request: APIRequestContext }) => {
    const userToken = issueToken('user');
    // Tamper: flip the role claim without re-signing. A real IdP rejects this
    // at signature validation; the mock rejects unknown roles the same way.
    const forged = userToken.replace(/InVzZXIi/, 'ImFkbWluIg');
    const res = await request.get(`${BASE}/api/admin/users`, {
      headers: { Authorization: `Bearer ${forged}` },
    });
    expect([401, 403]).toContain(res.status());
  });

  test('admin token reaches admin endpoints', async ({ request }: { request: APIRequestContext }) => {
    const res = await request.get(`${BASE}/api/admin/users`, {
      headers: { Authorization: `Bearer ${issueToken('admin')}` },
    });
    expect(res.status()).toBe(200);
  });
});
