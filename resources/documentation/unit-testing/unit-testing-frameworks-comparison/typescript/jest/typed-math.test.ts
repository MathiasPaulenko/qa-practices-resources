import { test, expect } from '@jest/globals';
import { multiplyPositive } from '../typed-math.js';

test('jest transpiles and runs TypeScript source', () => {
  expect(multiplyPositive(3, 4)).toBe(12);
});
