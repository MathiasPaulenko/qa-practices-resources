// math.test.js
import { jest, beforeEach, test, expect } from '@jest/globals';

jest.unstable_mockModule('./api.js', () => ({
  fetchData: jest.fn(() => Promise.resolve({ id: 1 })),
}));

const { sum, asyncFetch } = await import('./math.js');

beforeEach(() => {
  jest.clearAllMocks();
});

test('sums two numbers', () => {
  expect(sum(2, 3)).toBe(5);
});

test('mocks async fetch', async () => {
  const data = await asyncFetch();
  expect(data.id).toBe(1);
});
