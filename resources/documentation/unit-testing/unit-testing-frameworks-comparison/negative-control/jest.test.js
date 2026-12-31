import { test, expect } from '@jest/globals';

test('negative control must fail when the runner is discriminating', () => {
  expect(2 + 2).toBe(5);
});
