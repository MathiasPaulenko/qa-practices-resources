// Vitest-safe factory variable pattern: vi.hoisted initializes the mock before the hoisted factory runs.
import { fetchUser } from './fixtures/api.js';

const mockFetchUser = vi.hoisted(() => vi.fn(() => 'mocked user'));

vi.mock('./fixtures/api.js', () => ({ fetchUser: mockFetchUser }));

describe('hoisting-safe Vitest factory', () => {
  test('vi.hoisted value is available to the factory', () => {
    expect(fetchUser()).toBe('mocked user');
  });
});
