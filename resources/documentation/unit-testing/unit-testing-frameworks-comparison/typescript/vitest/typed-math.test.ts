import { test, expect } from 'vitest';
import { multiplyPositive } from '../typed-math.js';

test('vitest transpiles and runs TypeScript source', () => {
  expect(multiplyPositive(3, 4)).toBe(12);
});
