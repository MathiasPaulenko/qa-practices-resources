import { assertPracticeApiHealthy, runUserJourney, setupToken } from '../lib/common.js';

export const options = {
  vus: 2,
  duration: '10s',
  thresholds: {
    checks: ['rate==1'],
    http_req_failed: ['rate==0'],
    http_req_duration: ['p(95)<500'],
  },
};

export function setup() {
  return setupToken();
}

export default function (data) {
  runUserJourney(data.token, 'normal', 'smoke');
}

export function teardown() {
  assertPracticeApiHealthy();
}
