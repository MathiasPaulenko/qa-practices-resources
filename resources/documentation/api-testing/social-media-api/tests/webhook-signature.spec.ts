import crypto from 'node:crypto';
import { test, expect } from '@playwright/test';

const APP_SECRET = process.env.META_APP_SECRET ?? 'test-secret';
const payload = JSON.stringify({ object: 'page', entry: [{ id: '123', changes: [] }] });
const signature = 'sha256=' + crypto.createHmac('sha256', APP_SECRET).update(payload).digest('hex');

function verify(payload: string, header: string, secret: string): boolean {
  const expected = 'sha256=' + crypto.createHmac('sha256', secret).update(payload).digest('hex');
  const received = Buffer.from(header);
  const wanted = Buffer.from(expected);
  // timingSafeEqual throws on length mismatch — reject malformed headers instead
  return received.length === wanted.length && crypto.timingSafeEqual(received, wanted);
}

test('accepts valid signature', () => {
  expect(verify(payload, signature, APP_SECRET)).toBe(true);
});

test('rejects tampered payload and wrong secret', () => {
  expect(verify(payload + 'x', signature, APP_SECRET)).toBe(false);
  expect(verify(payload, signature, 'wrong-secret')).toBe(false);
});

test('rejects missing sha256 prefix', () => {
  expect(verify(payload, signature.replace('sha256=', ''), APP_SECRET)).toBe(false);
});
