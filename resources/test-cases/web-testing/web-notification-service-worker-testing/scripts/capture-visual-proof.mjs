import { chromium } from '@playwright/test';
import { execFileSync, spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const outputDir = join(root, 'evidence', 'visual');
const tmpDir = join(outputDir, '.tmp');
const origin = 'http://127.0.0.1:41737';
const scopeUrl = `${origin}/`;
const desktop = { width: 1120, height: 630 };
const mobile = { width: 390, height: 844 };
const expectedShell = ['/', '/index.html', '/app.css', '/app.js', '/offline.html', '/icon-192.png', '/badge-72.png'];

const names = {
  pushDesktop: 'sw-push-state-desktop.webp',
  pushMobile: 'sw-push-state-mobile.webp',
  offlineDesktop: 'sw-push-offline-desktop.webp',
  offlineMobile: 'sw-push-offline-mobile.webp',
  video: 'sw-push-visual-proof.mp4',
  manifest: 'sw-push-visual-proof-manifest.json',
};

function sha256(path) {
  return createHash('sha256').update(readFileSync(path)).digest('hex');
}

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function removeTmpWithRetries(path) {
  for (let attempt = 0; attempt < 20; attempt += 1) {
    try {
      rmSync(path, { recursive: true, force: true });
      return;
    } catch (error) {
      if (attempt === 19) throw error;
      await delay(200);
    }
  }
}

async function waitForServer(processHandle) {
  for (let attempt = 0; attempt < 100; attempt += 1) {
    try {
      const response = await fetch(origin);
      if (response.ok) return;
    } catch {}
    if (processHandle.exitCode !== null) {
      throw new Error(`fixture server exited with code ${processHandle.exitCode}`);
    }
    await delay(100);
  }
  throw new Error('fixture server did not become ready');
}

function startServer() {
  const server = spawn(process.execPath, ['serve.mjs'], {
    cwd: root,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  server.stdout.on('data', () => {});
  server.stderr.on('data', () => {});
  return server;
}

async function openHarness(context, page) {
  const cdp = await context.newCDPSession(page);
  const registrations = [];
  cdp.on('ServiceWorker.workerRegistrationUpdated', (event) => {
    registrations.push(...event.registrations);
  });
  await cdp.send('ServiceWorker.enable');
  await page.goto(origin);
  await page.waitForSelector('#sw-oracle[data-sw-state="activated"]', { timeout: 10000 });
  await page.waitForSelector('#sw-controlled[data-controlled="true"]', { timeout: 10000 });
  await page.waitForSelector('#cache-count[data-cache-count="7"]', { timeout: 10000 });
  const registration = registrations.find((entry) => entry.scopeURL === scopeUrl && !entry.isDeleted);
  if (!registration || !/^\d+$/.test(registration.registrationId)) {
    throw new Error('no numeric CDP registrationId captured for the fixture scope');
  }
  return { cdp, registration };
}

async function deliverPush(cdp, registration, data) {
  return cdp.send('ServiceWorker.deliverPushMessage', {
    origin,
    registrationId: registration.registrationId,
    data,
  });
}

async function annotate(page, text) {
  await page.evaluate((value) => window.__proofAnnotate?.(value), text);
}

async function readHarnessState(page) {
  return page.evaluate(() => ({
    swState: document.querySelector('#sw-oracle').dataset.swState,
    controlled: document.querySelector('#sw-controlled').dataset.controlled === 'true',
    scope: document.querySelector('#sw-scope').textContent,
    pushState: document.querySelector('#push-oracle').dataset.pushState,
    lastTitle: document.querySelector('#push-oracle').dataset.lastTitle,
    lastUrl: document.querySelector('#push-oracle').dataset.lastUrl,
    cacheCount: Number(document.querySelector('#cache-count').dataset.cacheCount),
  }));
}

async function readCachedPaths(page) {
  return page.evaluate(async () => {
    const cache = await caches.open('shell-v1');
    const keys = await cache.keys();
    return keys.map((request) => new URL(request.url).pathname).sort();
  });
}

function instrument(page, errors) {
  page.on('console', (message) => {
    if (message.type() === 'error') errors.console.push(message.text());
  });
  page.on('pageerror', (error) => errors.page.push(error.message));
}

async function captureDesktopSequence(browser, pngDir, videoTmpDir) {
  const errors = { console: [], page: [] };
  const steps = [];
  const context = await browser.newContext({
    viewport: desktop,
    permissions: ['notifications'],
    recordVideo: { dir: videoTmpDir, size: desktop },
  });
  const page = await context.newPage();
  instrument(page, errors);
  const video = page.video();
  const started = Date.now();

  const { cdp, registration } = await openHarness(context, page);
  const cachedShellPaths = await readCachedPaths(page);
  if (JSON.stringify(cachedShellPaths) !== JSON.stringify([...expectedShell].sort())) {
    throw new Error(`unexpected cached shell paths: ${JSON.stringify(cachedShellPaths)}`);
  }
  steps.push({ id: 'activated-controlled-precached', atMs: Date.now() - started, state: await readHarnessState(page), cachedShellPaths });
  await page.waitForTimeout(900);

  await annotate(page, 'CDP deliverPushMessage: valid order payload');
  const validPayload = JSON.stringify({ title: 'Order shipped', body: '#A-1042 left the warehouse', url: '/orders/A-1042' });
  const validResult = await deliverPush(cdp, registration, validPayload);
  await page.waitForSelector('#push-oracle[data-last-title="Order shipped"][data-last-url="/orders/A-1042"]', { timeout: 10000 });
  steps.push({ id: 'valid-cdp-push-rendered', atMs: Date.now() - started, state: await readHarnessState(page), cdpResult: validResult });
  await page.waitForTimeout(700);
  await page.screenshot({ path: join(pngDir, 'push-state-desktop.png') });

  await annotate(page, 'CDP deliverPushMessage: malformed payload');
  const malformedResult = await deliverPush(cdp, registration, '<not-json{{');
  await page.waitForSelector('#push-oracle[data-last-title="New update"]', { timeout: 10000 });
  steps.push({ id: 'malformed-cdp-push-fallback', atMs: Date.now() - started, state: await readHarnessState(page), cdpResult: malformedResult });
  await page.waitForTimeout(700);

  await annotate(page, 'context.setOffline(true); navigate /orders/offline-only');
  await context.setOffline(true);
  const response = await page.goto(`${origin}/orders/offline-only`);
  await page.waitForSelector('[data-offline-state="served"]', { timeout: 10000 });
  const offlineState = {
    status: response?.status() ?? null,
    heading: await page.locator('h1').textContent(),
    dataState: await page.locator('[data-offline-state]').getAttribute('data-offline-state'),
  };
  steps.push({ id: 'offline-fallback-served', atMs: Date.now() - started, state: offlineState });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: join(pngDir, 'offline-desktop.png') });

  if (errors.console.length || errors.page.length) {
    throw new Error(`browser errors during capture: ${JSON.stringify(errors)}`);
  }
  await context.close();
  const webmPath = await video.path();
  return { errors, steps, webmPath };
}

async function captureMobileEvidence(browser, pngDir) {
  const errors = { console: [], page: [] };
  const context = await browser.newContext({ viewport: mobile, permissions: ['notifications'] });
  const page = await context.newPage();
  instrument(page, errors);
  const { cdp, registration } = await openHarness(context, page);
  await deliverPush(cdp, registration, JSON.stringify({ title: 'Order shipped', body: '#A-1042 left the warehouse', url: '/orders/A-1042' }));
  await page.waitForSelector('#push-oracle[data-last-title="Order shipped"][data-last-url="/orders/A-1042"]', { timeout: 10000 });
  const pushState = await readHarnessState(page);
  await page.waitForTimeout(400);
  await page.screenshot({ path: join(pngDir, 'push-state-mobile.png') });
  await context.setOffline(true);
  const response = await page.goto(`${origin}/orders/offline-only`);
  await page.waitForSelector('[data-offline-state="served"]', { timeout: 10000 });
  if (response?.status() !== 200) throw new Error(`mobile offline status ${response?.status()}`);
  const offlineState = {
    status: response.status(),
    heading: await page.locator('h1').textContent(),
    dataState: await page.locator('[data-offline-state]').getAttribute('data-offline-state'),
  };
  await page.waitForTimeout(300);
  await page.screenshot({ path: join(pngDir, 'offline-mobile.png') });
  if (errors.console.length || errors.page.length) {
    throw new Error(`mobile browser errors during capture: ${JSON.stringify(errors)}`);
  }
  await context.close();
  return { errors, pushState, offlineState };
}

function convertPngToWebp(pngPath, webpPath) {
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-i', pngPath,
    '-frames:v', '1', '-c:v', 'libwebp', '-quality', '84', webpPath,
  ], { stdio: 'pipe' });
}

function convertVideo(webmPath, mp4Path) {
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-i', webmPath,
    '-vf', 'setsar=1', '-c:v', 'libx264', '-profile:v', 'baseline', '-crf', '28',
    '-preset', 'veryslow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', mp4Path,
  ], { stdio: 'pipe' });
}

function probeMedia(path, selectVideo = true) {
  const args = [
    '-v', 'error',
    ...(selectVideo ? ['-select_streams', 'v:0'] : []),
    '-show_entries', 'stream=codec_name,width,height,pix_fmt,sample_aspect_ratio:format=duration,size',
    '-of', 'json', path,
  ];
  return JSON.parse(execFileSync('ffprobe', args, { encoding: 'utf8' }));
}

function mediaFacts(path) {
  const probe = probeMedia(path);
  const stream = probe.streams[0];
  return {
    codec: stream.codec_name,
    width: stream.width,
    height: stream.height,
    pixFmt: stream.pix_fmt,
    bytes: Number(probe.format.size),
    sha256: sha256(path),
  };
}

function videoFacts(path) {
  const facts = mediaFacts(path);
  const probe = probeMedia(path);
  const stream = probe.streams[0];
  const checks = {
    codec: stream.codec_name === 'h264',
    widthEven: stream.width % 2 === 0,
    heightEven: stream.height % 2 === 0,
    pixFmt: stream.pix_fmt === 'yuv420p',
    sampleAspectRatio: stream.sample_aspect_ratio === '1:1',
  };
  if (!Object.values(checks).every(Boolean)) {
    throw new Error(`invalid mp4 evidence: ${JSON.stringify(checks)}`);
  }
  return {
    ...facts,
    sampleAspectRatio: stream.sample_aspect_ratio,
    durationSeconds: Number(Number(probe.format.duration).toFixed(3)),
  };
}

function sourceHashes() {
  const files = [
    'index.html', 'app.js', 'app.css', 'offline.html', 'sw.js', 'serve.mjs',
    'playwright.config.mjs', 'tests/sw-push.spec.js', 'scripts/capture-visual-proof.mjs', 'package.json',
  ];
  return Object.fromEntries(files.map((file) => [file, sha256(join(root, file))]));
}

async function main() {
  rmSync(tmpDir, { recursive: true, force: true });
  mkdirSync(join(tmpDir, 'png'), { recursive: true });
  mkdirSync(join(tmpDir, 'video'), { recursive: true });
  mkdirSync(outputDir, { recursive: true });

  const server = startServer();
  let browser;
  try {
    await waitForServer(server);
    browser = await chromium.launch({ channel: 'chromium', headless: true });
    const browserVersion = browser.version();
    const pngDir = join(tmpDir, 'png');
    const desktopRun = await captureDesktopSequence(browser, pngDir, join(tmpDir, 'video'));
    const mobileRun = await captureMobileEvidence(browser, pngDir);

    const conversions = [
      ['push-state-desktop.png', names.pushDesktop],
      ['push-state-mobile.png', names.pushMobile],
      ['offline-desktop.png', names.offlineDesktop],
      ['offline-mobile.png', names.offlineMobile],
    ];
    for (const [png, webp] of conversions) {
      convertPngToWebp(join(pngDir, png), join(outputDir, webp));
    }
    convertVideo(desktopRun.webmPath, join(outputDir, names.video));

    const artifacts = Object.fromEntries(conversions.map(([, webp]) => [webp, mediaFacts(join(outputDir, webp))]));
    artifacts[names.video] = videoFacts(join(outputDir, names.video));

    const manifest = {
      schemaVersion: 1,
      artifactType: 'browser-visual-proof',
      captureSlug: 'web-notification-service-worker-sw-push-visual-proof',
      capturedAt: new Date().toISOString(),
      command: 'npm run proof:visual',
      capturePolicy: 'Headless Chromium video and screenshots capture the controlled fixture DOM after real CDP injection, cache reads and offline navigation. Capture annotations prefixed with capture: are visual labels, not application behavior. This evidence does not show OS notification pixels or provider delivery.',
      environment: {
        os: process.platform,
        arch: process.arch,
        node: process.version,
        playwright: JSON.parse(readFileSync(join(root, 'node_modules', '@playwright', 'test', 'package.json'), 'utf8')).version,
        chromium: browserVersion,
      },
      sourceSha256: sourceHashes(),
      observations: {
        desktopSteps: desktopRun.steps,
        mobile: {
          pushState: mobileRun.pushState,
          offlineState: mobileRun.offlineState,
        },
      },
      artifacts,
    };
    writeFileSync(join(outputDir, names.manifest), `${JSON.stringify(manifest, null, 2)}\n`, 'utf8');
    console.log(`wrote visual proof: ${artifacts[names.video].durationSeconds}s video, ${artifacts[names.video].bytes} bytes, manifest ${names.manifest}`);
  } finally {
    if (browser) await browser.close();
    server.kill();
    await delay(300);
    await removeTmpWithRetries(tmpDir);
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
