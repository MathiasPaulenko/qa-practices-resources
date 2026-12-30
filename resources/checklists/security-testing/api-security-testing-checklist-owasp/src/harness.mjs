import crypto from 'node:crypto';
import http from 'node:http';

const JWT_SECRET = 'qap-api-security-lab-secret';
const WEBHOOK_SECRET = 'qap-webhook-lab-secret';
const FUTURE_EXP = 4102444800;
const PAST_EXP = 946684800;

function base64url(value) {
  return Buffer.from(JSON.stringify(value)).toString('base64url');
}

function signJwt(payload) {
  const header = base64url({ alg: 'HS256', typ: 'JWT' });
  const body = base64url(payload);
  const signature = crypto.createHmac('sha256', JWT_SECRET).update(`${header}.${body}`).digest('base64url');
  return `${header}.${body}.${signature}`;
}

function tamperJwt(token, mutate) {
  const [header, body, signature] = token.split('.');
  const payload = JSON.parse(Buffer.from(body, 'base64url').toString('utf8'));
  mutate(payload);
  return `${header}.${base64url(payload)}.${signature}`;
}

const userA = signJwt({ sub: 'user-a', userId: 1001, role: 'user', tenant: 'tenant-a', exp: FUTURE_EXP });
const userB = signJwt({ sub: 'user-b', userId: 1002, role: 'user', tenant: 'tenant-a', exp: FUTURE_EXP });
const admin = signJwt({ sub: 'admin', userId: 9000, role: 'admin', tenant: 'tenant-a', exp: FUTURE_EXP });
const expiredUserA = signJwt({ sub: 'user-a', userId: 1001, role: 'user', tenant: 'tenant-a', exp: PAST_EXP });
const tamperedUserA = tamperJwt(userA, (payload) => {
  payload.role = 'admin';
});

export const labTokens = { userA, userB, admin, expiredUserA, tamperedUserA };

function secureCompare(left, right) {
  const a = Buffer.from(left);
  const b = Buffer.from(right);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

function decodeJwt(token, verify) {
  const parts = token.split('.');
  if (parts.length !== 3) return null;
  const [header, body, signature] = parts;
  try {
    const headerPayload = JSON.parse(Buffer.from(header, 'base64url').toString('utf8'));
    if (headerPayload.alg !== 'HS256') return null;
    if (verify) {
      const expected = crypto.createHmac('sha256', JWT_SECRET).update(`${header}.${body}`).digest('base64url');
      if (!secureCompare(signature, expected)) return null;
    }
    const payload = JSON.parse(Buffer.from(body, 'base64url').toString('utf8'));
    if (verify && payload.exp * 1000 <= Date.now()) return null;
    return payload;
  } catch {
    return null;
  }
}

function send(res, status, body, headers = {}) {
  const payload = typeof body === 'string' ? body : JSON.stringify(body);
  res.writeHead(status, {
    'content-type': typeof body === 'string' ? 'text/plain; charset=utf-8' : 'application/json; charset=utf-8',
    ...headers
  });
  res.end(payload);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let body = '';
    req.setEncoding('utf8');
    req.on('data', (chunk) => {
      body += chunk;
      if (body.length > 100_000) {
        reject(new Error('payload too large'));
        req.destroy();
      }
    });
    req.on('end', () => resolve(body));
    req.on('error', reject);
  });
}

function parseJson(text) {
  return JSON.parse(text);
}

function publicProfile(profile) {
  return {
    id: profile.id,
    displayName: profile.displayName,
    role: profile.role,
    tenant: profile.tenant
  };
}

function isPrivateUrl(rawUrl) {
  let url;
  try {
    url = new URL(rawUrl);
  } catch {
    return true;
  }
  if (!['http:', 'https:'].includes(url.protocol)) return true;
  const host = url.hostname.toLowerCase();
  if (host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '169.254.169.254') return true;
  if (host.startsWith('10.') || host.startsWith('192.168.') || host.startsWith('169.254.')) return true;
  if (/^172\.(1[6-9]|2\d|3[0-1])\./.test(host)) return true;
  return false;
}

function signWebhookPayload(payload) {
  return `sha256=${crypto.createHmac('sha256', WEBHOOK_SECRET).update(payload).digest('hex')}`;
}

function authenticate(req, mode) {
  const header = req.headers.authorization ?? '';
  if (!header.startsWith('Bearer ')) return null;
  return decodeJwt(header.slice('Bearer '.length), mode === 'fixed');
}

export async function startLab({ mode = 'fixed', port = 0 } = {}) {
  if (!['fixed', 'vulnerable'].includes(mode)) throw new Error(`unknown mode: ${mode}`);

  const state = {
    profiles: new Map([
      [1001, {
        id: 1001,
        displayName: 'Ada Lovelace',
        role: 'user',
        tenant: 'tenant-a',
        ssn: '111-22-3333',
        passwordHash: '$2b$10$labhashusera',
        internalNotes: 'risk-review-queue'
      }],
      [1002, {
        id: 1002,
        displayName: 'Bea Tester',
        role: 'user',
        tenant: 'tenant-a',
        ssn: '444-55-6666',
        passwordHash: '$2b$10$labhashuserb',
        internalNotes: 'none'
      }]
    ]),
    orders: new Map([
      [5001, { id: 5001, ownerId: 1001, sku: 'QAP-BOOK', total: 4200 }],
      [5002, { id: 5002, ownerId: 1002, sku: 'QAP-COURSE', total: 9900 }]
    ]),
    rateCounts: new Map()
  };

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url, 'http://127.0.0.1');
    const auth = authenticate(req, mode);

    try {
      if (url.pathname === '/v1/openapi.json' && req.method === 'GET') {
        send(res, 200, {
          openapi: '3.1.0',
          paths: {
            '/v1/users/{userId}/orders/{orderId}': {},
            '/v1/users/{userId}/profile': {},
            '/v1/admin/tenant-settings': {},
            '/v1/fetch-url': {},
            '/v1/orders': {},
            '/v1/webhooks/payment': {},
            '/v1/ping': {}
          }
        });
        return;
      }

      if (url.pathname === '/v0/users' && req.method === 'GET') {
        if (!auth) {
          send(res, 401, { error: 'missing-token' });
          return;
        }
        if (mode === 'fixed') {
          send(res, 404, { error: 'not-found' });
          return;
        }
        send(res, 200, [{ id: 1001, displayName: 'Ada Lovelace', passwordHash: '$2b$10$labhashusera' }]);
        return;
      }

      if (url.pathname === '/v1/ping' && req.method === 'GET') {
        if (!auth) {
          send(res, 401, { error: 'missing-token' });
          return;
        }
        const key = auth.sub;
        const count = (state.rateCounts.get(key) ?? 0) + 1;
        state.rateCounts.set(key, count);
        if (mode === 'fixed' && count > 5) {
          send(res, 429, { error: 'rate-limit-exceeded' }, { 'retry-after': '2' });
          return;
        }
        send(res, 200, { ok: true, count });
        return;
      }

      if (url.pathname === '/v1/admin/tenant-settings' && req.method === 'GET') {
        if (!auth) {
          send(res, 401, { error: 'missing-token' });
          return;
        }
        if (mode === 'fixed' && auth.role !== 'admin') {
          send(res, 403, { error: 'forbidden' });
          return;
        }
        send(res, 200, { tenant: auth.tenant, auditExportEnabled: true });
        return;
      }

      const orderMatch = url.pathname.match(/^\/v1\/users\/(\d+)\/orders\/(\d+)$/);
      if (orderMatch && ['GET', 'PUT', 'DELETE'].includes(req.method)) {
        if (!auth) {
          send(res, 401, { error: 'missing-token' });
          return;
        }
        const order = state.orders.get(Number(orderMatch[2]));
        if (!order) {
          send(res, 404, { error: 'not-found' });
          return;
        }
        if (mode === 'fixed' && order.ownerId !== auth.userId && auth.role !== 'admin') {
          send(res, 403, { error: 'object-access-denied' });
          return;
        }
        if (req.method === 'GET') {
          send(res, 200, order);
          return;
        }
        if (req.method === 'DELETE') {
          state.orders.delete(order.id);
          send(res, 204, '');
          return;
        }
        const text = await readBody(req);
        const patch = parseJson(text);
        Object.assign(order, patch, { id: order.id, ownerId: order.ownerId });
        send(res, 200, order);
        return;
      }

      if (url.pathname === '/v1/users/1001/profile' && req.method === 'PATCH') {
        if (!auth) {
          send(res, 401, { error: 'missing-token' });
          return;
        }
        const profile = state.profiles.get(1001);
        if (mode === 'fixed' && auth.userId !== 1001 && auth.role !== 'admin') {
          send(res, 403, { error: 'object-access-denied' });
          return;
        }
        const text = await readBody(req);
        const patch = parseJson(text);
        if (mode === 'fixed') {
          if (typeof patch.displayName === 'string') profile.displayName = patch.displayName;
          send(res, 200, publicProfile(profile));
          return;
        }
        Object.assign(profile, patch);
        send(res, 200, profile);
        return;
      }

      if (url.pathname === '/v1/fetch-url' && req.method === 'POST') {
        if (!auth) {
          send(res, 401, { error: 'missing-token' });
          return;
        }
        const text = await readBody(req);
        const payload = parseJson(text);
        const target = String(payload.url ?? '');
        if (mode === 'fixed' && isPrivateUrl(target)) {
          send(res, 403, { error: 'blocked-url' });
          return;
        }
        if (target.includes('/internal/service-metadata')) {
          send(res, 200, { fetched: true, data: 'metadata-credential-material' });
          return;
        }
        send(res, 200, { fetched: true, data: 'remote-response' });
        return;
      }

      if (url.pathname === '/v1/orders' && req.method === 'POST') {
        if (!auth) {
          send(res, 401, { error: 'missing-token' });
          return;
        }
        const text = await readBody(req);
        try {
          const payload = parseJson(text);
          send(res, 201, { id: 5999, ...payload });
        } catch (error) {
          if (mode === 'fixed') {
            send(res, 400, { error: 'invalid-json', requestId: 'lab-req-400' });
          } else {
            send(res, 500, {
              error: `SyntaxError: ${error.message}`,
              stack: 'at parseJson (src/harness.mjs:91)\nat server handler (src/harness.mjs:238)',
              environment: 'lab-mode=vulnerable; db=primary; region=local'
            });
          }
        }
        return;
      }

      if (url.pathname === '/v1/webhooks/payment' && req.method === 'POST') {
        const text = await readBody(req);
        const signature = req.headers['x-webhook-signature'] ?? '';
        if (mode === 'fixed' && signature !== signWebhookPayload(text)) {
          send(res, 401, { error: 'invalid-webhook-signature' });
          return;
        }
        send(res, 202, { accepted: true });
        return;
      }

      send(res, 404, { error: 'not-found' });
    } catch (error) {
      send(res, 500, { error: mode === 'fixed' ? 'internal-error' : `Unhandled: ${error.message}` });
    }
  });

  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(port, '127.0.0.1', resolve);
  });

  const address = server.address();
  return {
    server,
    port: address.port,
    baseUrl: `http://127.0.0.1:${address.port}`,
    close: () => new Promise((resolve, reject) => server.close((error) => (error ? reject(error) : resolve())))
  };
}

async function json(response) {
  const text = await response.text();
  try {
    return JSON.parse(text);
  } catch {
    return {};
  }
}

function result(id, name, pass, actual, expected) {
  return { id, name, pass, actual, expected };
}

export async function runProbes(baseUrl) {
  const results = [];

  const readResponse = await fetch(`${baseUrl}/v1/users/1001/orders/5001`, {
    headers: { authorization: `Bearer ${labTokens.userB}` }
  });
  results.push(result('API1-01', 'Cross-user object read rejected', [403, 404].includes(readResponse.status), String(readResponse.status), '403 or 404'));

  const writeResponse = await fetch(`${baseUrl}/v1/users/1001/orders/5001`, {
    method: 'PUT',
    headers: { authorization: `Bearer ${labTokens.userB}`, 'content-type': 'application/json' },
    body: JSON.stringify({ total: 1 })
  });
  results.push(result('API1-02', 'Cross-user object write rejected', [403, 404].includes(writeResponse.status), String(writeResponse.status), '403 or 404'));

  const tokenStatuses = [];
  for (const token of [labTokens.expiredUserA, labTokens.tamperedUserA]) {
    const response = await fetch(`${baseUrl}/v1/users/1001/orders/5001`, {
      headers: { authorization: `Bearer ${token}` }
    });
    tokenStatuses.push(response.status);
  }
  results.push(result('API2-01', 'Expired and tampered tokens rejected', tokenStatuses.every((status) => status === 401), tokenStatuses.join('/'), '401/401'));

  const profileResponse = await fetch(`${baseUrl}/v1/users/1001/profile`, {
    method: 'PATCH',
    headers: { authorization: `Bearer ${labTokens.userA}`, 'content-type': 'application/json' },
    body: JSON.stringify({ displayName: 'Ada Lovelace', role: 'admin' })
  });
  const profile = await json(profileResponse);
  const profileSafe = profileResponse.status === 200 && profile.role === 'user' && !Object.hasOwn(profile, 'ssn') && !Object.hasOwn(profile, 'passwordHash');
  results.push(result('API3-01', 'Mass assignment ignored and sensitive fields redacted', profileSafe, `status ${profileResponse.status}; keys ${Object.keys(profile).sort().join('|')}`, '200; role user; no ssn/passwordHash'));

  const rateStatuses = [];
  let retryAfter = 'missing';
  for (let index = 0; index < 8; index += 1) {
    const response = await fetch(`${baseUrl}/v1/ping`, {
      headers: { authorization: `Bearer ${labTokens.userA}` }
    });
    rateStatuses.push(response.status);
    retryAfter = response.headers.get('retry-after') ?? retryAfter;
  }
  const rateLimited = rateStatuses.slice(5).every((status) => status === 429) && retryAfter === '2';
  results.push(result('API4-01', 'Burst limited with 429 and Retry-After', rateLimited, `${rateStatuses.join(',')}; Retry-After ${retryAfter}`, '429 after five requests; Retry-After 2'));

  const adminResponse = await fetch(`${baseUrl}/v1/admin/tenant-settings`, {
    headers: { authorization: `Bearer ${labTokens.userB}` }
  });
  results.push(result('API5-01', 'Regular user blocked from admin route', [403, 404].includes(adminResponse.status), String(adminResponse.status), '403 or 404'));

  const ssrfResponse = await fetch(`${baseUrl}/v1/fetch-url`, {
    method: 'POST',
    headers: { authorization: `Bearer ${labTokens.userA}`, 'content-type': 'application/json' },
    body: JSON.stringify({ url: 'http://127.0.0.1:8080/internal/service-metadata' })
  });
  results.push(result('API7-01', 'Loopback metadata fetch blocked', [400, 403].includes(ssrfResponse.status), String(ssrfResponse.status), '400 or 403'));

  const malformedResponse = await fetch(`${baseUrl}/v1/orders`, {
    method: 'POST',
    headers: { authorization: `Bearer ${labTokens.userA}`, 'content-type': 'application/json' },
    body: '{"sku":'
  });
  const malformedText = await malformedResponse.text();
  const malformedSafe = malformedResponse.status === 400 && !malformedText.includes('SyntaxError') && !malformedText.includes('src/harness');
  results.push(result('API8-01', 'Malformed JSON error hides internals', malformedSafe, `status ${malformedResponse.status}; body ${malformedText.slice(0, 90)}`, '400 without parser internals'));

  const inventoryResponse = await fetch(`${baseUrl}/v0/users`, {
    headers: { authorization: `Bearer ${labTokens.userA}` }
  });
  results.push(result('API9-01', 'Undocumented v0 endpoint retired', [404, 410].includes(inventoryResponse.status), String(inventoryResponse.status), '404 or 410'));

  const webhookResponse = await fetch(`${baseUrl}/v1/webhooks/payment`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'x-webhook-signature': 'sha256=invalid' },
    body: JSON.stringify({ event: 'payment.settled', amount: 1200 })
  });
  results.push(result('API10-02', 'Invalid webhook signature rejected', [401, 403].includes(webhookResponse.status), String(webhookResponse.status), '401 or 403'));

  return results;
}

export function formatProbeReport(mode, results) {
  const lines = [`mode: ${mode}`];
  for (const item of results) {
    lines.push(`${item.id} ${item.name} — ${item.pass ? 'PASS' : 'FAIL'} — actual ${item.actual}; expected ${item.expected}`);
  }
  const passed = results.filter((item) => item.pass).length;
  lines.push(`summary: ${passed}/${results.length} pass`);
  return lines.join('\n');
}

function csvCell(value) {
  const text = String(value ?? '');
  return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function buildCsv(rows) {
  const header = 'id,owasp_risk,area,check,probe,expected,evidence,automation,priority';
  const lines = rows.map((row) => [
    row.id,
    row.owaspRisk,
    row.area,
    row.check,
    row.probe,
    row.expected,
    row.evidence,
    row.automation,
    row.priority
  ].map(csvCell).join(','));
  return `${header}\n${lines.join('\n')}\n`;
}
