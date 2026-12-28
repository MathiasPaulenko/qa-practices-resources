import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { platform, release } from 'node:os';
import { execFileSync } from 'node:child_process';
import { chromium } from '@playwright/test';
import {
  EXPECTED_REFERENCE,
  fillAutomated,
  prepareRegistrationPage,
  registrationUrl,
  submitOnce,
} from '../shared/registration.mjs';
import { outPath, reportComparison } from '../shared/evidence-output.mjs';

const viewport = { width: 1280, height: 1400 };
const browser = await chromium.launch({ headless: true });
const chromiumVersion = browser.version();
const context = await browser.newContext({ viewport });
const page = await context.newPage();
const input = await prepareRegistrationPage(page, { seed: 42, latency: 0, errorRate: 0, problem: 'layout-broken' });
await fillAutomated(page, input);
const result = await submitOnce(page);

if (result.response !== 'success' || result.reference !== EXPECTED_REFERENCE) {
  throw new Error(`Expected layout-broken functional success, received ${JSON.stringify(result)}`);
}

const problemClass = await page.locator('.problem-layout-broken').count();
const horizontalOverflowPx = await page.evaluate(() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth));

if (problemClass === 0 || horizontalOverflowPx === 0) {
  throw new Error(`Layout-broken phenomenon absent: class count ${problemClass}, overflow ${horizontalOverflowPx}px. Refusing to capture evidence of a healthy layout.`);
}

const pngPath = outPath('assets/layout-broken-functional-pass-seed-42.png');
const webpPath = outPath('assets/layout-broken-functional-pass-seed-42.webp');
await page.locator('#pf-registration-lab').screenshot({ path: pngPath });
execFileSync('ffmpeg', ['-y', '-i', pngPath, '-quality', '82', webpPath], { stdio: 'ignore' });
const evidence = {
  experiment: 'layout-broken-functional-oracle-limit',
  measuredAt: new Date().toISOString(),
  targetUrl: registrationUrl({ seed: 42, latency: 0, errorRate: 0, problem: 'layout-broken' }),
  seed: 42,
  latencyMs: 0,
  errorRatePercent: 0,
  problemMode: 'layout-broken',
  viewport,
  result,
  problemLayoutClassCount: problemClass,
  horizontalOverflowPx,
  image: 'assets/layout-broken-functional-pass-seed-42.webp',
  imageSha256: `sha256:${createHash('sha256').update(readFileSync(webpPath)).digest('hex')}`,
  claimBoundary: 'The passing assertions cover the encoded functional contract only; the image is evidence of the visual/layout defect that those assertions do not encode.',
  playwrightVersion: JSON.parse(readFileSync(new URL('../node_modules/@playwright/test/package.json', import.meta.url), 'utf8')).version,
  chromiumVersion,
  nodeVersion: process.version,
  os: `${platform()} ${release()}`,
};

writeFileSync(outPath('evidence/layout-broken-evidence.json'), `${JSON.stringify(evidence, null, 2)}\n`);
await browser.close();
console.log(JSON.stringify({ response: result.response, reference: result.reference, horizontalOverflowPx, image: evidence.image }, null, 2));
reportComparison(['evidence/layout-broken-evidence.json', 'assets/layout-broken-functional-pass-seed-42.webp']);
