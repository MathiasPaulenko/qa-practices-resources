import http from 'k6/http';
import { check } from 'k6';
import { SharedArray } from 'k6/data';
import { Rate, Trend } from 'k6/metrics';

export const orderJourneyDuration = new Trend('order_journey_duration');
export const orderWriteRejected = new Rate('order_write_rejected');

export const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:4010';

const practiceUsers = new SharedArray('practice users', () => open('../data/users.csv')
  .trim()
  .split('\n')
  .slice(1)
  .map((line) => line.trim())
  .filter(Boolean)
  .map((line) => {
    const [email, password] = line.split(',');
    return { email, password };
  }));

function practiceUserForCurrentVu() {
  const vu = __VU > 0 ? __VU : 1;
  return practiceUsers[(vu - 1) % practiceUsers.length];
}

export function authenticate() {
  const response = http.post(
    `${BASE_URL}/auth/token`,
    JSON.stringify(practiceUserForCurrentVu()),
    { headers: { 'content-type': 'application/json' }, tags: { endpoint: 'auth' } },
  );

  check(response, {
    'token endpoint returns 200': (res) => res.status === 200,
    'token endpoint returns a bearer token': (res) => res.json().access_token === 'load-test-token',
  });

  return response.json().access_token;
}

export function setupToken() {
  return { token: authenticate() };
}

export function runUserJourney(token, profile = 'normal', run = 'default') {
  const journeyStartedAt = Date.now();
  const params = {
    headers: {
      authorization: `Bearer ${token}`,
      'content-type': 'application/json',
      'x-load-profile': profile,
      'x-load-run': run,
    },
    tags: { profile, run },
  };

  const orders = http.get(`${BASE_URL}/orders?status=pending&limit=20`, { ...params, tags: { ...params.tags, endpoint: 'orders' } });
  const product = http.get(`${BASE_URL}/products/42`, { ...params, tags: { ...params.tags, endpoint: 'product' } });
  const created = http.post(
    `${BASE_URL}/orders`,
    JSON.stringify({ items: [{ sku: 'QAP-LOAD-042', quantity: 1 }] }),
    { ...params, tags: { ...params.tags, endpoint: 'create-order' } },
  );

  check(orders, {
    'orders list returns 200': (res) => res.status === 200,
    'orders list keeps the seeded shape': (res) => Array.isArray(res.json().data) && res.json().data.length === 2,
  });
  check(product, {
    'product read returns 200': (res) => res.status === 200,
    'product keeps the seeded sku': (res) => res.json().sku === 'QAP-LOAD-042',
  });
  check(created, {
    'order creation returns 201': (res) => res.status === 201,
    'order creation accepts the payload': (res) => res.json().accepted === true,
  });

  orderJourneyDuration.add(Date.now() - journeyStartedAt);
  orderWriteRejected.add(created.status !== 201);

  return { orders, product, created };
}

export function assertPracticeApiHealthy() {
  const response = http.get(`${BASE_URL}/health`, { tags: { endpoint: 'health' } });
  if (response.status !== 200) {
    throw new Error(`practice API health check failed with HTTP ${response.status}`);
  }
}
