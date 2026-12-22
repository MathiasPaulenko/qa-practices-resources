import { sleep } from 'k6';
import { assertPracticeApiHealthy, runUserJourney, setupToken } from '../lib/common.js';

export const options = {
  scenarios: {
    sla_load: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '15s', target: 20 },
        { duration: '20s', target: 50 },
        { duration: '10s', target: 0 },
      ],
      gracefulRampDown: '5s',
    },
  },
  thresholds: {
    checks: ['rate>0.99'],
    http_req_failed: ['rate<0.01'],
    'http_req_duration{endpoint:orders}': ['p(95)<250'],
    'http_req_duration{endpoint:create-order}': ['p(95)<300'],
    order_journey_duration: ['p(95)<500'],
    order_write_rejected: ['rate<0.01'],
  },
};

export function setup() {
  return setupToken();
}

export default function (data) {
  runUserJourney(data.token, 'normal', 'load');
  sleep(0.2);
}

export function teardown() {
  assertPracticeApiHealthy();
}
