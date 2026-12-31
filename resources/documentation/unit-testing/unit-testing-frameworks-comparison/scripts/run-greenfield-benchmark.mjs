import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { cpus, totalmem } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { performance } from 'node:perf_hooks';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const generatedRoot = join(root, 'generated');
const suiteRoot = join(generatedRoot, 'suite');
const smokeRoot = join(generatedRoot, 'smoke');
const resultPath = join(root, 'results', 'greenfield-benchmark.json');
const packageJson = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));

const fileCount = 50;
const testsPerFile = 10;
const totalTests = fileCount * testsPerFile;
const fullSuiteRounds = 5;
const targetedRounds = 5;
const smokeRounds = 5;

function stripAnsi(value) {
  return value.replace(/\u001B\[[0-?]*[ -/]*[@-~]/g, '');
}

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0
    ? Math.round((sorted[middle - 1] + sorted[middle]) / 2)
    : sorted[middle];
}

function sourceFor(runner, fileIndex) {
  const cases = [];
  for (let caseIndex = 0; caseIndex < testsPerFile; caseIndex += 1) {
    const expected = fileIndex * 3 + caseIndex;
    if (caseIndex >= testsPerFile - 2) {
      cases.push(`  testCase('async case ${caseIndex}', async () => {\n    const actual = await Promise.resolve().then(() => compute(${fileIndex}, ${caseIndex}));\n    assertion(actual, ${expected});\n  });`);
    } else {
      cases.push(`  testCase('sync case ${caseIndex}', () => {\n    assertion(compute(${fileIndex}, ${caseIndex}), ${expected});\n  });`);
    }
  }

  if (runner === 'jest') {
    return `import { test as testCase, expect, describe } from '@jest/globals';\n\nfunction compute(left, right) {\n  return left * 3 + right;\n}\n\nfunction assertion(actual, expected) {\n  expect(actual).toBe(expected);\n}\n\ndescribe('generated jest file ${fileIndex}', () => {\n${cases.join('\n')}\n});\n`;
  }
  if (runner === 'vitest') {
    return `import { test as testCase, expect, describe } from 'vitest';\n\nfunction compute(left, right) {\n  return left * 3 + right;\n}\n\nfunction assertion(actual, expected) {\n  expect(actual).toBe(expected);\n}\n\ndescribe('generated vitest file ${fileIndex}', () => {\n${cases.join('\n')}\n});\n`;
  }
  return `import { expect } from 'chai';\nimport { describe, it as testCase } from 'mocha';\n\nfunction compute(left, right) {\n  return left * 3 + right;\n}\n\nfunction assertion(actual, expected) {\n  expect(actual).to.equal(expected);\n}\n\ndescribe('generated mocha file ${fileIndex}', () => {\n${cases.join('\n')}\n});\n`;
}

function smokeSource(runner) {
  if (runner === 'jest') {
    return `import { test, expect } from '@jest/globals';\n\ntest('single smoke test', () => {\n  expect(2 + 2).toBe(4);\n});\n`;
  }
  if (runner === 'vitest') {
    return `import { test, expect } from 'vitest';\n\ntest('single smoke test', () => {\n  expect(2 + 2).toBe(4);\n});\n`;
  }
  return `import { expect } from 'chai';\nimport { describe, it } from 'mocha';\n\ndescribe('single smoke test', () => {\n  it('passes', () => {\n    expect(2 + 2).to.equal(4);\n  });\n});\n`;
}

function writeGeneratedSuite() {
  rmSync(generatedRoot, { recursive: true, force: true });
  for (const runner of ['jest', 'vitest', 'mocha']) {
    const runnerDir = join(suiteRoot, runner);
    mkdirSync(runnerDir, { recursive: true });
    mkdirSync(smokeRoot, { recursive: true });
    for (let fileIndex = 0; fileIndex < fileCount; fileIndex += 1) {
      writeFileSync(join(runnerDir, `case-${String(fileIndex).padStart(2, '0')}.test.js`), sourceFor(runner, fileIndex));
    }
    writeFileSync(join(smokeRoot, `${runner}.test.js`), smokeSource(runner));
  }
}

function filesFor(kind, runner) {
  if (kind === 'smoke') {
    return [join('generated', 'smoke', `${runner}.test.js`)];
  }
  const dir = join(suiteRoot, runner);
  const suiteFiles = readdirSync(dir)
    .filter((file) => file.endsWith('.test.js'))
    .sort()
    .map((file) => join('generated', 'suite', runner, file));
  return kind === 'targeted' ? suiteFiles.slice(0, 1) : suiteFiles;
}

function argsFor(runner, files) {
  if (runner === 'jest') {
    return ['--experimental-vm-modules', 'node_modules/jest/bin/jest.js', ...files];
  }
  if (runner === 'vitest') {
    return ['node_modules/vitest/vitest.mjs', 'run', ...files];
  }
  return ['node_modules/mocha/bin/mocha.js', ...files];
}

function runRunner(runner, files) {
  const started = performance.now();
  const result = spawnSync(process.execPath, argsFor(runner, files), {
    cwd: root,
    encoding: 'utf8',
    env: { ...process.env, CI: 'true', FORCE_COLOR: '0' },
  });
  return {
    exitCode: result.status ?? 1,
    wallMs: Math.round(performance.now() - started),
    output: stripAnsi(`${result.stdout ?? ''}\n${result.stderr ?? ''}`),
  };
}

function parseOutput(runner, output) {
  if (runner === 'jest') {
    const tests = output.match(/Tests:\s+(\d+) passed,\s+(\d+) total/);
    return { passed: tests ? Number(tests[1]) : null, total: tests ? Number(tests[2]) : null };
  }
  if (runner === 'vitest') {
    const tests = output.match(/Tests\s+(\d+) passed \((\d+)\)/);
    return { passed: tests ? Number(tests[1]) : null, total: tests ? Number(tests[2]) : null };
  }
  const passing = output.match(/(\d+) passing/);
  return passing
    ? { passed: Number(passing[1]), total: Number(passing[1]) }
    : { passed: null, total: null };
}

function measureSet(kind, rounds, expectedTests) {
  const runners = ['jest', 'vitest', 'mocha'];
  const measurements = Object.fromEntries(runners.map((runner) => [runner, { samplesMs: [], passed: null, total: null, exitCode: null }]));

  for (let round = 0; round < rounds; round += 1) {
    for (const runner of runners) {
      const result = runRunner(runner, filesFor(kind, runner));
      const parsed = parseOutput(runner, result.output);
      measurements[runner].samplesMs.push(result.wallMs);
      measurements[runner].passed = parsed.passed;
      measurements[runner].total = parsed.total;
      measurements[runner].exitCode = result.exitCode;
      console.log(`${kind} round ${round + 1}/${rounds} ${runner}: ${parsed.passed}/${parsed.total} in ${result.wallMs}ms`);
      if (result.exitCode !== 0 || parsed.passed !== expectedTests || parsed.total !== expectedTests) {
        throw new Error(`${runner} ${kind} run failed validation. Output tail:\n${result.output.slice(-1600)}`);
      }
    }
  }

  for (const runner of runners) {
    measurements[runner].medianMs = median(measurements[runner].samplesMs);
  }
  return measurements;
}

function buildArtifact(results) {
  const cpu = cpus()[0]?.model ?? 'unknown';
  return {
    purpose: 'Reference measurements for the greenfield Jest, Vitest and Mocha comparison harness',
    artifactPolicy: 'Reference output. npm run measure regenerates fresh numbers without overwriting this file; npm run record:benchmark intentionally replaces it after reviewing environment changes.',
    methodology: {
      suite: {
        generatedFilesPerRunner: fileCount,
        testsPerFile,
        totalTests,
        asynchronousTestsPerFile: 2,
      },
      measurement: 'wall-clock milliseconds per process invocation; medians over alternating rounds. This is not watch-mode HMR latency.',
      rounds: {
        smokeProcess: smokeRounds,
        fullSuiteWarmupsPerRunner: 1,
        fullSuiteMeasured: fullSuiteRounds,
        targetedFileAfterWarmup: targetedRounds,
      },
    },
    environment: {
      node: process.version,
      platform: process.platform,
      arch: process.arch,
      cpu,
      logicalCpus: cpus().length,
      totalMemoryGb: Math.round((totalmem() / 1024 ** 3) * 10) / 10,
      versions: {
        jest: packageJson.devDependencies.jest,
        vitest: packageJson.devDependencies.vitest,
        mocha: packageJson.devDependencies.mocha,
        chai: packageJson.devDependencies.chai,
        testdouble: packageJson.devDependencies.testdouble,
        vite: packageJson.devDependencies.vite,
      },
    
    },
    recordedAt: new Date().toISOString().slice(0, 10),
    results,
  };
}

function checkReference() {
  if (!existsSync(resultPath)) {
    throw new Error('results/greenfield-benchmark.json is missing');
  }
  const artifact = JSON.parse(readFileSync(resultPath, 'utf8'));
  const runners = ['jest', 'vitest', 'mocha'];
  for (const section of ['smokeProcess', 'fullSuite', 'targetedFile']) {
    for (const runner of runners) {
      const entry = artifact.results?.[section]?.[runner];
      if (!entry || !Number.isFinite(entry.medianMs)) {
        throw new Error(`benchmark artifact is missing ${section}.${runner}.medianMs`);
      }
    }
  }
  console.log('benchmark artifact schema and runner entries are present');
}

function main() {
  const mode = process.argv[2] ?? '--print';
  if (mode === '--check') {
    checkReference();
    return;
  }

  writeGeneratedSuite();
  try {
    console.log('measuring one-test process invocation');
    const smokeProcess = measureSet('smoke', smokeRounds, 1);

    console.log('warming full suites once per runner');
    for (const runner of ['jest', 'vitest', 'mocha']) {
      const warm = runRunner(runner, filesFor('suite', runner));
      const parsed = parseOutput(runner, warm.output);
      console.log(`warm-up ${runner}: ${parsed.passed}/${parsed.total} in ${warm.wallMs}ms`);
      if (warm.exitCode !== 0 || parsed.passed !== totalTests) {
        throw new Error(`${runner} warm-up failed. Output tail:\n${warm.output.slice(-1600)}`);
      }
    }

    console.log('measuring full generated suites');
    const fullSuite = measureSet('suite', fullSuiteRounds, totalTests);

    console.log('measuring one targeted file after warm-up');
    const targeted = measureSet('targeted', targetedRounds, testsPerFile);
    const targetedFile = Object.fromEntries(['jest', 'vitest', 'mocha'].map((runner) => [runner, targeted[runner]]));

    const artifact = buildArtifact({
      smokeProcess,
      fullSuite,
      targetedFile,
    });

    if (mode === '--record') {
      writeFileSync(resultPath, `${JSON.stringify(artifact, null, 2)}\n`);
      console.log(`recorded ${resultPath}`);
    } else {
      console.log(JSON.stringify({
        smokeMedianMs: Object.fromEntries(Object.entries(smokeProcess).map(([runner, value]) => [runner, value.medianMs])),
        fullSuiteMedianMs: Object.fromEntries(Object.entries(fullSuite).map(([runner, value]) => [runner, value.medianMs])),
        targetedFileMedianMs: Object.fromEntries(Object.entries(targetedFile).map(([runner, value]) => [runner, value.medianMs])),
      }, null, 2));
    }
  } finally {
    rmSync(generatedRoot, { recursive: true, force: true });
  }
}

main();
