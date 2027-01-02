import { appendFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { cpus, totalmem } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { spawn } from 'node:child_process';
import { performance } from 'node:perf_hooks';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const generatedRoot = join(root, 'generated', 'watch-feedback');
const resultPath = join(root, 'results', 'watch-feedback.json');
const packageJson = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));

const fileCount = 6;
const testsPerFile = 10;
const totalTests = fileCount * testsPerFile;
const latencyRounds = 5;
const initialTimeoutMs = 90000;
const rerunTimeoutMs = 30000;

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
  const header = {
    jest: "import { test, expect, describe } from '@jest/globals';",
    vitest: "import { test, expect, describe } from 'vitest';",
    mocha: "import { expect } from 'chai';\nimport { describe, it as test } from 'mocha';",
  }[runner];
  const assertion = runner === 'mocha'
    ? (i, j) => `expect(${i} + ${j}).to.equal(${i + j});`
    : (i, j) => `expect(${i} + ${j}).toBe(${i + j});`;
  const cases = Array.from({ length: testsPerFile }, (_, j) => `  test('case ${j}', () => {\n    ${assertion(fileIndex, j)}\n  });`).join('\n');
  return `${header}\n\ndescribe('file ${fileIndex}', () => {\n${cases}\n});\n`;
}

function writeSuite(runner) {
  const dir = join(generatedRoot, runner);
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  for (let i = 0; i < fileCount; i += 1) {
    writeFileSync(join(dir, `case-${i}.test.js`), sourceFor(styleKey(runner), i));
  }
  return dir;
}

function parseVitest(chunk) {
  const filesMatch = /Test Files\s+(?:(\d+) failed, )?(\d+) passed/.exec(chunk) ?? /Test Files\s+(\d+) passed/.exec(chunk);
  const testsMatch = /Tests\s+(?:(\d+) failed.*?)?(\d+) passed/.exec(chunk);
  const failedMatch = /Tests\s+(\d+) failed/.exec(chunk);
  return {
    files: filesMatch ? Number(filesMatch[2] ?? filesMatch[1]) : null,
    tests: testsMatch ? Number(testsMatch[2]) : null,
    failedTests: failedMatch ? Number(failedMatch[1]) : 0,
  };
}

function parseJest(chunk) {
  const suitesLine = /Test Suites:(.*)/.exec(chunk)?.[1] ?? '';
  const testsLine = /Tests:(.*)/.exec(chunk)?.[1] ?? '';
  const suitesPassed = /(\d+) passed/.exec(suitesLine);
  const testsPassed = /(\d+) passed/.exec(testsLine);
  const testsFailed = /(\d+) failed/.exec(testsLine);
  return {
    files: suitesPassed ? Number(suitesPassed[1]) : null,
    tests: testsPassed ? Number(testsPassed[1]) : null,
    failedTests: testsFailed ? Number(testsFailed[1]) : 0,
  };
}

function parseMocha(chunk) {
  const passing = /(\d+) passing/.exec(chunk);
  const failing = /(\d+) failing/.exec(chunk);
  return {
    files: null,
    tests: passing ? Number(passing[1]) : null,
    failedTests: failing ? Number(failing[1]) : 0,
  };
}

const runners = {
  vitest: {
    command: (dir) => ['node_modules/vitest/vitest.mjs', '--watch', dir],
    completion: /Test Files\s+\d+ (passed|failed)/,
    parse: parseVitest,
  },
  jest: {
    command: () => ['--experimental-vm-modules', 'node_modules/jest/bin/jest.js', '--watchAll', 'generated/watch-feedback/jest'],
    completion: /Ran all test suites/,
    parse: parseJest,
  },
  mocha: {
    command: () => ['--loader=testdouble', 'node_modules/mocha/bin/mocha.js', '--watch', 'generated/watch-feedback/mocha/*.test.js'],
    completion: /(\d+) passing/,
    parse: parseMocha,
  },
  mochaParallel: {
    command: () => ['--loader=testdouble', 'node_modules/mocha/bin/mocha.js', '--watch', '--parallel', 'generated/watch-feedback/mochaParallel/*.test.js'],
    completion: /(\d+) passing/,
    parse: parseMocha,
  },
};

function styleKey(runner) {
  return runner === 'mochaParallel' ? 'mocha' : runner;
}

function waitForCompletion(session, timeoutMs) {
  return new Promise((resolvePromise) => {
    const startedOffset = session.offset;
    const timer = setInterval(() => {
      const fresh = session.buffer.slice(startedOffset);
      const match = runners[session.runner].completion.exec(fresh);
      if (match) {
        clearInterval(timer);
        session.offset = session.buffer.length;
        resolvePromise({ timedOut: false, match, latencyMs: Math.round(performance.now() - session.t0), raw: fresh.slice(-4000) });
      } else if (performance.now() - session.t0 > timeoutMs) {
        clearInterval(timer);
        resolvePromise({ timedOut: true, match: null, latencyMs: null, raw: fresh.slice(-400) });
      }
    }, 15);
  });
}

async function measureRunner(runner) {
  const dir = writeSuite(runner).replace(/\\/g, '/');
  const spec = runners[runner];
  const args = spec.command(dir).map((arg) => arg.replace(/\\/g, '/'));
  console.log(`watch measurement: ${runner}`);
  const child = spawn(process.execPath, args, { cwd: root });
  const session = { runner, buffer: '', offset: 0, t0: 0 };
  child.stdout.on('data', (chunk) => { session.buffer += stripAnsi(String(chunk)); });
  child.stderr.on('data', (chunk) => { session.buffer += stripAnsi(String(chunk)); });

  const result = { samplesMs: [], rerunScopes: [], integrity: null, errors: [] };
  try {
    session.t0 = performance.now();
    const initial = await waitForCompletion(session, initialTimeoutMs);
    if (initial.timedOut) {
      result.errors.push('initial run did not complete within timeout');
      return result;
    }
    const initialScope = spec.parse(initial.raw);
    result.initialScope = initialScope;

    for (let round = 0; round < latencyRounds; round += 1) {
      const target = join(generatedRoot, runner, 'case-0.test.js');
      appendFileSync(target, `\n// latency probe round ${round}\n`);
      session.t0 = performance.now();
      const rerun = await waitForCompletion(session, rerunTimeoutMs);
      if (rerun.timedOut) {
        result.errors.push(`latency round ${round + 1} timed out`);
        result.rerunScopes.push({ round: round + 1, timedOut: true });
        continue;
      }
      result.samplesMs.push(rerun.latencyMs);
      result.rerunScopes.push({ round: round + 1, timedOut: false, latencyMs: rerun.latencyMs, ...spec.parse(rerun.raw) });
      console.log(`  round ${round + 1}/${latencyRounds}: ${rerun.latencyMs}ms`);
    }

    const target = join(generatedRoot, runner, 'case-0.test.js');
    const content = readFileSync(target, 'utf8');
    const flipped = styleKey(runner) === 'mocha'
      ? content.replace('expect(0 + 0).to.equal(0);', 'expect(0 + 0).to.equal(999);')
      : content.replace('expect(0 + 0).toBe(0);', 'expect(0 + 0).toBe(999);');
    writeFileSync(target, flipped);
    session.t0 = performance.now();
    const integrity = await waitForCompletion(session, rerunTimeoutMs);
    if (integrity.timedOut) {
      result.integrity = { timedOut: true, rerunDetectedBrokenAssertion: null, observed: null };
    } else {
      const parsed = spec.parse(integrity.raw);
      result.integrity = {
        timedOut: false,
        rerunReportedPassingTests: parsed.tests,
        rerunReportedFailedTests: parsed.failedTests,
        rerunDetectedBrokenAssertion: parsed.failedTests > 0,
        observed: integrity.raw.replace(/\n+/g, ' ').trim().slice(0, 300),
      };
    }
    console.log(`  integrity probe: ${JSON.stringify(result.integrity).slice(0, 160)}`);
  } finally {
    child.kill();
  }

  if (result.samplesMs.length > 0) {
    result.medianLatencyMs = median(result.samplesMs);
  }
  return result;
}

function buildArtifact(results) {
  const cpu = cpus()[0]?.model ?? 'unknown';
  return {
    purpose: 'Reference watch-mode feedback measurements and rerun-integrity probes for the greenfield comparison harness',
    artifactPolicy: 'Reference measurements. npm run measure:watch reruns everything without overwriting this file; npm run record:watch intentionally replaces it after reviewing environment changes.',
    methodology: {
      suite: `${fileCount} generated files x ${testsPerFile} trivial tests per runner (${totalTests} tests).`,
      latency: 'Milliseconds from completing a comment-only append to case-0 until the rerun completion marker appears in the merged stdout/stderr stream. Measured in a non-TTY harness; interactive terminals may differ.',
      integrityProbe: 'After the latency rounds, one assertion in case-0 is flipped to fail. The probe records what the runner reports on the next rerun: a truthful feedback loop must report the failure.',
      commands: {
        vitest: 'vitest --watch (explicit flag; plain vitest falls back to a single run in this non-TTY harness)',
        jest: 'jest --watchAll (removes git working-tree heuristics from the measurement)',
        mocha: "mocha --watch exactly as the setup profile ships it, including the testdouble loader",
        mochaParallel: "mocha --watch --parallel: the same wiring plus the opt-in parallel flag, which re-executes in fresh worker processes",
      parallelTradeoffs: 'Parallel reruns re-execute every file in fresh workers rather than only the changed file, worker startup dominates latency on small suites, and each worker re-emits the --experimental-loader deprecation warning in the terminal.',
      },
      caveat: 'Latency numbers are wall-clock medians on one Windows machine with warm caches. They measure the feedback loop of this harness, not a real application graph.',
      mochaLatencyReading: 'The mocha median latency is not fast feedback: it is the signature of a rerun that executes zero tests. The rerunScopes entries show tests: 0 on completed rounds, and some rounds never produce a completion marker at all.',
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
        testdouble: packageJson.devDependencies.testdouble,
      },
    },
    recordedAt: new Date().toISOString().slice(0, 10),
    results,
  };
}

function checkReference() {
  if (!existsSync(resultPath)) {
    throw new Error('results/watch-feedback.json is missing');
  }
  const artifact = JSON.parse(readFileSync(resultPath, 'utf8'));
  for (const runner of ['jest', 'vitest', 'mocha']) {
    const entry = artifact.results?.[runner];
    if (!entry || !Number.isFinite(entry.medianLatencyMs) || !entry.integrity) {
      throw new Error(`watch feedback artifact is missing ${runner} measurements`);
    }
  }
  const mochaIntegrity = artifact.results.mocha.integrity;
  if (mochaIntegrity.rerunDetectedBrokenAssertion === true) {
    throw new Error('mocha watch now detects the flipped assertion; the recorded broken-feedback outcome is stale and must be re-recorded');
  }
  const parallel = artifact.results.mochaParallel;
  if (!parallel || !Number.isFinite(parallel.medianLatencyMs) || !parallel.integrity) {
    throw new Error('watch feedback artifact is missing the mochaParallel measurements');
  }
  if (parallel.integrity.rerunDetectedBrokenAssertion !== true) {
    throw new Error('mocha --parallel watch no longer reports the flipped assertion; re-record or investigate');
  }
  for (const runner of ['jest', 'vitest']) {
    if (artifact.results[runner].integrity.rerunDetectedBrokenAssertion !== true) {
      throw new Error(`watch feedback artifact no longer documents a truthful ${runner} rerun; re-record or investigate`);
    }
  }
  console.log('watch feedback artifact schema and entries are present');
}

async function main() {
  const mode = process.argv[2] ?? '--print';
  if (mode === '--check') {
    checkReference();
    return;
  }

  const results = {};
  for (const runner of ['vitest', 'jest', 'mocha', 'mochaParallel']) {
    results[runner] = await measureRunner(runner);
  }
  const artifact = buildArtifact(results);

  if (mode === '--record') {
    writeFileSync(resultPath, `${JSON.stringify(artifact, null, 2)}\n`);
    console.log(`recorded ${resultPath}`);
  } else {
    console.log(JSON.stringify(Object.fromEntries(Object.entries(results).map(([runner, value]) => [runner, {
      medianLatencyMs: value.medianLatencyMs,
      integrity: value.integrity,
    }])), null, 2));
  }
  rmSync(generatedRoot, { recursive: true, force: true });
}

main();
