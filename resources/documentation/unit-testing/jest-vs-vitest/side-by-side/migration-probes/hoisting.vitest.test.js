// Same factory variable pattern written with Vitest API. Vitest hoists the factory before surrounding code.
import { fetchUser } from './fixtures/api.js';

const mockFetchUser = vi.fn(() => 'mocked user');

vi.mock('./fixtures/api.js', () => ({ fetchUser: mockFetchUser }));

describe('hoisting probe', () => {
  test('factory can read the mock-prefixed variable', () => {
    expect(fetchUser()).toBe('mocked user');
  });
});
