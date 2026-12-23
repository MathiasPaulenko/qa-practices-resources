// Post-deploy smoke test with k6.
// Runs a short pass against one release-critical endpoint and fails if
// latency or error rate crosses the threshold.
//
// The checks threshold is the guard against vacuous green runs: a malformed
// URL or a dead host records zero HTTP metrics, so latency and error-rate
// thresholds alone would pass without verifying anything.
//
// Usage:
//   k6 run -e BASE_URL=https://api.yourdomain.com -e SMOKE_PATH=/health smoke-test.js
//
// Requires: k6 (https://k6.io)

import http from 'k6/http';
import { check, sleep } from 'k6';

const baseUrl = __ENV.BASE_URL;
const smokePath = __ENV.SMOKE_PATH || '/health';

if (!baseUrl) {
  throw new Error('Set BASE_URL to the API host you want to verify');
}

export const options = {
  thresholds: {
    http_req_duration: ['p(95)<500'],
    http_req_failed: ['rate<0.01'],
    checks: ['rate>0.99'],
  },
  vus: 5,
  duration: '30s',
};

export default function () {
  const res = http.get(`${baseUrl}${smokePath}`);
  check(res, {
    'status is 200': (r) => r.status === 200,
    'response time < 500ms': (r) => r.timings.duration < 500,
  });
  sleep(1);
}
