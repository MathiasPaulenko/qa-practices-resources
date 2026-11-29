import http from 'k6/http';
import { check, group, sleep, fail } from 'k6';
import { Counter, Trend, Rate } from 'k6/metrics';
import { expect } from 'https://jslib.k6.io/k6-testing/0.5.0/index.js';

// Assertions-focused k6 script template (k6 >= 1.0).
// Fill the per-endpoint checks before running: decide what "correct" means
// per request, then encode the contract in thresholds below.

// ---- Custom metrics: business-level assertions ----
const orderSuccess = new Rate('order_success_rate');
const checkoutLatency = new Trend('checkout_latency');
const authFailures = new Counter('auth_failures');

export const options = {
  scenarios: {
    baseline: {
      executor: 'constant-vus',
      vus: 50,
      duration: '5m',
    },
  },
  // ---- Thresholds = assertions that fail the run ----
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<800', 'p(99)<1500'],
    'http_req_duration{endpoint:checkout}': ['p(95)<500'],
    checks: ['rate>0.99'],
    order_success_rate: ['rate>0.995'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'https://api.staging.internal';

export default function () {
  group('auth', () => {
    const res = http.post(`${BASE_URL}/auth/login`, JSON.stringify({
      user: __ENV.TEST_USER,
      pass: __ENV.TEST_PASS,
    }), { headers: { 'Content-Type': 'application/json' }, tags: { endpoint: 'login' } });

    const ok = check(res, {
      'login: status 200': (r) => r.status === 200,
      'login: has token': (r) => r.json('token') !== undefined,
      'login: under 400ms': (r) => r.timings.duration < 400,
    });
    if (!ok) { authFailures.add(1); return; }

    expect(res.status, 'login status').toBe(200);
    sleep(1);
  });
}
