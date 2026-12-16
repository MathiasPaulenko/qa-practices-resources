// Jest hoists jest.mock even when it is written inside a describe block.
import { fetchUser } from './fixtures/api.js';

describe('mock declared inside a describe block', () => {
  jest.mock('./fixtures/api.js', () => ({ fetchUser: () => 'mocked user' }));

  test('the hoisted factory still applies', () => {
    expect(fetchUser()).toBe('mocked user');
  });
});
