import http from 'node:http';

const PORT = Number(process.env.PORT || 4010);
const TOKEN = 'load-test-token';
const VALID_PASSWORD = 'correct-horse';
const VALID_USERS = new Set(['load@qapractices.dev', 'load2@qapractices.dev']);

const startedAt = Date.now();
const profileStartedAt = new Map();
const counters = {
  totalRequests: 0,
  authRequests: 0,
  orderReads: 0,
  orderCreates: 0,
  productReads: 0,
  unauthorized: 0,
  validationErrors: 0,
};
const retainedPayloads = [];

const baseLatency = {
  auth: 10,
  orders: 20,
  product: 5,
  createOrder: 25,
};

const degradedLatency = {
  auth: 20,
  orders: 180,
  product: 40,
  createOrder: 200,
};

const orders = [
  { id: 'ord-1001', status: 'pending', total: 129.9, currency: 'USD', createdAt: '2026-11-01T10:00:00.000Z' },
  { id: 'ord-1002', status: 'pending', total: 59.5, currency: 'USD', createdAt: '2026-11-01T10:03:00.000Z' },
  { id: 'ord-1003', status: 'paid', total: 249.0, currency: 'USD', createdAt: '2026-11-01T10:06:00.000Z' },
];

const product = {
  id: 42,
  sku: 'QAP-LOAD-042',
  name: 'Load testing workbook',
  price: 49.0,
  currency: 'USD',
  stock: 18,
};

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function send(res, status, body) {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'cache-control': 'no-store',
  });
  res.end(payload);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let body = '';
    req.on('data', (chunk) => {
      body += chunk;
      if (body.length > 1024 * 1024) {
        reject(new Error('request body too large'));
        req.destroy();
      }
    });
    req.on('end', () => {
      if (!body) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(body));
      } catch {
        reject(new Error('invalid JSON'));
      }
    });
    req.on('error', reject);
  });
}

function profileFor(req) {
  return req.headers['x-load-profile'] || 'normal';
}

function runKeyFor(req) {
  return `${profileFor(req)}:${req.headers['x-load-run'] || 'default'}`;
}

function latencyFor(endpoint, req) {
  const profile = profileFor(req);
  const key = runKeyFor(req);
  if (!profileStartedAt.has(key)) {
    profileStartedAt.set(key, Date.now());
  }

  let latency = baseLatency[endpoint] || 5;

  if (profile === 'degrading' && Date.now() - profileStartedAt.get(key) >= 5000) {
    latency = degradedLatency[endpoint] || latency * 4;
  }

  if (profile === 'leak') {
    retainedPayloads.push(Buffer.alloc(1024, endpoint.length));
    const leakPenalty = Math.min(180, retainedPayloads.length * 0.015);
    latency += leakPenalty;
  }

  return latency;
}

function unauthorized(res) {
  counters.unauthorized += 1;
  send(res, 401, { error: 'AUTH_REQUIRED', message: 'Send Authorization: Bearer load-test-token.' });
}

async function handle(req, res) {
  counters.totalRequests += 1;
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);

  if (url.pathname === '/health') {
    send(res, 200, { status: 'ok', service: 'k6-deterministic-api' });
    return;
  }

  if (url.pathname === '/reset' && req.method === 'POST') {
    retainedPayloads.length = 0;
    profileStartedAt.clear();
    counters.totalRequests = 0;
    counters.authRequests = 0;
    counters.orderReads = 0;
    counters.orderCreates = 0;
    counters.productReads = 0;
    counters.unauthorized = 0;
    counters.validationErrors = 0;
    send(res, 200, { status: 'reset' });
    return;
  }

  if (url.pathname === '/__state' && req.method === 'GET') {
    send(res, 200, {
      uptimeMs: Date.now() - startedAt,
      counters,
      retainedPayloads: retainedPayloads.length,
      retainedBytes: retainedPayloads.reduce((sum, item) => sum + item.length, 0),
      profileKeys: [...profileStartedAt.keys()].sort(),
    });
    return;
  }

  if (url.pathname === '/auth/token' && req.method === 'POST') {
    counters.authRequests += 1;
    await delay(latencyFor('auth', req));
    let body;
    try {
      body = await readBody(req);
    } catch {
      counters.validationErrors += 1;
      send(res, 400, { error: 'JSON_INVALID', message: 'The token request body must be valid JSON.' });
      return;
    }
    if (!VALID_USERS.has(body.email) || body.password !== VALID_PASSWORD) {
      counters.unauthorized += 1;
      send(res, 401, { error: 'AUTH_INVALID', message: 'Use the practice credentials from the companion README.' });
      return;
    }
    send(res, 200, { access_token: TOKEN, token_type: 'Bearer', expires_in: 900 });
    return;
  }

  const authorization = req.headers.authorization || '';
  if (authorization !== `Bearer ${TOKEN}`) {
    unauthorized(res);
    return;
  }

  if (url.pathname === '/orders' && req.method === 'GET') {
    counters.orderReads += 1;
    await delay(latencyFor('orders', req));
    const status = url.searchParams.get('status');
    const filtered = status ? orders.filter((order) => order.status === status) : orders;
    send(res, 200, { data: filtered, page: 1, limit: 20, total: filtered.length });
    return;
  }

  if (url.pathname === '/products/42' && req.method === 'GET') {
    counters.productReads += 1;
    await delay(latencyFor('product', req));
    send(res, 200, product);
    return;
  }

  if (url.pathname === '/orders' && req.method === 'POST') {
    counters.orderCreates += 1;
    await delay(latencyFor('createOrder', req));
    let body;
    try {
      body = await readBody(req);
    } catch {
      counters.validationErrors += 1;
      send(res, 400, { error: 'JSON_INVALID', message: 'The order body must be valid JSON.' });
      return;
    }
    const validItems = Array.isArray(body.items) && body.items.length > 0 && body.items.every((item) => (
      typeof item.sku === 'string' && item.sku.length > 0 && Number.isInteger(item.quantity) && item.quantity > 0
    ));
    if (!validItems) {
      counters.validationErrors += 1;
      send(res, 422, { error: 'ORDER_ITEMS_INVALID', message: 'items must contain sku and a positive integer quantity.' });
      return;
    }
    send(res, 201, { id: `ord-${1000 + counters.orderCreates}`, status: 'pending', accepted: true });
    return;
  }

  send(res, 404, { error: 'NOT_FOUND', message: `No practice endpoint exists for ${req.method} ${url.pathname}.` });
}

const server = http.createServer((req, res) => {
  handle(req, res).catch((error) => {
    send(res, 500, { error: 'PRACTICE_API_ERROR', message: error.message });
  });
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`k6 deterministic API listening on http://127.0.0.1:${PORT}`);
  console.log(`practice logins: ${[...VALID_USERS].join(', ')} / ${VALID_PASSWORD}`);
});
