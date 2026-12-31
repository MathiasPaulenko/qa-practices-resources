import { jest, test, expect } from '@jest/globals';

jest.unstable_mockModule('../fixtures/mocked-client.js', () => ({
  fetchUser: jest.fn(() => Promise.resolve({ id: 7 })),
}));

const { loadUser } = await import('../fixtures/mocked-subject.js');

test('jest replaces a TypeScript ESM dependency', async () => {
  const result = await loadUser();
  expect(result.id).toBe(7);
});
