// Jest waits for callback-style tests. Vitest treats the first argument as test context,
// so this test can pass before the timer callback ever runs.
import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

describe('done callback probe', () => {
  test('finishes through the done callback', (done) => {
    setTimeout(() => {
      writeFileSync(resolve(process.cwd(), 'results', 'done-callback-ran.txt'), 'callback ran');
      done();
    }, 20);
  });
});
