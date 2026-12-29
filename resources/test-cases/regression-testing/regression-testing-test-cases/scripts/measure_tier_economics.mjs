#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const cliPath = path.join(root, 'node_modules', '@playwright/test', 'cli.js');
const writeCanonical = process.argv.includes('--write-canonical');
const laneFlagIndex = process.argv.indexOf('--lane');
const laneFilter = laneFlagIndex >= 0 ? process.argv[laneFlagIndex + 1] : null;
const baseUrl = process.env.BASE_URL ?? 'https://qapractices.com';
const evidenceRevision = '2026-12-29';

const lanes = [
  {
    id: 'pr-smoke',
    label: 'PR smoke lane',
    pipelineStage: 'pull request',
    grep: 'TC-REG-00[123]',
    testIds: ['TC-REG-001', 'TC-REG-002', 'TC-REG-003'],
    riskCovered: 'Revenue surface renders, canonical cart money math is exact, and cart state survives reload.',
  },
  {
    id: 'merge-selective',
    label: 'Merge selective lane',
    pipelineStage: 'merge to main or targeted change-impact run',
    grep: 'TC-REG-00[456]',
    testIds: ['TC-REG-004', 'TC-REG-005', 'TC-REG-006'],
    riskCovered: 'Checkout validation, payment outcomes, stale-cart revalidation and coupon-rule totals remain deterministic.',
  },
  {
    id: 'core-full',
    label: 'Core full lane',
    pipelineStage: 'nightly or release candidate',
    grep: 'TC-REG-00[1-9]',
    testIds: [
      'TC-REG-001', 'TC-REG-002', 'TC-REG-003', 'TC-REG-004', 'TC-REG-005',
      'TC-REG-006', 'TC-REG-007', 'TC-REG-008', 'TC-REG-009',
    ],
    riskCovered: 'All functional e-commerce regression coverage: catalog, cart, checkout, coupons, shipping/tax, orders, cancellation and reorder.',
  },
  {
    id: 'visual-environment',
    label: 'Visual and environment lane',
    pipelineStage: 'targeted visual/config change or nightly specialization',
    grep: 'TC-REG-01[01]',
    testIds: ['TC-REG-010', 'TC-REG-011'],
    riskCovered: 'Visual mutations stay inside the oracle and environment noise is separated from product regressions.',
  },
  {
    id: 'reference-all',
    label: 'Whole reference suite',
    pipelineStage: 'release candidate or weekly suite-health benchmark',
    grep: null,
    testIds: [
      'TC-REG-001', 'TC-REG-002', 'TC-REG-003', 'TC-REG-004', 'TC-REG-005',
      'TC-REG-006', 'TC-REG-007', 'TC-REG-008', 'TC-REG-009', 'TC-REG-010', 'TC-REG-011',
    ],
    riskCovered: 'Every reference implementation check in the companion.',
  },
];

function commandFor(lane) {
  return lane.grep
    ? `npx playwright test --grep "${lane.grep}"`
    : 'npx playwright test';
}

function collectSpecs(suite, acc = []) {
  for (const spec of suite.specs ?? []) acc.push(spec);
  for (const child of suite.suites ?? []) collectSpecs(child, acc);
  return acc;
}

function measureLane(lane) {
  const args = [cliPath, 'test', '--reporter=json'];
  if (lane.grep) args.push('--grep', lane.grep);

  const jsonDir = path.join(root, 'runs', 'tier-economics-json');
  fs.mkdirSync(jsonDir, { recursive: true });
  const jsonOutputPath = path.join(jsonDir, `${lane.id}.json`);
  fs.rmSync(jsonOutputPath, { force: true });

  const started = process.hrtime.bigint();
  const result = spawnSync(process.execPath, args, {
    cwd: root,
    encoding: 'utf8',
    env: {
      ...process.env,
      BASE_URL: baseUrl,
      PLAYWRIGHT_JSON_OUTPUT_FILE: jsonOutputPath,
    },
    maxBuffer: 20 * 1024 * 1024,
  });
  const wallSeconds = Number(process.hrtime.bigint() - started) / 1e9;

  if (result.error) throw result.error;
  if (!fs.existsSync(jsonOutputPath)) {
    throw new Error(`Playwright did not write JSON for ${lane.id}\n${result.stdout.slice(0, 1000)}\n${result.stderr.slice(0, 1000)}`);
  }
  const report = JSON.parse(fs.readFileSync(jsonOutputPath, 'utf8'));

  const specs = (report.suites ?? []).flatMap((suite) => collectSpecs(suite));
  const tests = specs.map((spec) => {
    const test = spec.tests?.[0];
    const lastResult = test?.results?.at(-1);
    const id = spec.title.match(/^TC-REG-\d{3}/)?.[0] ?? spec.title;
    return {
      id,
      title: spec.title,
      file: spec.file,
      status: lastResult?.status ?? 'unknown',
      durationSeconds: Number(((lastResult?.duration ?? 0) / 1000).toFixed(1)),
    };
  }).sort((a, b) => a.id.localeCompare(b.id));

  return {
    id: lane.id,
    label: lane.label,
    pipelineStage: lane.pipelineStage,
    riskCovered: lane.riskCovered,
    command: commandFor(lane),
    grep: lane.grep,
    expectedTests: lane.testIds.length,
    measuredTests: report.stats?.expected ?? tests.length,
    passedTests: tests.filter((test) => test.status === 'passed').length,
    failedTests: report.stats?.unexpected ?? 0,
    flakyTests: report.stats?.flaky ?? 0,
    wallSeconds: Number(wallSeconds.toFixed(1)),
    playwrightReportedSeconds: Number(((report.stats?.duration ?? 0) / 1000).toFixed(1)),
    totalTestSeconds: Number(tests.reduce((sum, test) => sum + test.durationSeconds, 0).toFixed(1)),
    tests,
    exitCode: result.status ?? 1,
  };
}

const selectedLanes = laneFilter ? lanes.filter((lane) => lane.id === laneFilter) : lanes;
if (selectedLanes.length === 0) {
  throw new Error(`Unknown lane "${laneFilter}". Expected one of: ${lanes.map((lane) => lane.id).join(', ')}`);
}

const measuredLanes = selectedLanes.map(measureLane);
const artifact = {
  schemaVersion: 1,
  evidenceRevision,
  methodology: {
    systemUnderTest: baseUrl,
    playwrightVersion: '1.61.1',
    browser: 'chromium',
    workers: 2,
    retries: 0,
    viewport: '1280x720',
    laneMeasurement: 'One canonical run per lane. Wall-clock time includes parallel execution and live-site network latency; use it as a reference implementation measurement, not as a universal CI benchmark.',
    reproducibility: 'Run without --write-canonical to write a fresh report under runs/; canonical evidence is rewritten only as explicit maintenance.',
  },
  lanes: measuredLanes,
};

const outputDir = writeCanonical ? path.join(root, 'evidence') : path.join(root, 'runs');
fs.mkdirSync(outputDir, { recursive: true });
const outputPath = writeCanonical
  ? path.join(outputDir, 'tier-economics.json')
  : path.join(outputDir, `tier-economics-${new Date().toISOString().replaceAll(':', '-').replaceAll('.', '-')}.json`);
fs.writeFileSync(outputPath, `${JSON.stringify(artifact, null, 2)}\n`, 'utf8');

for (const lane of measuredLanes) {
  console.log(`${lane.id}: ${lane.passedTests}/${lane.measuredTests} passed, wall ${lane.wallSeconds}s, command: ${lane.command}`);
}
console.log(`wrote ${path.relative(root, outputPath)}`);

if (measuredLanes.some((lane) => lane.exitCode !== 0 || lane.failedTests > 0)) {
  process.exitCode = 1;
}
