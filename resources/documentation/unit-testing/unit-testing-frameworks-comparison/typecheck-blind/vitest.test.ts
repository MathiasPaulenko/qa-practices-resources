import { test, expect } from 'vitest';
import { sum } from './sloppy-math.js';

test('sum adds at runtime even though the module has a type error', () => {
  expect(sum(2, 3)).toBe(5);
});
