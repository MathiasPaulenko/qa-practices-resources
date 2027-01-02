import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const artifactPath = join(root, 'results', 'behavior-probes.json');

function stripAnsi(value) {
  return value.replace(/\u001B\[[0-?]*[ -/]*[@-~]/g, '');
}

const probes = [
  {
    id: 'jest-typescript-esm-module-mock',
    runner: 'jest',
    claim: 'Jest can mock a TypeScript ESM dependency through jest.unstable_mockModule, but Node still labels VM Modules experimental.',
    args: ['--experimental-vm-modules', 'node_modules/jest/bin/jest.js', '--config', 'jest.typescript.config.cjs', '--runInBand'],
    expectedExitCode: 0,
    evidence: ['ExperimentalWarning: VM Modules is an experimental feature', 'Test Suites: 2 passed, 2 total', 'Tests:       2 passed, 2 total'],
  },
  {
    id: 'vitest-typescript-esm-module-mock',
    runner: 'vitest',
    claim: 'Vitest can transpile TypeScript and mock the same ESM dependency through vi.mock without a Node loader flag.',
    args: ['node_modules/vitest/vitest.mjs', 'run', 'typescript/vitest'],
    expectedExitCode: 0,
    evidence: ['Test Files  2 passed (2)', 'Tests  2 passed (2)'],
  },
  {
    id: 'mocha-typescript-esm-module-mock',
    runner: 'mocha',
    claim: 'Mocha can combine tsx and testdouble for TypeScript ESM module mocking, but the working replacement path is the .ts file and Node prints loader warnings.',
    args: ['--import=tsx', '--loader=testdouble', 'node_modules/mocha/bin/mocha.js', 'typescript/mocha/module-mock.test.ts', 'typescript/mocha/typed-math.test.ts'],
    expectedExitCode: 0,
    evidence: ['ExperimentalWarning: `--experimental-loader` may be removed in the future', 'UnsupportedWarning: `globalPreload` has been removed', '2 passing'],
  },
  {
    id: 'typescript-typecheck',
    runner: 'shared',
    claim: 'Transpiling tests is not typechecking them; tsc --noEmit is a separate gate and passes for these probes.',
    args: ['node_modules/typescript/bin/tsc', '--noEmit'],
    expectedExitCode: 0,
    evidence: [],
  },
  {
    id: 'vitest-typecheck-blind',
    runner: 'vitest',
    claim: 'Vitest executes a module whose type error tsc rejects, because vite-node transpiles without typechecking.',
    args: ['node_modules/vitest/vitest.mjs', 'run', 'typecheck-blind/vitest.test.ts'],
    expectedExitCode: 0,
    evidence: ['Tests  1 passed (1)'],
  },
  {
    id: 'mocha-typecheck-blind',
    runner: 'mocha',
    claim: 'Mocha with tsx executes the same type-erroring module, because tsx strips types without checking them.',
    args: ['--import=tsx', '--loader=testdouble', 'node_modules/mocha/bin/mocha.js', 'typecheck-blind/mocha.test.ts'],
    expectedExitCode: 0,
    evidence: ['1 passing'],
  },
  {
    id: 'jest-typecheck-blind',
    runner: 'jest',
    claim: 'ts-jest 29.4.16 in this pinned setup does not report the TS2322 error either — measured with diagnostics enabled as well — although ts-jest declares typescript >=4.3 <7 peer support; only tsc catches it.',
    args: ['--experimental-vm-modules', 'node_modules/jest/bin/jest.js', '--config', 'jest.typescript.config.cjs', '--runInBand', '--testMatch', '**/typecheck-blind/jest.test.ts'],
    expectedExitCode: 0,
    evidence: ['Tests:       1 passed, 1 total'],
  },
  {
    id: 'tsc-typecheck-gate',
    runner: 'shared',
    claim: 'tsc --noEmit is the only gate that rejects the type-erroring module, exiting non-zero with error TS2322.',
    args: ['node_modules/typescript/bin/tsc', '--noEmit', '-p', 'typecheck-blind/tsconfig.json'],
    expectedExitCode: 2,
    evidence: ['error TS2322'],
  },
];

function runProbe(probe) {
  const result = spawnSync(process.execPath, probe.args, {
    cwd: root,
    encoding: 'utf8',
    env: { ...process.env, CI: 'true', FORCE_COLOR: '0' },
  });
  return {
    exitCode: result.status ?? 1,
    output: stripAnsi(`${result.stdout ?? ''}\n${result.stderr ?? ''}`),
  };
}

function evaluate(probe, result) {
  const missingEvidence = probe.evidence.filter((fragment) => !result.output.includes(fragment));
  return {
    id: probe.id,
    runner: probe.runner,
    claim: probe.claim,
    command: ['node', ...probe.args],
    expectedExitCode: probe.expectedExitCode,
    exitCode: result.exitCode,
    evidenceFragments: probe.evidence,
    missingEvidence,
    passes: result.exitCode === probe.expectedExitCode && missingEvidence.length === 0,
  };
}

function stable(value) {
  return `${JSON.stringify(value, null, 2)}\n`;
}

const results = probes.map((probe) => evaluate(probe, runProbe(probe)));
const artifact = {
  purpose: 'Executable behavior probes for TypeScript, ESM module mocking, loader warnings and typechecking in the greenfield comparison harness',
  artifactPolicy: 'Reference outcomes. npm run verify:behavior reruns the probes and compares exit codes plus evidence fragments without overwriting this file; npm run record:behavior intentionally refreshes it.',
  probes: results,
};

const mode = process.argv[2] ?? '--check';
if (mode === '--write') {
  writeFileSync(artifactPath, stable(artifact));
  console.log('wrote results/behavior-probes.json');
} else {
  if (!existsSync(artifactPath)) {
    throw new Error('results/behavior-probes.json is missing; run npm run record:behavior');
  }
  const reference = JSON.parse(readFileSync(artifactPath, 'utf8'));
  const failures = results.filter((result) => !result.passes);
  const drifted = results.filter((result) => {
    const previous = reference.probes.find((entry) => entry.id === result.id);
    return !previous || previous.exitCode !== result.exitCode || JSON.stringify(previous.evidenceFragments) !== JSON.stringify(result.evidenceFragments);
  });
  for (const result of results) {
    console.log(`${result.id}: ${result.passes ? 'passes' : 'failed'} (exit ${result.exitCode})`);
  }
  if (failures.length > 0 || drifted.length > 0) {
    throw new Error(`behavior probe verification failed or drifted: ${[...failures, ...drifted].map((entry) => entry.id).join(', ')}`);
  }
}
