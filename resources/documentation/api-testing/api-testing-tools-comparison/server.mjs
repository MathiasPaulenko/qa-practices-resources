import http from 'node:http';

const port = Number(process.env.PAYFUSE_API_PORT || 4021);
const token = 'practice-token';

let state;

function resetState() {
  state = {
    carts: new Map(),
    transactions: new Map(),
    refunds: new Map(),
    cartSequence: 0,
    transactionSequence: 0,
    refundSequence: 0,
  };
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

async function readJson(req, res) {
  try {
    return JSON.parse((await readBody(req)) || '{}');
  } catch (_) {
    sendJson(res, 400, { error: 'invalid_json', message: 'Request body must be valid JSON.' });
    return null;
  }
}

function authorized(req) {
  return req.headers.authorization === `Bearer ${token}`;
}

function requireAuth(req, res) {
  if (authorized(req)) return true;
  sendJson(res, 401, { error: 'missing_token', message: 'A Bearer practice token is required.' });
  return false;
}

resetState();

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);

  if (req.method === 'GET' && url.pathname === '/health') {
    sendJson(res, 200, { ok: true, service: 'payfuse-checkout-practice' });
    return;
  }

  if (req.method === 'POST' && url.pathname === '/reset') {
    resetState();
    sendJson(res, 200, { reset: true });
    return;
  }

  if (!requireAuth(req, res)) return;

  if (req.method === 'POST' && url.pathname === '/carts') {
    state.cartSequence += 1;
    const cartId = `cart-contract-${String(state.cartSequence).padStart(3, '0')}`;
    const cart = { cartId, items: [], createdAt: '2026-01-05T10:00:00.000Z' };
    state.carts.set(cartId, cart);
    sendJson(res, 201, { cartId, status: 'open' });
    return;
  }

  const itemMatch = url.pathname.match(/^\/carts\/([^/]+)\/items$/);
  if (req.method === 'POST' && itemMatch) {
    const cart = state.carts.get(itemMatch[1]);
    if (!cart) {
      sendJson(res, 404, { error: 'cart_not_found', message: `Cart ${itemMatch[1]} does not exist.` });
      return;
    }
    const body = await readJson(req, res);
    if (body === null) return;
    if (!Number.isInteger(body.productId) || !Number.isInteger(body.quantity) || body.quantity < 1) {
      sendJson(res, 400, { error: 'invalid_item', message: 'productId and a positive integer quantity are required.' });
      return;
    }
    cart.items.push({ productId: body.productId, quantity: body.quantity });
    sendJson(res, 200, {
      cartId: cart.cartId,
      productId: body.productId,
      quantity: body.quantity,
      itemCount: cart.items.length,
      stockSufficient: true,
    });
    return;
  }

  if (req.method === 'POST' && url.pathname === '/checkout') {
    const body = await readJson(req, res);
    if (body === null) return;
    const cart = state.carts.get(body.cartId);
    if (!cart) {
      sendJson(res, 404, { error: 'cart_not_found', message: `Cart ${body.cartId} does not exist.` });
      return;
    }
    if (cart.items.length === 0) {
      sendJson(res, 422, { error: 'empty_cart', message: 'Checkout requires at least one cart item.' });
      return;
    }
    state.transactionSequence += 1;
    const transactionId = `txn-contract-${String(state.transactionSequence).padStart(3, '0')}`;
    const amount = cart.items.reduce((total, item) => total + item.quantity * 4200, 0);
    state.transactions.set(transactionId, { transactionId, cartId: cart.cartId, amount, status: 'succeeded' });
    sendJson(res, 201, { transactionId, cartId: cart.cartId, amount, status: 'succeeded' });
    return;
  }

  if (req.method === 'POST' && url.pathname === '/refunds') {
    const body = await readJson(req, res);
    if (body === null) return;
    const transaction = state.transactions.get(body.transactionId);
    if (!transaction) {
      sendJson(res, 404, { error: 'transaction_not_found', message: `Transaction ${body.transactionId} does not exist.` });
      return;
    }
    if (!Number.isInteger(body.amount) || body.amount < 1 || body.amount > transaction.amount) {
      sendJson(res, 422, { error: 'invalid_refund_amount', message: 'Refund amount must be between 1 and the transaction amount.' });
      return;
    }
    state.refundSequence += 1;
    const refundId = `rfnd-contract-${String(state.refundSequence).padStart(3, '0')}`;
    state.refunds.set(refundId, { refundId, transactionId: transaction.transactionId, amount: body.amount, status: 'succeeded' });
    sendJson(res, 201, { refundId, transactionId: transaction.transactionId, amount: body.amount, status: 'succeeded' });
    return;
  }

  sendJson(res, 404, { error: 'not_found', message: `No practice route matches ${req.method} ${url.pathname}.` });
});

server.listen(port, '127.0.0.1', () => {
  console.log(`PayFuse checkout practice API listening on http://127.0.0.1:${port}`);
});
