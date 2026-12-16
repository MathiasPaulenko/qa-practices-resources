// Jest hoisting experiment: a mock-prefixed variable referenced from a module factory.
import { fetchUser } from './fixtures/api.js';

const mockFetchUser = jest.fn(() => 'mocked user');

jest.mock('./fixtures/api.js', () => ({ fetchUser: mockFetchUser }));

describe('hoisting probe', () => {
  test('factory can read the mock-prefixed variable', () => {
    expect(fetchUser()).toBe('mocked user');
  });
});
