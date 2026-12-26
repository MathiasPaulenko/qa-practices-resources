import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const jsonPath = join(root, 'evidence', 'negative-control-matrix.json');
const csvPath = join(root, 'evidence', 'negative-control-matrix.csv');

function fail(message) {
  throw new Error(`negative-control matrix invalid: ${message}`);
}

if (!existsSync(jsonPath)) fail('evidence/negative-control-matrix.json does not exist');
if (!existsSync(csvPath)) fail('evidence/negative-control-matrix.csv does not exist');

const matrix = JSON.parse(readFileSync(jsonPath, 'utf8'));
if (matrix.evidenceType !== 'playwright-negative-control-matrix') fail(`unexpected evidenceType ${matrix.evidenceType}`);
if (!Array.isArray(matrix.runs) || matrix.runs.length !== 3) fail('expected exactly three measured runs');

const byId = new Map(matrix.runs.map((run) => [run.id, run]));
for (const id of ['baseline', 'popstate-inversion', 'login-inversion']) {
  if (!byId.has(id)) fail(`missing run ${id}`);
}

const baseline = byId.get('baseline');
if (baseline.exitCode !== 0 || baseline.passed !== 13 || baseline.failed !== 0) fail('baseline must pass 13/13');
if (baseline.failingTestIds.length !== 0) fail(`baseline unexpectedly fails ${baseline.failingTestIds}`);

const expectations = [
  ['popstate-inversion', ['TC-001', 'TC-002', 'TC-006']],
  ['login-inversion', ['TC-010', 'TC-011']],
];
for (const [id, expectedFailures] of expectations) {
  const run = byId.get(id);
  if (run.exitCode !== 1) fail(`${id} must exit 1, got ${run.exitCode}`);
  const expectedPassed = 13 - expectedFailures.length;
  if (run.total !== 13 || run.passed !== expectedPassed || run.failed !== expectedFailures.length) {
    fail(`${id} must produce ${expectedPassed} passed / ${expectedFailures.length} failed out of 13`);
  }
  if (JSON.stringify(run.failingTestIds) !== JSON.stringify(expectedFailures)) {
    fail(`${id} failing ids drifted: expected ${expectedFailures}, got ${run.failingTestIds}`);
  }
}

const csvLines = readFileSync(csvPath, 'utf8').trim().split(/\r?\n/);
if (csvLines.length !== 4) fail(`CSV must contain a header and three rows, got ${csvLines.length} lines`);
if (!csvLines[0].includes('failingTestIds')) fail('CSV header does not expose failingTestIds');

console.log('negative-control matrix evidence is valid');
