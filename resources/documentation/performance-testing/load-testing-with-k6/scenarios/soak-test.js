import { assertPracticeApiHealthy, runUserJourney, setupToken } from '../lib/common.js';

export const options = {
  scenarios: {
    leak_canary: {
      executor: 'constant-arrival-rate',
      rate: 15,
      timeUnit: '1s',
      duration: '90s',
      preAllocatedVUs: 10,
      maxVUs: 40,
    },
  },
  thresholds: {
    checks: ['rate>0.99'],
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<450'],
  },
};

export function setup() {
  return setupToken();
}

export default function (data) {
  runUserJourney(data.token, 'leak', 'soak');
}

export function teardown() {
  assertPracticeApiHealthy();
}
