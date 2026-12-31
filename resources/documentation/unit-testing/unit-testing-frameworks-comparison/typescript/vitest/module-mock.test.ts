import { test, expect, vi } from 'vitest';
import { loadUser } from '../fixtures/mocked-subject.js';

vi.mock('../fixtures/mocked-client.js', () => ({
  fetchUser: vi.fn(() => Promise.resolve({ id: 7 })),
}));

test('vitest replaces a TypeScript ESM dependency', async () => {
  const result = await loadUser();
  expect(result.id).toBe(7);
});
