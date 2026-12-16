// Correct Vitest module factory shape: return an object with explicit exports.
import greeting, { namedGreeting } from './fixtures/greeting.js';

vi.mock('./fixtures/greeting.js', () => ({
  default: 'mocked default greeting',
  namedGreeting: () => 'mocked named greeting',
}));

describe('correct Vitest module factory shape', () => {
  test('default and named exports come from the factory object', () => {
    expect(greeting).toBe('mocked default greeting');
    expect(namedGreeting()).toBe('mocked named greeting');
  });
});
