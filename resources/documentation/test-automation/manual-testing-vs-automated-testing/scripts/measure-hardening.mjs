import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { platform, release } from 'node:os';
import { performance } from 'node:perf_hooks';
import { chromium } from '@playwright/test';
import {
  EXPECTED_REFERENCE,
  fillAutomated,
  prepareRegistrationPage,
  registrationUrl,
  submitOnce,
} from '../shared/registration.mjs';
import { outPath, reportComparison } from '../shared/evidence-output.mjs';

const viewport = { width: 1280, height: 1000 };
const browser = await chromium.launch({ headless: true });
const chromiumVersion = browser.version();

async function measureNaive() {
  const context = await browser.newContext({ viewport });
  const page = await context.newPage();
  const input = await prepareRegistrationPage(page, { seed: 42, latency: 0, errorRate: 50 });
  const fillStarted = performance.now();
  await fillAutomated(page, input);
  const fillMs = Math.round(performance.now() - fillStarted);
  const submitStarted = performance.now();
  const result = await submitOnce(page);
  const submitMs = Math.round(performance.now() - submitStarted);
  const errorText = (await page.locator('#pf-server-error').count()) > 0 ? await page.locator('#pf-server-error').textContent() : null;
  await context.close();
  return {
    fillMs,
    submitMs,
    totalMs: fillMs + submitMs,
    result,
    errorText: errorText?.replace(/\s+/g, ' ').trim() ?? null,
    wouldPassSuccessAssertion: result.response === 'success' && result.reference === EXPECTED_REFERENCE,
  };
}

async function measureHardened() {
  const context = await browser.newContext({ viewport });
  const page = await context.newPage();
  const input = await prepareRegistrationPage(page, { seed: 42, latency: 0, errorRate: 50 });
  const fillStarted = performance.now();
  await fillAutomated(page, input);
  const fillMs = Math.round(performance.now() - fillStarted);

  const submitStarted = performance.now();
  const attempts = [];
  for (let index = 1; index <= 3; index += 1) {
    const attemptStarted = performance.now();
    const result = await submitOnce(page);
    attempts.push({ ...result, durationMs: Math.round(performance.now() - attemptStarted) });
    if (result.response !== 'server-error') break;
  }
  const submitMs = Math.round(performance.now() - submitStarted);
  await context.close();
  return {
    fillMs,
    submitMs,
    totalMs: fillMs + submitMs,
    attempts,
    finalResponse: attempts.at(-1).response,
    finalReference: attempts.at(-1).reference,
    wouldPassSuccessAssertion: attempts.at(-1).response === 'success' && attempts.at(-1).reference === EXPECTED_REFERENCE,
  };
}

const naive = await measureNaive();
const hardened = await measureHardened();
await browser.close();

if (naive.result.response !== 'server-error') throw new Error(`Expected naive server-error, received ${naive.result.response}`);
if (hardened.attempts.map((attempt) => attempt.response).join(',') !== 'server-error,server-error,success') {
  throw new Error(`Unexpected hardened sequence: ${JSON.stringify(hardened.attempts)}`);
}

const specHash = createHash('sha256').update(readFileSync(new URL('../tests/registration.spec.js', import.meta.url))).digest('hex');
const helperHash = createHash('sha256').update(readFileSync(new URL('../shared/registration.mjs', import.meta.url))).digest('hex');

const evidence = {
  experiment: 'deterministic-server-error-hardening-cost',
  measuredAt: new Date().toISOString(),
  targetUrl: registrationUrl({ seed: 42, latency: 0, errorRate: 50 }),
  seed: 42,
  latencyMs: 0,
  errorRatePercent: 50,
  viewport,
  measurementScope: 'interaction time after Angular hydration and environment preparation; page load, reset and cookie consent are excluded',
  naive,
  hardened,
  extraExecutionMsForHardenedSuccess: hardened.totalMs - naive.totalMs,
  implementationNote: 'The naive path asserts after one submit; the hardened path retries only data-submit-response="server-error" and stops after three attempts. Authoring minutes are deliberately not extrapolated from this controlled exercise.',
  playwrightVersion: JSON.parse(readFileSync(new URL('../node_modules/@playwright/test/package.json', import.meta.url), 'utf8')).version,
  chromiumVersion,
  nodeVersion: process.version,
  os: `${platform()} ${release()}`,
  hashes: {
    'tests/registration.spec.js': `sha256:${specHash}`,
    'shared/registration.mjs': `sha256:${helperHash}`,
  },
};

writeFileSync(outPath('evidence/hardening-measurement.json'), `${JSON.stringify(evidence, null, 2)}\n`);
reportComparison(['evidence/hardening-measurement.json']);
console.log(JSON.stringify({
  naive: { response: naive.result.response, totalMs: naive.totalMs },
  hardened: { sequence: hardened.attempts.map((attempt) => attempt.response), totalMs: hardened.totalMs },
  extraExecutionMsForHardenedSuccess: evidence.extraExecutionMsForHardenedSuccess,
}, null, 2));
