import { assertPracticeApiHealthy, runUserJourney, setupToken } from '../lib/common.js';

export const options = {
  scenarios: {
    fixed_arrival_rate: {
      executor: 'constant-arrival-rate',
      rate: 30,
      timeUnit: '1s',
      duration: '35s',
      preAllocatedVUs: 30,
      maxVUs: 80,
    },
  },
  thresholds: {
    checks: ['rate>0.99'],
    http_req_failed: ['rate<0.01'],
    dropped_iterations: ['count==0'],
  },
};

export function setup() {
  return setupToken();
}

export default function (data) {
  runUserJourney(data.token, 'degrading', 'open');
}

export function teardown() {
  assertPracticeApiHealthy();
}
