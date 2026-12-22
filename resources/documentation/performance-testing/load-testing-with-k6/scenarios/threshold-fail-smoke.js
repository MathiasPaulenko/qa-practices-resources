import { sleep } from 'k6';
import { assertPracticeApiHealthy, runUserJourney, setupToken } from '../lib/common.js';

export const options = {
  vus: 1,
  duration: '5s',
  thresholds: {
    checks: ['rate==1'],
    http_req_failed: ['rate==0'],
    http_req_duration: ['p(95)<1'],
  },
};

export function setup() {
  return setupToken();
}

export default function (data) {
  runUserJourney(data.token, 'normal', 'threshold-fail');
  sleep(0.2);
}

export function teardown() {
  assertPracticeApiHealthy();
}
