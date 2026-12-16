// Observable hook semantics probe. The event log is the evidence: both runners can exit green
// while executing teardown and afterEach hooks in a different order.
import { appendFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const logPath = resolve(process.cwd(), 'results', 'hook-events.log');
writeFileSync(logPath, '');

function record(event) {
  appendFileSync(logPath, `${event}\n`);
}

afterEach(() => record('outer-afterEach-1'));
afterEach(() => record('outer-afterEach-2'));

describe('hook ordering and teardown probe', () => {
  beforeEach(() => {
    record('inner-beforeEach');
    return () => record('inner-beforeEach-teardown');
  });

  afterEach(() => record('inner-afterEach-1'));
  afterEach(() => record('inner-afterEach-2'));

  test('first test body', () => record('test-one'));
  test('second test body', () => record('test-two'));
});
