const express = require('express');

const app = express();
const port = Number(process.env.FINFLOW_PORT || 4010);
const mode = process.env.FINFLOW_MODE || 'fixed';
const validToken = 'finflow-local-token';
const validApiKey = 'local-demo-key';
const validWebhookSignature = 'whsec_local_demo';

app.use(express.json({ limit: '100kb' }));

let paymentSequence = 2;
let refundSequence = 1;

const payments = new Map([
  ['pay_seed_001', {
    payment_id: 'pay_seed_001',
    amount: 150.0,
    currency: 'USD',
    status: 'settled',
    processorCode: 'PAY-2025-OK',
    idempotency_key: 'seed-payment',
  }],
]);
const paymentKeys = new Map([['dup-seeded-key', 'pay_seed_001']]);
const refunds = new Map();

function errorResponse(req, res, status, processorCode, error, retryCount = 0) {
  return res.status(status).json({
    error,
    processorCode,
    retryCount,
    idempotency_key: req.body && req.body.correlation_id
      ? req.body.correlation_id
      : req.get('x-correlation-id') || null,
  });
}

function requireAuth(req, res, next) {
  if (req.get('authorization') !== `Bearer ${validToken}`) {
    return errorResponse(req, res, 401, 'ERR-TOKEN', 'invalid_or_expired_token');
  }
  return next();
}

function requireRequestMetadata(req, res, next) {
  if (!req.get('x-correlation-id') || !req.get('x-request-signature')) {
    return errorResponse(req, res, 400, 'ERR-REQUEST-METADATA', 'missing_correlation_or_signature');
  }
  return next();
}

app.get('/health', (_req, res) => {
  res.json({ status: 'ok', mode });
});

app.post('/auth/login', (req, res) => {
  if (!req.body || req.body.api_key !== validApiKey || req.body.merchant_id !== 'mch_finflow_001') {
    return errorResponse(req, res, 401, 'ERR-AUTH', 'invalid_merchant_credentials');
  }

  return res.json({
    access_token: validToken,
    token_type: 'Bearer',
    expires_in: 900,
  });
});

app.post('/v3/payments', requireAuth, requireRequestMetadata, (req, res) => {
  const amount = Number(req.body.amount);
  const currency = String(req.body.currency || '');
  const key = String(req.body.idempotency_key || '');

  if (!Number.isFinite(amount) || amount <= 0) {
    return errorResponse(req, res, 422, 'ERR-AMOUNT', 'amount_must_be_positive');
  }

  if (!['USD', 'EUR', 'GBP', 'BRL', 'ARS'].includes(currency)) {
    return errorResponse(req, res, 422, 'ERR-CURRENCY', 'unsupported_currency');
  }

  if (paymentKeys.has(key)) {
    return errorResponse(req, res, 409, 'ERR-IDEMPOTENT', 'idempotency_key_already_used');
  }

  const paymentId = `pay_${String(paymentSequence).padStart(3, '0')}`;
  paymentSequence += 1;
  const payment = {
    payment_id: paymentId,
    amount,
    currency,
    status: 'authorized',
    processorCode: 'PAY-2025-OK',
    idempotency_key: key,
  };
  payments.set(paymentId, payment);
  paymentKeys.set(key, paymentId);

  return res.status(201).json(payment);
});

app.get('/v3/payments/:paymentId', requireAuth, (req, res) => {
  const payment = payments.get(req.params.paymentId);
  if (!payment) {
    return errorResponse(req, res, 404, 'ERR-NOT-FOUND', 'payment_not_found');
  }
  return res.json(payment);
});

app.post('/v3/refunds', requireAuth, requireRequestMetadata, (req, res) => {
  const amount = Number(req.body.amount);
  const reason = String(req.body.reason || '');
  const key = String(req.body.correlation_id || '');

  if (!key) {
    return errorResponse(req, res, 400, 'ERR-CORRELATION', 'correlation_id_required');
  }

  if (mode === 'regression' && reason === 'duplicate-charge-retry') {
    return errorResponse(req, res, 422, 'RFN-2025-RETRY', 'correlation_id_expired', 1);
  }

  if (refunds.has(key)) {
    const existing = refunds.get(key);
    return res.status(201).json({
      ...existing,
      deduplicated: true,
      retryCount: 1,
    });
  }

  if (!Number.isFinite(amount) || amount <= 0 || reason === 'negative-amount' || reason === 'amount-exceeds-payment') {
    return errorResponse(req, res, 422, 'ERR-AMOUNT', 'refund_amount_not_refundable');
  }

  if (reason === 'expired-correlation-id') {
    return errorResponse(req, res, 422, 'RFN-2025-RETRY', 'correlation_id_expired', 3);
  }

  const refund = {
    refund_id: `rfn_${String(refundSequence).padStart(3, '0')}`,
    payment_id: req.body.payment_id,
    amount,
    reason,
    status: 'processed',
    processorCode: 'RFN-2025-OK',
    idempotency_key: key,
    retryCount: reason === 'duplicate-charge-retry' ? 1 : 0,
  };
  refundSequence += 1;
  refunds.set(key, refund);

  return res.status(201).json(refund);
});

app.post('/v3/webhooks/processor', (req, res) => {
  if (req.get('x-webhook-signature') !== validWebhookSignature) {
    return errorResponse(req, res, 401, 'ERR-WEBHOOK-SIGNATURE', 'invalid_webhook_signature');
  }
  return res.status(204).send();
});

app.listen(port, '127.0.0.1', () => {
  console.log(`FinFlow mock listening on http://127.0.0.1:${port} (${mode})`);
});
