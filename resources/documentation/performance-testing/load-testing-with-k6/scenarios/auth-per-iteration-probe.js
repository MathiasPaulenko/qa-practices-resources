import { assertPracticeApiHealthy, authenticate, runUserJourney } from '../lib/common.js';

export const options = {
  vus: 2,
  duration: '10s',
  thresholds: {
    checks: ['rate==1'],
    http_req_failed: ['rate==0'],
    http_req_duration: ['p(95)<500'],
  },
};

export default function () {
  const token = authenticate();
  runUserJourney(token, 'normal', 'auth-per-iteration');
}

export function teardown() {
  assertPracticeApiHealthy();
}
