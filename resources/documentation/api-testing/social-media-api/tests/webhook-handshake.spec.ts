import { test, expect } from '@playwright/test';

// Simulates Meta's GET subscription challenge against a local handler.
// The handler must return hub.challenge verbatim when hub.verify_token matches.
const VERIFY_TOKEN = process.env.WEBHOOK_VERIFY_TOKEN ?? 'test-verify-token';

function webhookChallengeHandler(query: URLSearchParams): { status: number; body: string } {
  if (query.get('hub.mode') === 'subscribe' && query.get('hub.verify_token') === VERIFY_TOKEN) {
    return { status: 200, body: query.get('hub.challenge') ?? '' };
  }
  return { status: 403, body: 'forbidden' };
}

test('echoes hub.challenge on valid subscription handshake', () => {
  const q = new URLSearchParams({ 'hub.mode': 'subscribe', 'hub.verify_token': VERIFY_TOKEN, 'hub.challenge': 'CHALLENGE_123' });
  const res = webhookChallengeHandler(q);
  expect(res.status).toBe(200);
  expect(res.body).toBe('CHALLENGE_123');
});

test('rejects wrong verify_token', () => {
  const q = new URLSearchParams({ 'hub.mode': 'subscribe', 'hub.verify_token': 'wrong', 'hub.challenge': 'CHALLENGE_123' });
  expect(webhookChallengeHandler(q).status).toBe(403);
});
