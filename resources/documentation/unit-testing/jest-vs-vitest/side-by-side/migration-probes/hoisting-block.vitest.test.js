// Vitest 5 rejects vi.mock when it is nested inside a block instead of top level.
import { fetchUser } from './fixtures/api.js';

describe('mock declared inside a describe block', () => {
  vi.mock('./fixtures/api.js', () => ({ fetchUser: () => 'mocked user' }));

  test('the hoisted factory still applies', () => {
    expect(fetchUser()).toBe('mocked user');
  });
});
