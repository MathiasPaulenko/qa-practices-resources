import assert from 'node:assert/strict';
import test from 'node:test';

import { startLab, runProbes, buildCsv, formatProbeReport, labTokens } from '../src/harness.mjs';

async function withLab(mode, fn) {
  const lab = await startLab({ mode, port: 0 });
  try {
    await fn(lab.baseUrl);
  } finally {
    await lab.close();
  }
}

test('fixed mode rejects a cross-user object read that vulnerable mode exposes', async () => {
  await withLab('vulnerable', async (baseUrl) => {
    const response = await fetch(`${baseUrl}/v1/users/1001/orders/5001`, {
      headers: { authorization: `Bearer ${labTokens.userB}` }
    });
    assert.equal(response.status, 200);
  });

  await withLab('fixed', async (baseUrl) => {
    const response = await fetch(`${baseUrl}/v1/users/1001/orders/5001`, {
      headers: { authorization: `Bearer ${labTokens.userB}` }
    });
    assert.equal(response.status, 403);
  });
});

test('fixed mode rejects a regular user on an admin route', async () => {
  await withLab('fixed', async (baseUrl) => {
    const response = await fetch(`${baseUrl}/v1/admin/tenant-settings`, {
      headers: { authorization: `Bearer ${labTokens.userB}` }
    });
    assert.equal(response.status, 403);
  });
});

test('fixed mode rejects expired and tampered tokens', async () => {
  await withLab('fixed', async (baseUrl) => {
    for (const token of [labTokens.expiredUserA, labTokens.tamperedUserA]) {
      const response = await fetch(`${baseUrl}/v1/users/1001/orders/5001`, {
        headers: { authorization: `Bearer ${token}` }
      });
      assert.equal(response.status, 401, token);
    }
  });
});

test('fixed mode ignores mass-assigned role and redacts sensitive profile fields', async () => {
  await withLab('fixed', async (baseUrl) => {
    const response = await fetch(`${baseUrl}/v1/users/1001/profile`, {
      method: 'PATCH',
      headers: { authorization: `Bearer ${labTokens.userA}`, 'content-type': 'application/json' },
      body: JSON.stringify({ displayName: 'Ada Lovelace', role: 'admin' })
    });
    assert.equal(response.status, 200);
    const body = await response.json();
    assert.equal(body.role, 'user');
    assert.equal(Object.hasOwn(body, 'ssn'), false);
    assert.equal(Object.hasOwn(body, 'passwordHash'), false);
  });
});

test('fixed mode rate-limits bursts with 429 and Retry-After', async () => {
  await withLab('fixed', async (baseUrl) => {
    const statuses = [];
    let retryAfter;
    for (let index = 0; index < 8; index += 1) {
      const response = await fetch(`${baseUrl}/v1/ping`, {
        headers: { authorization: `Bearer ${labTokens.userA}` }
      });
      statuses.push(response.status);
      retryAfter = response.headers.get('retry-after') ?? retryAfter;
    }
    assert.deepEqual(statuses, [200, 200, 200, 200, 200, 429, 429, 429]);
    assert.equal(retryAfter, '2');
  });
});

test('fixed mode blocks server-side fetches to loopback metadata', async () => {
  await withLab('fixed', async (baseUrl) => {
    const response = await fetch(`${baseUrl}/v1/fetch-url`, {
      method: 'POST',
      headers: { authorization: `Bearer ${labTokens.userA}`, 'content-type': 'application/json' },
      body: JSON.stringify({ url: 'http://127.0.0.1:8080/internal/service-metadata' })
    });
    assert.equal(response.status, 403);
  });
});

test('fixed mode hides parser internals for malformed JSON', async () => {
  await withLab('fixed', async (baseUrl) => {
    const response = await fetch(`${baseUrl}/v1/orders`, {
      method: 'POST',
      headers: { authorization: `Bearer ${labTokens.userA}`, 'content-type': 'application/json' },
      body: '{"sku":'
    });
    assert.equal(response.status, 400);
    const text = await response.text();
    assert.equal(text.includes('SyntaxError'), false);
    assert.equal(text.includes('at readBody'), false);
  });
});

test('fixed mode rejects a webhook with an invalid signature', async () => {
  await withLab('fixed', async (baseUrl) => {
    const response = await fetch(`${baseUrl}/v1/webhooks/payment`, {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        'x-webhook-signature': 'sha256=invalid'
      },
      body: JSON.stringify({ event: 'payment.settled', amount: 1200 })
    });
    assert.equal(response.status, 401);
  });
});

test('fixed mode retires the undocumented v0 users endpoint', async () => {
  await withLab('fixed', async (baseUrl) => {
    const response = await fetch(`${baseUrl}/v0/users`, {
      headers: { authorization: `Bearer ${labTokens.userA}` }
    });
    assert.equal(response.status, 404);
  });
});

test('runProbes passes the fixed lab and fails the vulnerable lab where controls differ', async () => {
  await withLab('fixed', async (baseUrl) => {
    const results = await runProbes(baseUrl);
    assert.equal(results.every((result) => result.pass), true);
  });

  await withLab('vulnerable', async (baseUrl) => {
    const results = await runProbes(baseUrl);
    assert.equal(results.some((result) => !result.pass), true);
    assert.equal(results.find((result) => result.id === 'API1-01').pass, false);
  });
});

test('formatProbeReport is deterministic and summarizes pass count', () => {
  const report = formatProbeReport('fixed', [
    { id: 'API1-01', name: 'Horizontal object read', pass: true, actual: '403', expected: '403 or 404' },
    { id: 'API2-01', name: 'Expired or tampered token rejected', pass: false, actual: '200', expected: '401' }
  ]);
  assert.equal(report, [
    'mode: fixed',
    'API1-01 Horizontal object read — PASS — actual 403; expected 403 or 404',
    'API2-01 Expired or tampered token rejected — FAIL — actual 200; expected 401',
    'summary: 1/2 pass'
  ].join('\n'));
});

test('buildCsv writes the release-gate schema and escapes commas', () => {
  const csv = buildCsv([
    {
      id: 'API1-01',
      owaspRisk: 'API1',
      area: 'Object authorization',
      check: 'Horizontal object read, replayed cross-user',
      probe: 'Replay User A object URL with User B token',
      expected: '403 or 404',
      evidence: 'status and request id',
      automation: 'Yes',
      priority: 'High'
    }
  ]);
  assert.equal(
    csv,
    'id,owasp_risk,area,check,probe,expected,evidence,automation,priority\n' +
      'API1-01,API1,Object authorization,"Horizontal object read, replayed cross-user",Replay User A object URL with User B token,403 or 404,status and request id,Yes,High\n'
  );
});
