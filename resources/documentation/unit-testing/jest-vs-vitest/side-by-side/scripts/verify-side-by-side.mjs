import { existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { performance } from 'node:perf_hooks';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const resultsDir = join(root, 'results');
const suiteReferencePath = join(resultsDir, 'side-by-side-results.json');
const probesReferencePath = join(resultsDir, 'migration-probes.json');
const suiteReference = JSON.parse(readFileSync(suiteReferencePath, 'utf8'));
const probesReference = existsSync(probesReferencePath)
  ? JSON.parse(readFileSync(probesReferencePath, 'utf8'))
  : { migrationProbes: [] };
const packageJson = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));

const jestBin = join(root, 'node_modules', 'jest-cli', 'bin', 'jest.js');
const vitestBin = join(root, 'node_modules', 'vitest', 'vitest.mjs');

function stripAnsi(value) {
  return value.replace(/\u001B\[[0-?]*[ -/]*[@-~]/g, '');
}

function run(bin, args) {
  const started = performance.now();
  const result = spawnSync(process.execPath, [bin, ...args], {
    cwd: root,
    encoding: 'utf8',
    env: { ...process.env, CI: 'true' },
  });
  return {
    exitCode: result.status ?? 1,
    wallMs: Math.round(performance.now() - started),
    output: stripAnsi(`${result.stdout ?? ''}\n${result.stderr ?? ''}`),
  };
}

function runCommand(command) {
  const args = [...command.slice(1)];
  args[0] = join(root, args[0]);
  const started = performance.now();
  const result = spawnSync(process.execPath, args, {
    cwd: root,
    encoding: 'utf8',
    env: { ...process.env, CI: 'true' },
  });
  return {
    exitCode: result.status ?? 1,
    wallMs: Math.round(performance.now() - started),
    output: stripAnsi(`${result.stdout ?? ''}\n${result.stderr ?? ''}`),
  };
}

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0
    ? Math.round((sorted[middle - 1] + sorted[middle]) / 2)
    : sorted[middle];
}

function parseJest(output) {
  const suites = output.match(/Test Suites:\s+(\d+) passed,\s+(\d+) total/);
  const tests = output.match(/Tests:\s+(\d+) passed,\s+(\d+) total/);
  return {
    testFilesPassed: suites ? Number(suites[1]) : null,
    testFilesTotal: suites ? Number(suites[2]) : null,
    testsPassed: tests ? Number(tests[1]) : null,
    testsTotal: tests ? Number(tests[2]) : null,
  };
}

function parseVitest(output) {
  const files = output.match(/Test Files\s+(\d+) passed \((\d+)\)/);
  const tests = output.match(/Tests\s+(\d+) passed \((\d+)\)/);
  return {
    testFilesPassed: files ? Number(files[1]) : null,
    testFilesTotal: files ? Number(files[2]) : null,
    testsPassed: tests ? Number(tests[1]) : null,
    testsTotal: tests ? Number(tests[2]) : null,
  };
}

function formatSuiteResult(runner, result) {
  const parsed = runner === 'jest' ? parseJest(result.output) : parseVitest(result.output);
  if (parsed.testsPassed === null || parsed.testsTotal === null) {
    return `test count unavailable in ${result.wallMs}ms`;
  }
  return `${parsed.testsPassed}/${parsed.testsTotal} tests passed in ${result.wallMs}ms`;
}

function measureMainSuite() {
  const samples = { jest: [], vitest: [] };
  const parsed = {};

  // Warm both runners twice, then alternate rounds so filesystem cache effects are shared.
  for (let warmup = 0; warmup < 2; warmup += 1) {
    for (const runner of ['jest', 'vitest']) {
      const result = runRunner(runner, mainArgs(runner));
      console.log(`warm-up ${warmup + 1}/2 ${runner}: ${formatSuiteResult(runner, result)}`);
    }
  }

  for (let round = 0; round < 5; round += 1) {
    for (const runner of ['jest', 'vitest']) {
      const result = runRunner(runner, mainArgs(runner));
      samples[runner].push(result.wallMs);
      parsed[runner] = {
        exitCode: result.exitCode,
        ...(runner === 'jest' ? parseJest(result.output) : parseVitest(result.output)),
      };
      console.log(`round ${round + 1}/5 ${runner}: ${formatSuiteResult(runner, result)}`);
    }
  }

  return {
    rounds: 5,
    measurement: 'wall-clock milliseconds per process invocation after two warm-up runs',
    jest: {
      ...parsed.jest,
      samplesMs: samples.jest,
      medianWallMs: median(samples.jest),
    },
    vitest: {
      ...parsed.vitest,
      samplesMs: samples.vitest,
      medianWallMs: median(samples.vitest),
    },
  };
}

function mainArgs(runner) {
  return runner === 'jest' ? ['--runInBand'] : ['run'];
}

function runRunner(runner, args) {
  return run(runner === 'jest' ? jestBin : vitestBin, args);
}

function commandFor(runner, file, vitestConfig = 'vitest.probes.config.ts') {
  if (runner === 'jest') {
    return [
      'node',
      'node_modules/jest-cli/bin/jest.js',
      '--config',
      'jest.probes.config.cjs',
      '--runInBand',
      file,
    ];
  }
  return [
    'node',
    'node_modules/vitest/vitest.mjs',
    'run',
    '--config',
    vitestConfig,
    file,
  ];
}

const probeDefinitions = [
  {
    id: 'mock-reset-semantics',
    observation: 'Jest mockReset discards the implementation; Vitest restores the original implementation',
    runs: [
      { key: 'jest', runner: 'jest', file: 'migration-probes/mock-reset.test.js' },
      {
        key: 'vitest',
        runner: 'vitest',
        file: 'migration-probes/mock-reset.test.js',
        messageIncludes: ["AssertionError: expected 'original' to be undefined"],
      },
    ],
  },
  {
    id: 'globals-default',
    observation: 'Jest injects test globals; Vitest only does that when globals is enabled',
    runs: [
      { key: 'jest', runner: 'jest', file: 'migration-probes/globals.test.js' },
      {
        key: 'vitestDefaultConfig',
        runner: 'vitest',
        file: 'migration-probes/globals.test.js',
        vitestConfig: 'vitest.no-globals.config.ts',
        messageIncludes: ['ReferenceError: describe is not defined'],
      },
      { key: 'vitestWithGlobalsTrue', runner: 'vitest', file: 'migration-probes/globals.test.js' },
    ],
  },
  {
    id: 'done-callback-timing',
    observation: 'Jest waits for the callback; Vitest can finish before the timer callback executes',
    runs: [
      { key: 'jest', runner: 'jest', file: 'migration-probes/done-callback.test.js', sideEffect: 'done-callback' },
      { key: 'vitest', runner: 'vitest', file: 'migration-probes/done-callback.test.js', sideEffect: 'done-callback' },
    ],
  },
  {
    id: 'clear-mocks-history',
    observation: 'Vitest 5 clears mock call history before every test by default; Jest keeps it unless clearMocks is enabled',
    runs: [
      { key: 'jest', runner: 'jest', file: 'migration-probes/clear-mocks-history.test.js' },
      {
        key: 'vitestDefaultConfig',
        runner: 'vitest',
        file: 'migration-probes/clear-mocks-history.test.js',
        messageIncludes: ['AssertionError: expected "vi.fn()" to be called 2 times, but got 1 times'],
      },
      {
        key: 'vitestClearMocksFalse',
        runner: 'vitest',
        file: 'migration-probes/clear-mocks-history.test.js',
        vitestConfig: 'vitest.no-clear-mocks.config.ts',
      },
    ],
  },
  {
    id: 'clear-mocks-false-green',
    observation: 'Clearing setup history can make a negative assertion pass even though the mock was called',
    runs: [
      {
        key: 'jest',
        runner: 'jest',
        file: 'migration-probes/clear-mocks-false-green.test.js',
        messageIncludes: ['Received number of calls: 1'],
      },
      { key: 'vitestDefaultConfig', runner: 'vitest', file: 'migration-probes/clear-mocks-false-green.test.js' },
      {
        key: 'vitestClearMocksFalse',
        runner: 'vitest',
        file: 'migration-probes/clear-mocks-false-green.test.js',
        vitestConfig: 'vitest.no-clear-mocks.config.ts',
        messageIncludes: ['AssertionError: expected "vi.fn()" to not be called at all, but actually been called 1 times'],
      },
    ],
  },
  {
    id: 'mock-state-persistence',
    observation: 'Jest recreates the mock.mock state object on mockClear; Vitest keeps the same object reference alive',
    runs: [
      { key: 'jest', runner: 'jest', file: 'migration-probes/mock-state-persistence.test.js' },
      { key: 'vitest', runner: 'vitest', file: 'migration-probes/mock-state-persistence.test.js' },
    ],
  },
  {
    id: 'module-factory-shape',
    observation: 'Jest treats the factory return value as the default export; Vitest expects an object with explicit exports',
    runs: [
      { key: 'jest', runner: 'jest', file: 'migration-probes/module-factory.jest.test.js' },
      {
        key: 'vitestJestShape',
        runner: 'vitest',
        file: 'migration-probes/module-factory.vitest.test.js',
        messageIncludes: ['[vitest] vi.mock("./fixtures/greeting.js", factory?: () => unknown) is not returning an object. Did you mean to return an object with a "default" key?'],
      },
      { key: 'vitestCorrectShape', runner: 'vitest', file: 'migration-probes/module-factory-fixed.vitest.test.js' },
    ],
  },
  {
    id: 'hoisting-and-factory-variables',
    observation: 'Both runners hoist module mock factories; Vitest 5 is stricter about nested calls and offers vi.hoisted for safe initialization',
    runs: [
      {
        key: 'jestUnsafeVariable',
        runner: 'jest',
        file: 'migration-probes/hoisting.jest.test.js',
        messageIncludes: ["ReferenceError: Cannot access 'mockFetchUser' before initialization"],
      },
      {
        key: 'vitestUnsafeVariable',
        runner: 'vitest',
        file: 'migration-probes/hoisting.vitest.test.js',
        messageIncludes: [
          'There was an error when mocking a module',
          "ReferenceError: Cannot access 'mockFetchUser' before initialization",
        ],
      },
      {
        key: 'jestNestedMock',
        runner: 'jest',
        file: 'migration-probes/hoisting-block.jest.test.js',
        messageIncludes: ['Expected: "mocked user"', 'Received: "real user"'],
      },
      {
        key: 'vitestNestedMock',
        runner: 'vitest',
        file: 'migration-probes/hoisting-block.vitest.test.js',
        messageIncludes: [
          "was defined outside of the module's top level scope",
          'Move it to the top level to reflect its actual execution order.',
        ],
      },
      { key: 'jestSafeLazyClosure', runner: 'jest', file: 'migration-probes/hoisting-fixed.jest.test.js' },
      { key: 'vitestSafeViHoisted', runner: 'vitest', file: 'migration-probes/hoisting-fixed.vitest.test.js' },
    ],
  },
  {
    id: 'hook-order-and-teardown',
    observation: 'Jest runs afterEach hooks as a list and ignores beforeEach teardown returns; Vitest runs hooks as a stack and executes returned teardown functions',
    runs: [
      { key: 'jest', runner: 'jest', file: 'migration-probes/hooks.test.js', sideEffect: 'hook-events' },
      { key: 'vitest', runner: 'vitest', file: 'migration-probes/hooks.test.js', sideEffect: 'hook-events' },
    ],
  },
];

function outputExcerpt(output) {
  const rootVariants = [root, root.replace(/\\/g, '/')];
  return output
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0)
    .filter((line) => !line.startsWith('Start at'))
    .filter((line) => !line.startsWith('Duration'))
    .filter((line) => !line.startsWith('Time:'))
    .map((line) => {
      let normalized = line;
      for (const rootVariant of rootVariants) {
        normalized = normalized.split(rootVariant).join('<root>');
      }
      return normalized.replace(/\b\d+ms\b/g, '<ms>');
    })
    .slice(0, 12);
}

function executeProbeRun(runDefinition) {
  const markerPath = join(resultsDir, 'done-callback-ran.txt');
  const hookLogPath = join(resultsDir, 'hook-events.log');

  if (runDefinition.sideEffect === 'done-callback') {
    rmSync(markerPath, { force: true });
  }
  if (runDefinition.sideEffect === 'hook-events') {
    rmSync(hookLogPath, { force: true });
  }

  const command = commandFor(runDefinition.runner, runDefinition.file, runDefinition.vitestConfig);
  const result = runCommand(command);
  const actual = {
    runner: runDefinition.runner,
    command,
    exitCode: result.exitCode,
    outcome: result.exitCode === 0 ? 'pass' : 'fail',
    messageIncludes: runDefinition.messageIncludes ?? [],
    outputExcerpt: outputExcerpt(result.output),
    output: result.output,
  };

  if (runDefinition.sideEffect === 'done-callback') {
    actual.callbackRan = existsSync(markerPath);
    rmSync(markerPath, { force: true });
  }
  if (runDefinition.sideEffect === 'hook-events') {
    actual.events = existsSync(hookLogPath)
      ? readFileSync(hookLogPath, 'utf8').split(/\r?\n/).filter(Boolean)
      : [];
    rmSync(hookLogPath, { force: true });
  }

  return actual;
}

function verifyProbes() {
  return probeDefinitions.map((definition) => {
    const runs = {};
    for (const runDefinition of definition.runs) {
      const actual = executeProbeRun(runDefinition);
      runs[runDefinition.key] = actual;
      console.log(`probe ${definition.id}/${runDefinition.key}: ${actual.outcome} exit=${actual.exitCode}`);
    }

    return {
      id: definition.id,
      files: [...new Set(definition.runs.map((runDefinition) => runDefinition.file))],
      observation: definition.observation,
      runs,
    };
  });
}

function compareSuiteRunner(mismatches, runner, actual, expected) {
  for (const key of ['exitCode', 'testFilesPassed', 'testFilesTotal', 'testsPassed', 'testsTotal']) {
    if (actual[key] !== expected[key]) {
      mismatches.push(`suite.${runner}.${key}: expected ${expected[key]}, got ${actual[key]}`);
    }
  }
}

function compareProbeRun(mismatches, probeId, key, actual, expected) {
  if (!actual || !expected) {
    mismatches.push(`${probeId}.${key}: missing probe result`);
    return;
  }

  if (JSON.stringify(actual.command) !== JSON.stringify(expected.command)) {
    mismatches.push(`${probeId}.${key}.command: expected ${JSON.stringify(expected.command)}, got ${JSON.stringify(actual.command)}`);
  }

  for (const field of ['exitCode', 'outcome', 'callbackRan']) {
    if (expected[field] !== undefined && actual[field] !== expected[field]) {
      mismatches.push(`${probeId}.${key}.${field}: expected ${expected[field]}, got ${actual[field]}`);
    }
  }

  if (expected.events !== undefined && JSON.stringify(actual.events) !== JSON.stringify(expected.events)) {
    mismatches.push(`${probeId}.${key}.events: expected ${JSON.stringify(expected.events)}, got ${JSON.stringify(actual.events)}`);
  }

  for (const message of expected.messageIncludes ?? []) {
    if (!actual.output.includes(message)) {
      mismatches.push(`${probeId}.${key}.output: expected output to include ${JSON.stringify(message)}`);
    }
  }
}

function compareProbes(mismatches, actualProbes, expectedProbes) {
  for (const actualProbe of actualProbes) {
    const expectedProbe = expectedProbes.find((probe) => probe.id === actualProbe.id);
    if (!expectedProbe) {
      mismatches.push(`${actualProbe.id}: missing reference probe`);
      continue;
    }

    for (const [key, actualRun] of Object.entries(actualProbe.runs)) {
      compareProbeRun(mismatches, actualProbe.id, key, actualRun, expectedProbe.runs?.[key]);
    }
    for (const key of Object.keys(expectedProbe.runs ?? {})) {
      if (!actualProbe.runs[key]) {
        mismatches.push(`${actualProbe.id}.${key}: reference run missing from actual execution`);
      }
    }
  }

  for (const expectedProbe of expectedProbes) {
    if (!actualProbes.some((probe) => probe.id === expectedProbe.id)) {
      mismatches.push(`${expectedProbe.id}: reference probe missing from actual execution`);
    }
  }
}

function stripRuntimeOutput(probes) {
  return probes.map((probe) => ({
    ...probe,
    runs: Object.fromEntries(
      Object.entries(probe.runs).map(([key, runResult]) => {
        const { output, ...serializable } = runResult;
        return [key, serializable];
      }),
    ),
  }));
}

function environment() {
  return {
    node: process.version,
    platform: process.platform,
    arch: process.arch,
    jest: packageJson.devDependencies.jest,
    vitest: packageJson.devDependencies.vitest,
    vite: packageJson.devDependencies.vite,
  };
}

function createSuiteReport(suite) {
  return {
    purpose: 'Recorded reference output for the Jest vs Vitest side-by-side comparison',
    environment: environment(),
    suite,
    migrationProbesArtifact: 'results/migration-probes.json',
    recordedAt: new Date().toISOString().slice(0, 10),
    artifactPolicy: 'Reference output for normal verification; record:reference regenerates it intentionally after reviewing environment changes.',
  };
}

function createProbesReport(probes) {
  return {
    purpose: 'Expected observable outcomes for the Jest to Vitest migration probes',
    environment: environment(),
    migrationProbes: stripRuntimeOutput(probes),
    recordedAt: new Date().toISOString().slice(0, 10),
    artifactPolicy: 'Expected outcomes are verified on every npm run verify. outputExcerpt is provenance from the reference run and is not byte-compared across machines.',
  };
}

console.log(`side-by-side verification: jest ${packageJson.devDependencies.jest} vs vitest ${packageJson.devDependencies.vitest} on ${process.version}/${process.platform}/${process.arch}`);

const suite = measureMainSuite();
const probes = verifyProbes();
const recordingReference = process.argv.includes('--record');

const mismatches = [];

if (!recordingReference) {
  compareSuiteRunner(mismatches, 'jest', suite.jest, suiteReference.suite.jest);
  compareSuiteRunner(mismatches, 'vitest', suite.vitest, suiteReference.suite.vitest);
  compareProbes(mismatches, probes, probesReference.migrationProbes);
}

let referenceWritten = false;
if (recordingReference) {
  writeFileSync(suiteReferencePath, `${JSON.stringify(createSuiteReport(suite), null, 2)}\n`);
  writeFileSync(probesReferencePath, `${JSON.stringify(createProbesReport(probes), null, 2)}\n`);
  referenceWritten = true;
}

console.log(`jest: ${suite.jest.testsPassed}/${suite.jest.testsTotal} tests passed, median ${suite.jest.medianWallMs}ms (reference ${suiteReference.suite.jest.medianWallMs}ms)`);
console.log(`vitest: ${suite.vitest.testsPassed}/${suite.vitest.testsTotal} tests passed, median ${suite.vitest.medianWallMs}ms (reference ${suiteReference.suite.vitest.medianWallMs}ms)`);
console.log(`reference artifacts: results/side-by-side-results.json and results/migration-probes.json (${referenceWritten ? 'rewritten' : 'not rewritten'})`);

if (process.version !== suiteReference.environment.node || process.platform !== suiteReference.environment.platform || process.arch !== suiteReference.environment.arch) {
  console.warn(`warning: current environment ${process.version}/${process.platform}/${process.arch} differs from reference ${suiteReference.environment.node}/${suiteReference.environment.platform}/${suiteReference.environment.arch}; timings are not comparable`);
}

if (!recordingReference && mismatches.length > 0) {
  console.error('deterministic verification failed:');
  for (const mismatch of mismatches) {
    console.error(`- ${mismatch}`);
  }
  process.exitCode = 1;
} else if (recordingReference) {
  console.log('reference recording complete: review the diff before committing it');
} else {
  console.log('verification result: deterministic outcomes match reference');
}
