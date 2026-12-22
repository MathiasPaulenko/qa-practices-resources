import http from 'node:http';

const port = Number(process.env.AUDIT_API_PORT || 4010);
const token = 'practice-session-token';
const credentials = {
  email: 'audit@qapractices.test',
  password: 'practice-password',
};

let items;

function resetItems() {
  items = new Map([
    ['1', { id: 1, name: 'Seeded audit item', status: 'active' }],
    ['2', { id: 2, name: 'Regression fixture', status: 'archived' }],
  ]);
}

function sendJson(res, status, body) {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'content-length': Buffer.byteLength(payload),
  });
  res.end(payload);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let body = '';
    req.on('data', (chunk) => {
      body += chunk;
      if (body.length > 100_000) {
        reject(new Error('request body too large'));
        req.destroy();
      }
    });
    req.on('end', () => resolve(body));
    req.on('error', reject);
  });
}

function hasToken(req) {
  return req.headers.authorization === `Bearer ${token}`;
}

resetItems();

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);

  if (req.method === 'GET' && url.pathname === '/health') {
    sendJson(res, 200, { ok: true });
    return;
  }

  if (req.method === 'POST' && (url.pathname === '/__reset' || url.pathname === '/reset')) {
    resetItems();
    sendJson(res, 200, { reset: true, items: items.size });
    return;
  }

  if (req.method === 'POST' && url.pathname === '/auth/login') {
    const rawBody = await readBody(req);
    let body = {};
    try {
      body = JSON.parse(rawBody || '{}');
    } catch (_) {
      sendJson(res, 400, { error: 'invalid_json', message: 'Login body must be JSON.' });
      return;
    }

    if (body.email === credentials.email && body.password === credentials.password) {
      sendJson(res, 200, {
        token,
        user: { email: credentials.email, role: 'qa-auditor' },
      });
    } else {
      sendJson(res, 401, { error: 'invalid_credentials', message: 'The practice credentials were rejected.' });
    }
    return;
  }

  if (req.method === 'GET' && url.pathname === '/echo') {
    sendJson(res, 200, {
      query: Object.fromEntries(url.searchParams.entries()),
      authorization: req.headers.authorization || null,
    });
    return;
  }

  const itemMatch = url.pathname.match(/^\/items\/(\d+)$/);
  if (req.method === 'GET' && itemMatch) {
    if (!hasToken(req)) {
      sendJson(res, 401, { error: 'missing_token', message: 'A Bearer token is required for item reads.' });
      return;
    }

    const item = items.get(itemMatch[1]);
    if (!item) {
      sendJson(res, 404, { error: 'item_not_found', message: `Item ${itemMatch[1]} does not exist.` });
      return;
    }

    sendJson(res, 200, { item });
    return;
  }

  sendJson(res, 404, { error: 'not_found', message: `No practice route matches ${req.method} ${url.pathname}.` });
});

server.listen(port, '127.0.0.1', () => {
  console.log(`postman audit practice API listening on http://127.0.0.1:${port}`);
});
