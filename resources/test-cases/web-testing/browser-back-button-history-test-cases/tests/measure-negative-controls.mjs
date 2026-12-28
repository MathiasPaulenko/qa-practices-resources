import { chromium } from '@playwright/test';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { outPath, reportComparison } from './evidence-output.mjs';
import { tmpdir } from 'node:os';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const tempRoot = mkdtempSync(join(tmpdir(), 'qap-back-negative-'));

const mutations = [
  {
    id: 'baseline',
    label: 'unmodified fixture',
    mutation: null,
    expectedExitCode: 0,
    expectedFailingTestIds: [],
  },
  {
    id: 'popstate-inversion',
    label: 'popstate guard inverted',
    mutation: {
      file: 'fixture/app.js',
      find: "if (mode === 'broken') return;",
      replace: "if (mode !== 'broken') return;",
      effect: 'correct mode stops rendering popstate while broken mode renders it',
    },
    expectedExitCode: 1,
    expectedFailingTestIds: ['TC-001', 'TC-002', 'TC-006'],
  },
  {
    id: 'login-inversion',
    label: 'login redirect guard inverted',
    mutation: {
      file: 'fixture/server.mjs',
      find: "if (authenticated && mode === 'correct') {",
      replace: "if (authenticated && mode !== 'correct') {",
      effect: 'correct mode exposes the login form again while broken mode redirects away from it',
    },
    expectedExitCode: 1,
    expectedFailingTestIds: ['TC-010', 'TC-011'],
  },
];

function sha256File(path) {
  return createHash('sha256').update(readFileSync(path)).digest('hex');
}

function copyCompanion(destination) {
  cpSync(root, destination, {
    recursive: true,
    filter(source) {
      const rel = relative(root, source).replaceAll('\\', '/');
      return rel !== 'test-results' && !rel.startsWith('test-results/') && rel !== 'evidence/video-tmp' && !rel.startsWith('evidence/video-tmp/');
    },
  });
}

function applyMutation(copyRoot, mutation) {
  const target = join(copyRoot, mutation.file);
  const source = readFileSync(target, 'utf8');
  const occurrences = source.split(mutation.find).length - 1;
  if (occurrences !== 1) {
    throw new Error(`${mutation.file}: expected exactly one mutation target, found ${occurrences}`);
  }
  writeFileSync(target, source.replace(mutation.find, mutation.replace));
}

function collectSpecs(suite, output = []) {
  for (const spec of suite.specs || []) output.push(spec);
  for (const child of suite.suites || []) collectSpecs(child, output);
  return output;
}

function runPlaywright(copyRoot) {
  const cli = join(copyRoot, 'node_modules', 'playwright', 'cli.js');
  if (!existsSync(cli)) throw new Error(`copied Playwright CLI not found: ${cli}`);
  const result = spawnSync(process.execPath, [cli, 'test', '--reporter=json'], {
    cwd: copyRoot,
    env: { ...process.env, CI: '1' },
    encoding: 'utf8',
    maxBuffer: 4 * 1024 * 1024,
    timeout: 45_000,
  });
  if (result.error) throw result.error;
  if (result.status === null) throw new Error('Playwright run did not exit normally');
  let report;
  try {
    report = JSON.parse(result.stdout);
  } catch (error) {
    throw new Error(`Playwright JSON output could not be parsed: ${error.message}; stdout prefix=${result.stdout.slice(0, 200)}`);
  }
  const specs = (report.suites || []).flatMap((suite) => collectSpecs(suite));
  const outcomes = specs.map((spec) => {
    const lastResult = spec.tests?.[0]?.results?.at(-1) || {};
    return {
      title: spec.title,
      testId: spec.title.match(/^TC-\d{3}/)?.[0] || spec.title.slice(0, 12),
      ok: spec.ok === true,
      status: spec.tests?.[0]?.status || lastResult.status || 'unknown',
      durationMs: Math.round(lastResult.duration || 0),
    };
  });
  const failing = outcomes.filter((outcome) => !outcome.ok);
  return {
    command: 'node node_modules/playwright/cli.js test --reporter=json',
    exitCode: result.status,
    total: outcomes.length,
    passed: outcomes.filter((outcome) => outcome.ok).length,
    failed: failing.length,
    durationSeconds: Number(((report.stats?.duration || 0) / 1000).toFixed(3)),
    failingTestIds: failing.map((outcome) => outcome.testId).sort(),
    failingTitles: failing.map((outcome) => outcome.title),
    outcomes,
    stderr: result.stderr.trim() || undefined,
  };
}

function assertRunContract(run) {
  const expectedIds = [...run.expectedFailingTestIds].sort();
  if (run.exitCode !== run.expectedExitCode) {
    throw new Error(`${run.id}: expected exit ${run.expectedExitCode}, got ${run.exitCode}`);
  }
  if (run.total !== 13) throw new Error(`${run.id}: expected 13 measured tests, got ${run.total}`);
  if (JSON.stringify(run.failingTestIds) !== JSON.stringify(expectedIds)) {
    throw new Error(`${run.id}: expected failures ${expectedIds}, got ${run.failingTestIds}`);
  }
  const expectedPassed = 13 - run.expectedFailingTestIds.length;
  const expectedFailed = run.expectedFailingTestIds.length;
  if (run.passed !== expectedPassed || run.failed !== expectedFailed) {
    throw new Error(`${run.id}: expected ${expectedPassed} passed / ${expectedFailed} failed, got ${run.passed}/${run.failed}`);
  }
  if (run.stderr) throw new Error(`${run.id}: unexpected stderr: ${run.stderr.slice(0, 300)}`);
}

function csvCell(value) {
  const text = Array.isArray(value) ? value.join(';') : String(value ?? '');
  return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

async function browserVersion() {
  const browser = await chromium.launch({ headless: true });
  try {
    return browser.version();
  } finally {
    await browser.close();
  }
}

const sourceHashes = {
  'fixture/app.js': sha256File(join(root, 'fixture', 'app.js')),
  'fixture/server.mjs': sha256File(join(root, 'fixture', 'server.mjs')),
  'tests/history-contract.spec.ts': sha256File(join(root, 'tests', 'history-contract.spec.ts')),
};

const runs = [];
try {
  for (const definition of mutations) {
    const copyRoot = join(tempRoot, definition.id);
    copyCompanion(copyRoot);
    if (definition.mutation) applyMutation(copyRoot, definition.mutation);
    const measured = runPlaywright(copyRoot);
    const run = {
      id: definition.id,
      label: definition.label,
      mutation: definition.mutation,
      expectedExitCode: definition.expectedExitCode,
      expectedFailingTestIds: definition.expectedFailingTestIds,
      ...measured,
    };
    assertRunContract(run);
    delete run.expectedFailingTestIds;
    runs.push(run);
    rmSync(copyRoot, { recursive: true, force: true });
  }
} finally {
  rmSync(tempRoot, { recursive: true, force: true });
}

const evidence = {
  evidenceType: 'playwright-negative-control-matrix',
  capturedOn: new Date().toISOString().slice(0, 10),
  methodology: {
    isolation: 'each run executes in a fresh temporary copy of the companion, including node_modules; the working tree is never mutated',
    suite: 'full 13-test Playwright contract suite per run',
    validation: 'artifacts are only written when the baseline passes 13/13 and each inversion fails exactly its expected oracle set',
  },
  environment: {
    node: process.version,
    playwright: JSON.parse(readFileSync(join(root, 'package.json'), 'utf8')).dependencies['@playwright/test'],
    browser: `Chromium ${await browserVersion()}`,
    platform: `${process.platform} ${process.arch}`,
  },
  sourceSha256: sourceHashes,
  runs,
};

writeFileSync(outPath('evidence/negative-control-matrix.json'), `${JSON.stringify(evidence, null, 2)}\n`);

const csvHeader = ['run', 'mutationFile', 'exitCode', 'total', 'passed', 'failed', 'durationSeconds', 'failingTestIds'];
const csvRows = runs.map((run) => [
  run.id,
  run.mutation?.file || 'none',
  run.exitCode,
  run.total,
  run.passed,
  run.failed,
  run.durationSeconds,
  run.failingTestIds,
]);
writeFileSync(
  outPath('evidence/negative-control-matrix.csv'),
  `${[csvHeader.join(','), ...csvRows.map((row) => row.map(csvCell).join(','))].join('\n')}\n`,
);
console.log('wrote evidence/negative-control-matrix.json and evidence/negative-control-matrix.csv');
reportComparison(['evidence/negative-control-matrix.json', 'evidence/negative-control-matrix.csv']);
