// Jest-safe factory variable pattern: defer reading the variable until the mocked export is invoked.
import { fetchUser } from './fixtures/api.js';

const mockFetchUser = jest.fn(() => 'mocked user');

jest.mock('./fixtures/api.js', () => ({
  fetchUser: (...args) => mockFetchUser(...args),
}));

describe('hoisting-safe Jest factory', () => {
  test('lazy closure reads the initialized variable', () => {
    expect(fetchUser()).toBe('mocked user');
  });
});
