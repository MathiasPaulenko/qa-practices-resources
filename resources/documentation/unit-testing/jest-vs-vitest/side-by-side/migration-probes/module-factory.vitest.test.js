// Same factory shape written with Jest semantics. Vitest expects an object of exports instead.
import greeting from './fixtures/greeting.js';

vi.mock('./fixtures/greeting.js', () => 'mocked default greeting');

describe('module factory shape probe', () => {
  test('factory return becomes the default export', () => {
    expect(greeting).toBe('mocked default greeting');
  });
});
