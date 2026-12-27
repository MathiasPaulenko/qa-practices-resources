import { expect, test } from '@playwright/test';
import {
  EXPECTED_REFERENCE,
  fillAutomated,
  prepareRegistrationPage,
  submitOnce,
  submitWithRetryOnServerError,
} from '../shared/registration.mjs';

test('stable seeded registration reaches the deterministic success oracle', async ({ page }) => {
  const input = await prepareRegistrationPage(page, { seed: 42, latency: 0, errorRate: 0 });
  await fillAutomated(page, input);
  const result = await submitOnce(page);

  expect(result.response).toBe('success');
  expect(result.formState).toBe('success');
  expect(result.reference).toBe(EXPECTED_REFERENCE);
  expect(result.validationErrors).toBe(0);
});

test('hardened submission retries only the deterministic server-error response', async ({ page }) => {
  const input = await prepareRegistrationPage(page, { seed: 42, latency: 0, errorRate: 50 });
  await fillAutomated(page, input);
  const attempts = await submitWithRetryOnServerError(page, 3);

  expect(attempts.map((attempt) => attempt.response)).toEqual(['server-error', 'server-error', 'success']);
  expect(attempts.at(-1).reference).toBe(EXPECTED_REFERENCE);
  expect(attempts.at(-1).attempts).toBe(3);
});

test('the functional oracle still passes when the layout-broken mode is active', async ({ page }) => {
  const input = await prepareRegistrationPage(page, { seed: 42, latency: 0, errorRate: 0, problem: 'layout-broken' });
  await expect(page.locator('.problem-layout-broken')).toHaveCount(1);
  await fillAutomated(page, input);
  const result = await submitOnce(page);

  expect(result.response).toBe('success');
  expect(result.reference).toBe(EXPECTED_REFERENCE);
});
