import http from 'k6/http';
import { check, group, sleep, fail } from 'k6';
import { Counter, Trend, Rate } from 'k6/metrics';

// Completed sample: checkout API baseline assertions (k6 1.2.0).
// Run: k6 run --env TEST_PASS=<password> checkout-assertions.js

const orderSuccess = new Rate('order_success_rate');
const checkoutLatency = new Trend('checkout_latency');
const authFailures = new Counter('auth_failures');

export const options = {
  scenarios: {
    checkout_baseline: {
      executor: 'constant-vus',
      vus: 50,
      duration: '5m',
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<800'],
    'http_req_duration{endpoint:checkout}': ['p(95)<500'],
    checks: ['rate>0.99'],
    order_success_rate: ['rate>0.995'],
  },
};

const BASE_URL = 'https://api.preprod.internal';

export default function () {
  let token;
  group('auth', () => {
    const res = http.post(`${BASE_URL}/api/v1/auth/login`,
      JSON.stringify({ user: 'loadtest@qa.internal', pass: __ENV.TEST_PASS }),
      { headers: { 'Content-Type': 'application/json' }, tags: { endpoint: 'login' } });

    const ok = check(res, {
      'login: status 200': (r) => r.status === 200,
      'login: has token': (r) => r.json('token') !== undefined,
      'login: under 400ms': (r) => r.timings.duration < 400,
    });
    if (!ok) { authFailures.add(1); fail('auth broken — aborting iteration'); }
    token = res.json('token');
    sleep(1);
  });

  group('checkout', () => {
    const res = http.post(`${BASE_URL}/api/v1/orders`,
      JSON.stringify({ items: [{ sku: 'SKU-1042', qty: 1 }] }),
      { headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }, tags: { endpoint: 'checkout' } });

    const ok = check(res, {
      'checkout: status 201': (r) => r.status === 201,
      'checkout: order id': (r) => /^ord_/.test(r.json('id') || ''),
      'checkout: under 500ms': (r) => r.timings.duration < 500,
    });
    orderSuccess.add(ok);
    checkoutLatency.add(res.timings.duration);
    sleep(2);
  });
}
