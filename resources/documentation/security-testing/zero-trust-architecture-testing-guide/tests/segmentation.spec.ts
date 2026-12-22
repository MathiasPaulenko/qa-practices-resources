import { test, expect } from '@playwright/test';

// East-west segmentation model: a routing table that mimics
// deny-by-default NetworkPolicy. Pairs not in the allowlist
// simulate a connection timeout (the observable deny signal),
// allowed pairs return 200.
const ALLOWED_FLOWS: Array<[string, string]> = [['frontend', 'api']];

function canReach(from: string, to: string): 'timeout' | 'ok' {
  return ALLOWED_FLOWS.some(([f, t]) => f === from && t === to) ? 'ok' : 'timeout';
}

test.describe('micro-segmentation deny-by-default', () => {
  test('frontend cannot reach the database segment', () => {
    expect(canReach('frontend', 'db')).toBe('timeout');
  });

  test('frontend cannot reach the admin-tools segment', () => {
    expect(canReach('frontend', 'admin-tools')).toBe('timeout');
  });

  test('api cannot reach other api instances (no lateral fan-out)', () => {
    expect(canReach('api', 'api-2')).toBe('timeout');
  });

  test('explicitly allowed flow still works', () => {
    expect(canReach('frontend', 'api')).toBe('ok');
  });

  test('every denied pair times out rather than connecting', () => {
    const segments = ['frontend', 'api', 'db', 'admin-tools'];
    for (const from of segments) {
      for (const to of segments) {
        if (from === to || ALLOWED_FLOWS.some(([f, t]) => f === from && t === to)) continue;
        expect(canReach(from, to), `${from} -> ${to} must be isolated`).toBe('timeout');
      }
    }
  });
});
