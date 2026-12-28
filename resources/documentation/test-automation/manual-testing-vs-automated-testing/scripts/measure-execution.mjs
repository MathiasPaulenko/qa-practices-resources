import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { platform, release } from 'node:os';
import { performance } from 'node:perf_hooks';
import { chromium } from '@playwright/test';
import {
  EXPECTED_REFERENCE,
  fillAutomated,
  fillManualPaced,
  prepareRegistrationPage,
  registrationUrl,
  submitOnce,
  summarizeDurations,
} from '../shared/registration.mjs';
import { outPath, reportComparison } from '../shared/evidence-output.mjs';

const viewport = { width: 1280, height: 1000 };
const keyDelayMs = 120;
const browser = await chromium.launch({ headless: true });

async function measureRun(mode) {
  const context = await browser.newContext({ viewport });
  const page = await context.newPage();
  const input = await prepareRegistrationPage(page, { seed: 42, latency: 0, errorRate: 0 });

  const started = performance.now();
  if (mode === 'manual-paced') {
    await fillManualPaced(page, input, { keyDelay: keyDelayMs });
  } else {
    await fillAutomated(page, input);
  }
  const result = await submitOnce(page);
  const durationMs = Math.round(performance.now() - started);

  await context.close();
  return {
    mode,
    durationMs,
    response: result.response,
    reference: result.reference,
    attempts: result.attempts,
    validationErrors: result.validationErrors,
  };
}

const manualWarmup = await measureRun('manual-paced');
const manualRuns = [];
for (let index = 1; index <= 5; index += 1) {
  manualRuns.push({ repetition: index, ...(await measureRun('manual-paced')) });
}

const automatedRuns = [];
for (let index = 1; index <= 10; index += 1) {
  automatedRuns.push({ repetition: index, ...(await measureRun('automated')) });
}

await browser.close();

const invalidRuns = [...manualRuns, ...automatedRuns].filter((run) => run.response !== 'success' || run.reference !== EXPECTED_REFERENCE);
if (invalidRuns.length > 0) {
  throw new Error(`Unexpected non-success runs: ${JSON.stringify(invalidRuns)}`);
}

const specHash = createHash('sha256').update(readFileSync(new URL('../tests/registration.spec.js', import.meta.url))).digest('hex');
const helperHash = createHash('sha256').update(readFileSync(new URL('../shared/registration.mjs', import.meta.url))).digest('hex');

const evidence = {
  experiment: 'stable-registration-execution-cost',
  measuredAt: new Date().toISOString(),
  targetUrl: registrationUrl({ seed: 42, latency: 0, errorRate: 0 }),
  seed: 42,
  latencyMs: 0,
  errorRatePercent: 0,
  viewport,
  measurementScope: 'interaction time after Angular hydration and environment preparation; page load, reset and cookie consent are excluded',
  manualProtocol: 'one unmeasured learning pass followed by five error-free manual-paced repetitions; scripted pacing uses 120 ms per keystroke plus field-selection pauses, so treat it as a repeatable lower-bound reference rather than a human time study',
  manualWarmupDurationMs: manualWarmup.durationMs,
  automatedProtocol: 'ten Chromium repetitions using direct Playwright fill/select/check actions',
  playwrightVersion: JSON.parse(readFileSync(new URL('../node_modules/@playwright/test/package.json', import.meta.url), 'utf8')).version,
  chromiumVersion: browser.version(),
  nodeVersion: process.version,
  os: `${platform()} ${release()}`,
  hashes: {
    'tests/registration.spec.js': `sha256:${specHash}`,
    'shared/registration.mjs': `sha256:${helperHash}`,
  },
  manualPaced: {
    ...summarizeDurations(manualRuns),
    humanErrors: manualRuns.reduce((total, run) => total + run.validationErrors, 0),
    runs: manualRuns,
  },
  automated: {
    ...summarizeDurations(automatedRuns),
    runs: automatedRuns,
  },
};

writeFileSync(outPath('evidence/execution-measurement.json'), `${JSON.stringify(evidence, null, 2)}\n`);
reportComparison(['evidence/execution-measurement.json']);
console.log(JSON.stringify({
  manualMedianMs: evidence.manualPaced.medianMs,
  manualRangeMs: [evidence.manualPaced.minMs, evidence.manualPaced.maxMs],
  automatedMedianMs: evidence.automated.medianMs,
  automatedRangeMs: [evidence.automated.minMs, evidence.automated.maxMs],
}, null, 2));
