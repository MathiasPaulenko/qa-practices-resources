import { chromium } from '@playwright/test';
import { writeFileSync } from 'node:fs';
import { outPath, reportComparison } from './evidence-output.mjs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const baseUrl = process.env.QAP_BASE_URL || 'https://qapractices.com';
const seed = process.env.QAP_SEED || '42';
const capturedOn = new Date().toISOString().slice(0, 10);
const consentInit = () => {
  localStorage.setItem('qa-practices-cookie-consent', JSON.stringify({ essential: true, analytics: false, advertising: false }));
};

function spaScenarioUrl() {
  return `${baseUrl}/playground/edge-cases/spa-navigation/?seed=${encodeURIComponent(seed)}`;
}

function redirectScenarioUrl(mode) {
  return `${baseUrl}/playground/edge-cases/redirect-chain/?seed=${encodeURIComponent(seed)}&mode=${mode}`;
}

async function readSpa(page) {
  return page.locator('#ec-spa-lab').evaluate((el) => {
    const url = new URL(location.href);
    const jump = url.searchParams.get('spaJump');
    if (jump?.startsWith('client-')) url.searchParams.set('spaJump', 'client-dynamic');
    if (jump?.startsWith('full-')) url.searchParams.set('spaJump', 'full-dynamic');
    if (url.searchParams.has('navboot')) url.searchParams.set('navboot', 'boot-dynamic');
    return {
      navType: el.getAttribute('data-nav-type'),
      memory: Number(el.getAttribute('data-memory-counter')),
      storage: Number(el.getAttribute('data-storage-counter')),
      boot: el.getAttribute('data-boot-id'),
      url: url.toString(),
    };
  });
}

async function waitForSpaJump(page, prefix) {
  await page.waitForURL((url) => (url.searchParams.get('spaJump') || '').startsWith(prefix), { timeout: 10000 });
  await page.waitForFunction(() => {
    const lab = document.querySelector('#ec-spa-lab');
    const jump = new URL(window.location.href).searchParams.get('spaJump');
    return lab?.getAttribute('data-render-complete') === 'true' && lab.getAttribute('data-last-jump') === jump;
  }, null, { timeout: 10000 });
}

async function probeSpa(browser) {
  const context = await browser.newContext();
  await context.addInitScript(() => {
    consentInit();
    localStorage.removeItem('qap-ec-spa-storage-counter');
    localStorage.removeItem('qap-ec-spa-last-jump');
  });
  const page = await context.newPage();
  const out = {};
  await page.goto(spaScenarioUrl(), { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => document.querySelector('#ec-spa-lab')?.getAttribute('data-render-complete') === 'true', null, { timeout: 15000 });
  out.initial = await readSpa(page);

  await page.locator('#ec-spa-client-jump').click();
  await waitForSpaJump(page, 'client-');
  out.afterClientJump = await readSpa(page);

  await page.locator('#ec-spa-full-reload').click();
  await waitForSpaJump(page, 'full-');
  await page.waitForLoadState('domcontentloaded', { timeout: 10000 }).catch(() => {});
  await page.waitForFunction(() => document.querySelector('#ec-spa-lab')?.getAttribute('data-render-complete') === 'true', null, { timeout: 15000 });
  out.afterFullReload = await readSpa(page);

  out.bootStableOnClientJump = out.initial.boot === out.afterClientJump.boot;
  out.bootChangedOnFullReload = out.afterClientJump.boot !== out.afterFullReload.boot;
  for (const key of ['initial', 'afterClientJump', 'afterFullReload']) delete out[key].boot;
  await context.close();
  return out;
}

async function readRedirectOracle(page) {
  for (let attempt = 0; attempt < 8; attempt += 1) {
    try {
      return await page.locator('#ec-redirect-lab').evaluate((el) => ({
        state: el.getAttribute('data-chain-state'),
        step: el.getAttribute('data-redirect-step'),
        count: Number(el.getAttribute('data-redirect-count')),
        chainLength: Number(el.getAttribute('data-chain-length')),
        mode: el.getAttribute('data-history-mode'),
        url: location.href,
      }), undefined, { timeout: 2000 });
    } catch (error) {
      if (attempt === 7) throw error;
      await page.waitForTimeout(350);
    }
  }
  throw new Error('redirect oracle never became readable');
}

async function probeRedirectMode(browser, mode) {
  const context = await browser.newContext();
  await context.addInitScript(consentInit);
  const page = await context.newPage();
  const sentinelUrl = spaScenarioUrl();
  const startUrl = redirectScenarioUrl(mode);
  await page.goto(sentinelUrl, { waitUntil: 'domcontentloaded' });
  await page.goto(startUrl, { waitUntil: 'domcontentloaded' });
  await page.locator('#ec-redirect-lab').waitFor({ timeout: 15000 });
  await page.waitForFunction(() => {
    const lab = document.querySelector('#ec-redirect-lab');
    return lab?.getAttribute('data-chain-state') === 'idle' && (lab.getAttribute('data-final-url') || '').includes('step=final');
  }, null, { timeout: 15000 });

  await page.locator(`#ec-redirect-start-${mode}`).click();
  await page.waitForURL((url) => url.searchParams.get('step') === 'final', { timeout: 15000 });
  await page.waitForLoadState('domcontentloaded', { timeout: 10000 }).catch(() => {});
  const complete = await readRedirectOracle(page);

  const expectedIntermediateStep = String(Math.max(1, complete.chainLength - 1));
  const matchesBackTarget = (url) => mode === 'assign'
    ? url.pathname.includes('/redirect-chain')
      && url.searchParams.get('step') === expectedIntermediateStep
      && url.searchParams.get('count') === String(complete.chainLength)
    : url.toString() === sentinelUrl;
  const backTarget = page.waitForEvent('framenavigated', {
    predicate: (frame) => frame === page.mainFrame() && matchesBackTarget(new URL(frame.url())),
    timeout: 7000,
  });
  await page.evaluate(() => history.back()).catch(() => {});
  const backFrame = await backTarget;
  const afterBackUrl = backFrame.url();
  const afterBack = mode === 'assign'
    ? {
        url: afterBackUrl,
        note: 'Intermediate chain entry observed at history commit; the live chain may auto-advance after this point.',
      }
    : {
        url: afterBackUrl,
        note: 'Back target is outside the redirect-chain scenario',
      };
  await context.close();
  return { sentinelUrl, startUrl, complete, afterBack };
}

function validateEvidence(evidence) {
  const problems = [];
  const spa = evidence.spa;
  if (spa.initial?.navType !== 'full-load' || spa.initial.memory !== 0 || spa.initial.storage !== 0) {
    problems.push('SPA initial oracle was not a clean full-load baseline');
  }
  if (spa.afterClientJump?.navType !== 'client-side' || spa.afterClientJump.memory !== 1 || spa.afterClientJump.storage !== 1) {
    problems.push('SPA client jump did not produce the expected memory/storage oracle');
  }
  if (spa.afterFullReload?.navType !== 'full-load' || spa.afterFullReload.memory !== 0 || spa.afterFullReload.storage !== 2) {
    problems.push('SPA full reload did not produce the expected memory/storage oracle');
  }
  if (spa.bootStableOnClientJump !== true || spa.bootChangedOnFullReload !== true) {
    problems.push('SPA boot-id oracle did not discriminate client navigation from full reload');
  }

  for (const mode of ['Assign', 'Replace']) {
    const probe = evidence[`redirect${mode}`];
    const length = probe.complete?.chainLength;
    if (probe.complete?.state !== 'complete' || probe.complete.step !== 'final' || probe.complete.count !== length) {
      problems.push(`${mode} chain did not reach a coherent final oracle`);
    }
    if (!probe.complete?.url?.includes(`step=final&count=${length}`)) {
      problems.push(`${mode} chain final URL does not match its oracle`);
    }
  }

  const assignLength = evidence.redirectAssign.complete?.chainLength;
  const expectedAssignStep = String(Math.max(1, assignLength - 1));
  if (!evidence.redirectAssign.afterBack?.url?.includes(`step=${expectedAssignStep}&count=${assignLength}`)) {
    problems.push('assign chain Back did not expose the intermediate chain entry');
  }
  if (evidence.redirectReplace.afterBack?.url !== evidence.redirectReplace.sentinelUrl) {
    problems.push('replace chain Back did not return to the sentinel page');
  }
  if (evidence.seed === '42' && assignLength !== 4) {
    problems.push(`seed 42 redirect chain length changed: expected 4, got ${assignLength}`);
  }

  if (problems.length > 0) {
    throw new Error(`playground evidence validation failed; refusing to write evidence: ${problems.join('; ')}`);
  }
}

const browser = await chromium.launch({ headless: true, channel: 'chrome' });
const evidence = {
  evidenceType: 'playground-spa-and-redirect-oracles',
  capturedOn,
  baseUrl,
  seed,
  browser: `Chrome ${browser.version()}`,
  normalization: 'Run-specific spaJump and navboot identifiers are normalized in SPA URLs because they are measurement noise; the counters and boot-comparison booleans remain the evidence oracle.',
  spa: await probeSpa(browser),
  redirectAssign: await probeRedirectMode(browser, 'assign'),
  redirectReplace: await probeRedirectMode(browser, 'replace'),
};
await browser.close();
validateEvidence(evidence);
writeFileSync(outPath('evidence/playground-spa-redirect-evidence.json'), `${JSON.stringify(evidence, null, 2)}\n`);
reportComparison(['evidence/playground-spa-redirect-evidence.json']);
console.log('wrote evidence/playground-spa-redirect-evidence.json');
