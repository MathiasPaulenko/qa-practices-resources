import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { platform, release } from 'node:os';
import { performance } from 'node:perf_hooks';
import { chromium } from '@playwright/test';
import {
  EXPECTED_REFERENCE,
  REGISTRATION_INPUT,
  fillAutomated,
  fillManualPaced,
  prepareRegistrationPage,
  registrationUrl,
  submitOnce,
} from '../shared/registration.mjs';
import { outPath, reportComparison } from '../shared/evidence-output.mjs';

// Captures the moving evidence embedded in the guide: the manual-paced vs
// automated race on the stable flow, and the deterministic server-error retry
// sequence. Refuses to write any asset if the observed behavior does not match
// the claims — evidence exists only when the phenomenon occurred.
// Requires ffmpeg on PATH for mp4 conversion and keyframe composites.

const viewport = { width: 1280, height: 1400 };
const rawDir = outPath('evidence/raw');
mkdirSync(rawDir, { recursive: true });
for (const leftover of readdirSync(rawDir)) rmSync(`${rawDir}/${leftover}`, { force: true });

const CONSENT_INIT = "try { localStorage.setItem('qa-practices-cookie-consent', JSON.stringify({essential: true, analytics: true, advertising: true})); } catch (e) {}";

const FONT_CANDIDATES = [
  'C:/Windows/Fonts/arial.ttf',
  '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
  '/System/Library/Fonts/Helvetica.ttc',
];
const fontFile = FONT_CANDIDATES.find((candidate) => existsSync(candidate)) ?? null;

function ffmpeg(args) {
  execFileSync('ffmpeg', ['-y', '-v', 'error', ...args], { stdio: ['ignore', 'ignore', 'inherit'] });
}

function ffprobeDuration(file) {
  const out = execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file], { encoding: 'utf8' });
  return Number.parseFloat(out.trim());
}

function sha256(file) {
  return `sha256:${createHash('sha256').update(readFileSync(file)).digest('hex')}`;
}

function drawtextLabel(text, x) {
  if (!fontFile) return '';
  const escapedFont = fontFile.replace(/:/g, '\\:');
  const escaped = text.replace(/:/g, '\\:').replace(/'/g, "\\'");
  return `,drawtext=fontfile='${escapedFont}':text='${escaped}':fontsize=17:fontcolor=white:x=${x}:y=10:box=1:boxcolor=black@0.55:boxborderw=6`;
}

async function scrollFormToTop(page) {
  await page.evaluate(() => {
    const form = document.querySelector('#pf-registration-form');
    if (form) window.scrollTo({ top: form.getBoundingClientRect().top + window.scrollY - 8, behavior: 'instant' });
  });
}

async function newRecordingContext(browser) {
  const context = await browser.newContext({
    viewport,
    recordVideo: { dir: rawDir, size: viewport },
  });
  await context.addInitScript(CONSENT_INIT);
  return context;
}

const browser = await chromium.launch({ headless: true });
const chromiumVersion = browser.version();

// ---------- Part 1: manual-paced vs automated race on the stable flow ----------

const manualContext = await newRecordingContext(browser);
const automatedContext = await newRecordingContext(browser);
const manualPage = await manualContext.newPage();
const manualVideoEpoch = performance.now();
const automatedPage = await automatedContext.newPage();
const automatedVideoEpoch = performance.now();

const stableUrl = registrationUrl({ seed: 42, latency: 0, errorRate: 0 });
const [manualInput, automatedInput] = await Promise.all([
  prepareRegistrationPage(manualPage, { seed: 42, latency: 0, errorRate: 0 }),
  prepareRegistrationPage(automatedPage, { seed: 42, latency: 0, errorRate: 0 }),
]);
await Promise.all([scrollFormToTop(manualPage), scrollFormToTop(automatedPage)]);
await manualPage.waitForTimeout(900);

const raceStart = performance.now();
const leadInSeconds = 0.5;
const manualTrimSeconds = Math.max(0, (raceStart - manualVideoEpoch) / 1000 - leadInSeconds);
const automatedTrimSeconds = Math.max(0, (raceStart - automatedVideoEpoch) / 1000 - leadInSeconds);
const [manualOutcome, automatedOutcome] = await Promise.all([
  (async () => {
    const started = performance.now();
    await fillManualPaced(manualPage, manualInput, { keyDelay: 120 });
    const result = await submitOnce(manualPage);
    return { result, durationMs: Math.round(performance.now() - started) };
  })(),
  (async () => {
    const started = performance.now();
    await fillAutomated(automatedPage, automatedInput);
    const result = await submitOnce(automatedPage);
    return { result, durationMs: Math.round(performance.now() - started) };
  })(),
]);
const raceWallMs = Math.round(performance.now() - raceStart);

for (const [label, outcome] of [['manual-paced', manualOutcome], ['automated', automatedOutcome]]) {
  if (outcome.result.response !== 'success' || outcome.result.reference !== EXPECTED_REFERENCE) {
    throw new Error(`Race capture aborted: ${label} run did not pass as claimed (${JSON.stringify(outcome.result)}). Refusing to write evidence.`);
  }
}

await manualPage.waitForTimeout(1300);
const manualVideoPath = await manualPage.video().path();
const automatedVideoPath = await automatedPage.video().path();
await Promise.all([manualContext.close(), automatedContext.close()]);

// ---------- Part 2: deterministic server-error retry sequence ----------

const hardeningLatencyMs = 1000;
const hardeningContext = await newRecordingContext(browser);
const hardeningPage = await hardeningContext.newPage();
const hardeningVideoEpoch = performance.now();
const hardeningInputPrepared = await prepareRegistrationPage(hardeningPage, { seed: 42, latency: hardeningLatencyMs, errorRate: 50 });
const hardeningInput = { ...REGISTRATION_INPUT, username: hardeningInputPrepared.username };
await scrollFormToTop(hardeningPage);
await hardeningPage.waitForTimeout(900);

const hardeningFillStart = performance.now();
const hardeningTrimSeconds = Math.max(0, (hardeningFillStart - hardeningVideoEpoch) / 1000 - leadInSeconds);
await fillAutomated(hardeningPage, hardeningInput);
await hardeningPage.screenshot({ path: `${rawDir}/hardening-kf1-filled.png` });

// The retry logic is identical to submitWithRetryOnServerError — bounded at
// three attempts, continuing only on server-error — but the capture inserts a
// fixed viewing pause after each response. Without it the error banner lives
// for a few milliseconds because the loop resubmits immediately, and no video
// frame would ever show the state the evidence is about.
const viewingPauseMs = 1200;
const retryStart = performance.now();
const attempts = [];
for (let attempt = 1; attempt <= 3; attempt += 1) {
  const result = await submitOnce(hardeningPage);
  attempts.push(result);
  if (result.response === 'server-error' && attempt === 1) {
    await hardeningPage.screenshot({ path: `${rawDir}/hardening-kf2-error.png` });
  }
  await hardeningPage.waitForTimeout(viewingPauseMs);
  if (result.response !== 'server-error') break;
}
const retryDurationMs = Math.round(performance.now() - retryStart);
await hardeningPage.screenshot({ path: `${rawDir}/hardening-kf3-success.png` });

const sequence = attempts.map((attempt) => attempt.response);
if (sequence.join(',') !== 'server-error,server-error,success' || attempts.at(-1).reference !== EXPECTED_REFERENCE) {
  throw new Error(`Hardening capture aborted: expected server-error,server-error,success with ${EXPECTED_REFERENCE}, received ${sequence.join(',')} (reference ${attempts.at(-1).reference}). Refusing to write evidence.`);
}

await hardeningPage.waitForTimeout(1600);
const hardeningVideoPath = await hardeningPage.video().path();
await hardeningContext.close();
await browser.close();

// ---------- Part 3: ffmpeg post-processing ----------

const raceMp4 = outPath('assets/manual-vs-automated-race-seed-42.mp4');
const raceKeyframes = outPath('assets/manual-vs-automated-race-keyframes-seed-42.webp');
const hardeningMp4 = outPath('assets/hardening-retry-sequence-seed-42.mp4');
const hardeningKeyframes = outPath('assets/hardening-retry-keyframes-seed-42.webp');

// Race composite: both panels scaled to half size, hstacked at 1280x700.
// Each input is trimmed to just before its fill interaction begins, measured
// from the capture wall clock so hydration dead time never reaches the video.
ffmpeg([
  '-ss', manualTrimSeconds.toFixed(2), '-i', manualVideoPath,
  '-ss', automatedTrimSeconds.toFixed(2), '-i', automatedVideoPath,
  '-filter_complex',
  `[0:v]scale=640:700${drawtextLabel('manual-paced lower bound', 10)}[l];` +
  `[1:v]scale=640:700${drawtextLabel('automated direct Playwright', 10)}[r];` +
  '[l][r]hstack=inputs=2[v]',
  '-map', '[v]',
  '-c:v', 'libx264', '-profile:v', 'baseline', '-pix_fmt', 'yuv420p',
  '-crf', '28', '-movflags', '+faststart', '-an',
  raceMp4,
]);

const raceDuration = ffprobeDuration(raceMp4);
const raceFrameTimes = [raceDuration * 0.08, raceDuration * 0.5, raceDuration * 0.96];
const raceFramePaths = raceFrameTimes.map((_, index) => `${rawDir}/race-frame-${index}.png`);
for (const [index, time] of raceFrameTimes.entries()) {
  ffmpeg(['-ss', time.toFixed(2), '-i', raceMp4, '-frames:v', '1', raceFramePaths[index]]);
}
ffmpeg([
  '-i', raceFramePaths[0], '-i', raceFramePaths[1], '-i', raceFramePaths[2],
  '-filter_complex',
  '[0]scale=640:350[f0];[1]scale=640:350[f1];[2]scale=640:350[f2];[f0][f1][f2]xstack=inputs=3:layout=0_0|640_0|1280_0',
  '-frames:v', '1', '-quality', '82', raceKeyframes,
]);

// Hardening conversion: single panel at 0.6 scale, trimmed to just before the fill.
ffmpeg([
  '-ss', hardeningTrimSeconds.toFixed(2), '-i', hardeningVideoPath,
  '-vf', `scale=768:840${drawtextLabel('seed 42 errorRate 50 bounded retry', 10)}`,
  '-c:v', 'libx264', '-profile:v', 'baseline', '-pix_fmt', 'yuv420p',
  '-crf', '28', '-movflags', '+faststart', '-an',
  hardeningMp4,
]);

// Hardening keyframes: real screenshots taken during the capture session at the
// exact states — filled form, first server-error banner, success reference.
const hardeningDuration = ffprobeDuration(hardeningMp4);
ffmpeg([
  '-i', `${rawDir}/hardening-kf1-filled.png`, '-i', `${rawDir}/hardening-kf2-error.png`, '-i', `${rawDir}/hardening-kf3-success.png`,
  '-filter_complex',
  '[0]scale=640:700[f0];[1]scale=640:700[f1];[2]scale=640:700[f2];[f0][f1][f2]xstack=inputs=3:layout=0_0|640_0|1280_0',
  '-frames:v', '1', '-quality', '82', hardeningKeyframes,
]);

// ---------- Part 4: manifest ----------

const manifest = {
  experiment: 'video-evidence-capture',
  capturedAt: new Date().toISOString(),
  viewport,
  fontUsedForLabels: fontFile,
  playwrightVersion: JSON.parse(readFileSync(new URL('../node_modules/@playwright/test/package.json', import.meta.url), 'utf8')).version,
  chromiumVersion,
  nodeVersion: process.version,
  os: `${platform()} ${release()}`,
  race: {
    targetUrl: stableUrl,
    seed: 42,
    latencyMs: 0,
    errorRatePercent: 0,
    recordingNote: 'both panels recorded simultaneously in one Chromium instance; the fill interaction of both panels started on the same event-loop tick; the automated panel keeps showing its final success state while the manual-paced panel continues',
    manualPacedRun: { durationMs: manualOutcome.durationMs, response: manualOutcome.result.response, reference: manualOutcome.result.reference, validationErrors: manualOutcome.result.validationErrors },
    automatedRun: { durationMs: automatedOutcome.durationMs, response: automatedOutcome.result.response, reference: automatedOutcome.result.reference, validationErrors: automatedOutcome.result.validationErrors },
    raceWallClockMs: raceWallMs,
    inputTrimSeconds: { manualPaced: Math.round(manualTrimSeconds * 100) / 100, automated: Math.round(automatedTrimSeconds * 100) / 100 },
    video: 'assets/manual-vs-automated-race-seed-42.mp4',
    videoSha256: sha256(raceMp4),
    videoDurationSeconds: Math.round(raceDuration * 100) / 100,
    keyframes: 'assets/manual-vs-automated-race-keyframes-seed-42.webp',
    keyframesSha256: sha256(raceKeyframes),
    keyframeTimesSeconds: raceFrameTimes.map((time) => Math.round(time * 100) / 100),
  },
  hardening: {
    targetUrl: registrationUrl({ seed: 42, latency: 1000, errorRate: 50 }),
    seed: 42,
    latencyMs: 1000,
    errorRatePercent: 50,
    recordingNote: 'same bounded retry logic as submitWithRetryOnServerError in tests/registration.spec.js (three attempts maximum, continuing only on server-error) with a fixed viewing pause of 1200 ms after each response — without it the error banner lives only a few milliseconds because the loop resubmits immediately; captured with 1000 ms of simulated server latency so the submitting state is visible too; both deviations exist only for human perceptibility and the timing claims in the guide come from measure-hardening.mjs at latency 0, not from this capture',
    inputTrimSeconds: Math.round(hardeningTrimSeconds * 100) / 100,
    responseSequence: sequence,
    finalReference: attempts.at(-1).reference,
    attemptCount: attempts.at(-1).attempts,
    retrySequenceDurationMs: retryDurationMs,
    video: 'assets/hardening-retry-sequence-seed-42.mp4',
    videoSha256: sha256(hardeningMp4),
    videoDurationSeconds: Math.round(hardeningDuration * 100) / 100,
    viewingPauseMs: 1200,
    keyframes: 'assets/hardening-retry-keyframes-seed-42.webp',
    keyframesSha256: sha256(hardeningKeyframes),
    keyframesNote: 'real screenshots taken during the capture session at three exact states: filled form before the first submit, first server-error banner, success reference',
  },
};

writeFileSync(outPath('evidence/video-capture-manifest.json'), `${JSON.stringify(manifest, null, 2)}\n`);
rmSync(rawDir, { recursive: true, force: true });

console.log(JSON.stringify({
  race: { manualMs: manualOutcome.durationMs, automatedMs: automatedOutcome.durationMs, videoSeconds: manifest.race.videoDurationSeconds },
  hardening: { sequence, retryMs: retryDurationMs, videoSeconds: manifest.hardening.videoDurationSeconds },
}, null, 2));
reportComparison([
  'evidence/video-capture-manifest.json',
  'assets/manual-vs-automated-race-seed-42.mp4',
  'assets/manual-vs-automated-race-keyframes-seed-42.webp',
  'assets/hardening-retry-sequence-seed-42.mp4',
  'assets/hardening-retry-keyframes-seed-42.webp',
]);
