import { assertPracticeApiHealthy, runUserJourney, setupToken } from '../lib/common.js';

export const options = {
  scenarios: {
    fixed_user_pool: {
      executor: 'constant-vus',
      vus: 3,
      duration: '35s',
    },
  },
  thresholds: {
    checks: ['rate>0.99'],
    http_req_failed: ['rate<0.01'],
  },
};

export function setup() {
  return setupToken();
}

export default function (data) {
  runUserJourney(data.token, 'degrading', 'closed');
}

export function teardown() {
  assertPracticeApiHealthy();
}
