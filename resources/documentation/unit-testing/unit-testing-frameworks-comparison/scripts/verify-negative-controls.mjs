import { spawnSync } from 'node:child_process';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');

function stripAnsi(value) {
  return value.replace(/\u001B\[[0-?]*[ -/]*[@-~]/g, '');
}

function run(args) {
  const result = spawnSync(process.execPath, args, {
    cwd: root,
    encoding: 'utf8',
    env: { ...process.env, CI: 'true', FORCE_COLOR: '0' },
  });
  return {
    exitCode: result.status ?? 1,
    output: stripAnsi(`${result.stdout ?? ''}\n${result.stderr ?? ''}`),
  };
}

const controls = [
  {
    runner: 'jest',
    args: ['--experimental-vm-modules', 'node_modules/jest/bin/jest.js', 'negative-control/jest.test.js', '--runInBand'],
    evidence: /Tests:\s+1 failed,\s+1 total/,
  },
  {
    runner: 'vitest',
    args: ['node_modules/vitest/vitest.mjs', 'run', 'negative-control/vitest.test.ts'],
    evidence: /Tests\s+1 failed/,
  },
  {
    runner: 'mocha',
    args: ['node_modules/mocha/bin/mocha.js', 'negative-control/mocha.test.js'],
    evidence: /1 failing/,
  },
];

const failures = [];
for (const control of controls) {
  const result = run(control.args);
  const detected = result.exitCode !== 0 && control.evidence.test(result.output);
  console.log(`${control.runner}: negative control ${detected ? 'failed as expected' : 'did not produce the expected red signal'}`);
  if (!detected) {
    failures.push({ runner: control.runner, exitCode: result.exitCode, output: result.output.slice(-1200) });
  }
}

if (failures.length > 0) {
  console.error(JSON.stringify(failures, null, 2));
  process.exit(1);
}
