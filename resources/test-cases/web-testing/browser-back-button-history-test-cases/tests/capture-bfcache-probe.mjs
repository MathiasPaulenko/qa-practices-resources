import { chromium } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { type as osType, release as osRelease } from 'node:os';
import { dirname, join } from 'node:path';
import { outPath, reportComparison } from './evidence-output.mjs';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const baseUrl = process.env.QAP_BASE_URL || 'https://qapractices.com';
const target = `${baseUrl}/playground/browser-state/history-restoration/`;
const videoTmp = outPath('evidence/video-tmp');
const deterministicNote = 'browser-state-note-042';
mkdirSync(videoTmp, { recursive: true });

function parseOracle(attrs) {
  let lifecycle = [];
  try {
    lifecycle = JSON.parse(attrs.log || '[]');
  } catch {
    lifecycle = [];
  }
  const firstPagehideIndex = lifecycle.findIndex((item) => item.event === 'pagehide');
  return {
    persisted: attrs.persisted === 'true',
    formRestored: attrs.form === 'true',
    pageshowCount: Number(attrs.pageshow),
    pagehideCount: Number(attrs.pagehide),
    timerJumpMs: Number(attrs.timerJump),
    bfcacheEligible: attrs.bfcacheEligible === 'true',
    unloadFired: attrs.unloadFired === 'true',
    lifecycleEvents: lifecycle.map((entry) => `${entry.event}${entry.persisted === undefined ? '' : `:persisted=${entry.persisted}`}`),
    secondLoadAfterPagehide: firstPagehideIndex >= 0 && lifecycle.some((entry, index) => entry.event === 'load' && index > firstPagehideIndex),
  };
}

async function readOracle(page) {
  const attrs = await page.locator('#bs-history-lab').evaluate((el) => ({
    persisted: el.getAttribute('data-persisted'),
    pageshow: el.getAttribute('data-pageshow-count'),
    pagehide: el.getAttribute('data-pagehide-count'),
    form: el.getAttribute('data-form-restored'),
    timerJump: el.getAttribute('data-timer-jump-ms'),
    log: el.getAttribute('data-lifecycle-log'),
    bfcacheEligible: el.getAttribute('data-bfcache-eligible'),
    unloadFired: el.getAttribute('data-unload-fired'),
  }), undefined, { timeout: 5000 });
  return parseOracle(attrs);
}

async function waitForLabReady(page) {
  await page.locator('#bs-history-lab').waitFor({ timeout: 15000 });
  await page.waitForFunction(() => Number(document.querySelector('#bs-history-lab')?.getAttribute('data-timer-ticks') || '0') > 2, null, { timeout: 15000 });
}

async function waitForFilledNote(page) {
  await page.waitForFunction((expected) => document.querySelector('#bs-history-note')?.value === expected, deterministicNote, { timeout: 5000 });
}

async function waitForAwayDocument(page) {
  await page.waitForURL(/history-away/, { timeout: 10000 });
  await page.locator('#bs-history-away[data-away-ready="true"]').waitFor({ timeout: 10000 });
}

async function waitForReturnedOracle(page, previousPageshowCount, expectation) {
  await page.waitForFunction(({ previousPageshow, expected }) => {
    const lab = document.querySelector('#bs-history-lab');
    if (!lab) return false;
    const pageshowCount = Number(lab.getAttribute('data-pageshow-count') || '0');
    if (pageshowCount <= previousPageshow) return false;

    let lifecycle = [];
    try {
      lifecycle = JSON.parse(lab.getAttribute('data-lifecycle-log') || '[]');
    } catch {
      lifecycle = [];
    }
    const firstPagehideIndex = lifecycle.findIndex((item) => item.event === 'pagehide');
    const secondLoad = firstPagehideIndex >= 0 && lifecycle.some((entry, index) => entry.event === 'load' && index > firstPagehideIndex);

    if (expected === 'restored') {
      return lab.getAttribute('data-persisted') === 'true'
        && lab.getAttribute('data-form-restored') === 'true'
        && !secondLoad;
    }
    return secondLoad && lab.getAttribute('data-form-restored') !== 'true';
  }, { previousPageshow: previousPageshowCount, expected: expectation }, { timeout: 10000 });
}

function validateProbeEvidence({ stock, custom, unloadVeto }) {
  const problems = [];
  if (stock.error) problems.push(`stock probe errored: ${stock.error}`);
  if (custom.error) problems.push(`custom probe errored: ${custom.error}`);
  if (unloadVeto.error) problems.push(`unload veto probe errored: ${unloadVeto.error}`);

  if (!stock.chrome?.startsWith('159.') || !custom.chrome?.startsWith('159.') || !unloadVeto.chrome?.startsWith('159.')) {
    problems.push(`the published artifact is versioned as Chrome 159, got stock=${stock.chrome}, custom=${custom.chrome}, veto=${unloadVeto.chrome}`);
  }
  if (stock.after?.persisted !== false) problems.push('stock probe did not show a non-persisted pageshow');
  if (stock.after?.formRestored !== false) problems.push('stock probe unexpectedly restored the form');
  if (stock.after?.secondLoadAfterPagehide !== true) problems.push('stock probe did not show a second load after pagehide');

  if (custom.after?.persisted !== true) problems.push('custom probe did not show pageshow.persisted=true');
  if (custom.after?.formRestored !== true) problems.push('custom probe did not restore the deterministic form value');
  if (custom.after?.secondLoadAfterPagehide !== false) problems.push('custom probe fired a second load, so it was not a BFCache restoration');
  if (!(custom.after?.timerJumpMs >= 500)) problems.push(`custom probe did not measure a meaningful frozen-timer jump during the 1200 ms away dwell: ${custom.after?.timerJumpMs}`);

  if (unloadVeto.after?.persisted !== true) problems.push('unload veto probe did not show pageshow.persisted=true');
  if (unloadVeto.after?.formRestored !== true) problems.push('unload veto probe did not restore the deterministic form value');
  if (unloadVeto.after?.secondLoadAfterPagehide !== false) problems.push('unload veto probe fired a second load, so it was not a BFCache restoration');
  if (unloadVeto.after?.unloadFired !== false) problems.push('unload veto probe fired unload despite the completed Chrome deprecation');
  if (!(unloadVeto.after?.timerJumpMs >= 500)) problems.push(`unload veto probe did not measure a meaningful frozen-timer jump during the 1200 ms away dwell: ${unloadVeto.after?.timerJumpMs}`);

  if (problems.length > 0) {
    throw new Error(`BFCache evidence validation failed; refusing to overwrite published evidence: ${problems.join('; ')}`);
  }
}

function ffprobeJson(filePath) {
  const output = execFileSync('ffprobe', [
    '-v', 'error', '-show_entries', 'stream=width,height:format=duration', '-of', 'json', filePath,
  ], { encoding: 'utf8' });
  return JSON.parse(output);
}

function ffmpegVersion() {
  return execFileSync('ffmpeg', ['-version'], { encoding: 'utf8' }).split('\n')[0].trim();
}

async function runProbe({ name, customBfcache, armVeto = false, recordVideo = false }) {
  const launchOptions = {
    headless: true,
    channel: 'chrome',
  };
  if (customBfcache) {
    launchOptions.ignoreDefaultArgs = ['--disable-back-forward-cache', '--disable-features=RenderDocument'];
    launchOptions.args = ['--enable-features=BackForwardCache'];
  }
  const browser = await chromium.launch(launchOptions);
  const context = await browser.newContext({
    viewport: { width: 1280, height: 760 },
    recordVideo: recordVideo ? { dir: videoTmp, size: { width: 1280, height: 720 } } : undefined,
  });
  await context.addInitScript(() => {
    localStorage.setItem('qa-practices-cookie-consent', JSON.stringify({ essential: true, analytics: false, advertising: false }));
  });
  const captureStartedAtMs = Date.now();
  const elapsedSeconds = () => Number(((Date.now() - captureStartedAtMs) / 1000).toFixed(2));
  const page = await context.newPage();
  const result = { customBfcache, armVeto, chrome: browser.version(), captureTimeline: {} };
  try {
    await page.goto(target, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await waitForLabReady(page);
    if (recordVideo) {
      await page.locator('#bs-history-lab').scrollIntoViewIfNeeded();
      await page.waitForTimeout(800);
    }
    if (armVeto) await page.locator('#bs-history-bfcache-toggle').check();
    await page.locator('#bs-history-fill').click();
    result.captureTimeline.fillStarted = elapsedSeconds();
    await waitForFilledNote(page);
    if (recordVideo) await page.waitForTimeout(1200);
    result.before = await readOracle(page);

    await page.locator('#bs-history-navigate-away').click();
    result.captureTimeline.awayStarted = elapsedSeconds();
    await waitForAwayDocument(page);
    await page.waitForTimeout(1200);
    result.awayUrl = page.url();

    try {
      await page.goBack({ waitUntil: 'commit', timeout: 5000 });
      result.goBack = 'commit-ok';
    } catch (error) {
      result.goBack = `commit-error: ${error.message.split('\n')[0]}`;
      await page.evaluate(() => history.back()).catch(() => {});
    }

    await waitForReturnedOracle(page, result.before.pageshowCount, customBfcache ? 'restored' : 'reloaded');
    result.captureTimeline.returned = elapsedSeconds();
    if (recordVideo) await page.waitForTimeout(1200);
    result.after = await readOracle(page);
    result.finalUrl = page.url();
  } catch (error) {
    result.error = error.message.split('\n')[0];
  }

  let videoPath;
  if (recordVideo) {
    const video = page.video();
    await context.close();
    if (video) {
      const rawPath = await video.path();
      videoPath = outPath('evidence/bfcache-restoration-chrome-159-raw.webm');
      copyFileSync(rawPath, videoPath);
    }
  } else {
    await context.close();
  }
  await browser.close();
  return { name, ...result, rawVideo: videoPath ? 'evidence/bfcache-restoration-chrome-159-raw.webm' : undefined };
}

const stock = await runProbe({ name: 'stock-playwright-default', customBfcache: false });
const custom = await runProbe({ name: 'custom-bfcache-probe', customBfcache: true, recordVideo: true });
const unloadVeto = await runProbe({ name: 'custom-unload-veto-probe', customBfcache: true, armVeto: true });
validateProbeEvidence({ stock, custom, unloadVeto });

const finalVideo = outPath('evidence/bfcache-restoration-chrome-159.mp4');
const trimStartSeconds = Math.max(0, Number(((custom.captureTimeline?.fillStarted ?? 6.2) - 0.7).toFixed(2)));
let videoFacts;
if (custom.rawVideo && existsSync(outPath('evidence/bfcache-restoration-chrome-159-raw.webm'))) {
  execFileSync('ffmpeg', [
    '-y', '-v', 'error', '-ss', String(trimStartSeconds), '-i', outPath('evidence/bfcache-restoration-chrome-159-raw.webm'),
    '-vf', 'crop=1214:720:0:0,scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-profile:v', 'baseline',
    '-pix_fmt', 'yuv420p', '-crf', '28', '-movflags', '+faststart', '-an', finalVideo,
  ]);
  videoFacts = ffprobeJson(finalVideo);
  rmSync(outPath('evidence/bfcache-restoration-chrome-159-raw.webm'), { force: true });
  rmSync(videoTmp, { recursive: true, force: true });
  delete custom.rawVideo;
}

const durationSeconds = Number(Number(videoFacts?.format?.duration || 0).toFixed(2));
const width = videoFacts?.streams?.[0]?.width;
const height = videoFacts?.streams?.[0]?.height;
const optimizedVideoSha256 = existsSync(finalVideo) ? createHash('sha256').update(readFileSync(finalVideo)).digest('hex') : undefined;
const evidence = {
  evidenceType: 'unsupported-bfcache-probe',
  capturedOn: new Date().toISOString().slice(0, 10),
  baseUrl,
  scenario: '/playground/browser-state/history-restoration/',
  methodology: {
    note: deterministicNote,
    awayWaitMs: 1200,
    consent: 'analytics and advertising declined before first page script',
    customLaunch: {
      channel: 'chrome',
      ignoreDefaultArgs: ['--disable-back-forward-cache', '--disable-features=RenderDocument'],
      args: ['--enable-features=BackForwardCache'],
    },
    synchronization: 'form-value, away-document and post-return lifecycle oracles are state-waited; fixed waits are limited to the deliberate away dwell and video cadence',
    validation: 'stock reload, custom restoration and unload-veto oracles were asserted before overwriting the published evidence',
    supportBoundary: 'Playwright disables BFCache in its default Chromium launch and documents BFCache restoration testing as unsupported; this probe is evidence of browser physics, not a recommended regression suite.',
  },
  stock,
  custom,
  unloadVeto,
  optimizedVideo: existsSync(finalVideo) ? 'evidence/bfcache-restoration-chrome-159.mp4' : undefined,
  optimizedVideoSha256,
  environment: { platform: `${osType()} ${osRelease()}`, chrome: custom.chrome, ffmpeg: ffmpegVersion() },
  captureEdits: {
    trimStartSeconds,
    trimReason: 'Initial navigation, hydration and scroll positioning were removed; the trim starts just before the measured fill timestamp so slow production loads cannot leak a loading screen into the evidence.',
    crop: '1214x720+0+0; removes the captured vertical scrollbar column',
    encoding: 'h264 baseline, yuv420p, crf 28, +faststart, no audio',
    durationSeconds,
    dimensions: width && height ? `${width}x${height}` : 'unknown',
  },
};
writeFileSync(outPath('evidence/bfcache-probe-evidence.json'), `${JSON.stringify(evidence, null, 2)}\n`);
reportComparison(['evidence/bfcache-probe-evidence.json', 'evidence/bfcache-restoration-chrome-159.mp4']);
console.log('wrote evidence/bfcache-probe-evidence.json');
if (existsSync(finalVideo)) console.log('optimized video: evidence/bfcache-restoration-chrome-159.mp4');
