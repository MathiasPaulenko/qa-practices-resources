import { chromium } from 'playwright';
import { writeFile } from 'node:fs/promises';

const baseUrl = (process.env.BASE_URL || 'https://qapractices.com').replace(/\/$/, '');
const measurementDate = process.env.MEASUREMENT_DATE || '2026-12-26';
const targets = ['#a11y-order-account', '#a11y-order-shipping', '#a11y-order-confirm'];
const quoteCsv = (value) => `"${String(value).replaceAll('"', '""')}"`;

const browser = await chromium.launch({ headless: true });
const failures = [];

async function newPage() {
  return await browser.newPage({ viewport: { width: 1280, height: 900 } });
}

async function backendId(client, selector) {
  const documentResponse = await client.send('DOM.getDocument', { depth: 1 });
  const query = await client.send('DOM.querySelector', {
    nodeId: documentResponse.root.nodeId,
    selector,
  });
  if (!query.nodeId) return null;
  const description = await client.send('DOM.describeNode', { nodeId: query.nodeId });
  return description.node.backendNodeId;
}

function compactAxNode(node) {
  if (!node) return null;
  return {
    role: node.role?.value || null,
    accessibleName: node.name?.value || '',
    nameSources: (node.name?.sources || [])
      .filter((source) => source.value)
      .map((source) => ({
        type: source.type || null,
        attribute: source.attribute || null,
        nativeSource: source.nativeSource || null,
        value: source.value?.value || '',
      })),
    properties: Object.fromEntries((node.properties || []).map((property) => [
      property.name,
      property.value?.value,
    ])),
  };
}

async function accessibilitySnapshot(client, selectors) {
  await client.send('DOM.enable');
  await client.send('Accessibility.enable');
  const tree = await client.send('Accessibility.getFullAXTree');
  const byBackendId = new Map(tree.nodes.map((node) => [node.backendDOMNodeId, node]));
  const result = {};
  for (const selector of selectors) {
    const id = await backendId(client, selector);
    result[selector] = compactAxNode(id ? byBackendId.get(id) : null);
  }
  return result;
}

async function clickMode(page, mode) {
  await page.locator(`#a11y-mode-${mode}`).click();
  await page.waitForTimeout(150);
}

async function measureFormLabels(page, client, mode) {
  await clickMode(page, mode);
  const ax = await accessibilitySnapshot(client, ['#a11y-email', '#a11y-message']);
  const dom = await page.evaluate(() => Object.fromEntries(['#a11y-email', '#a11y-message'].map((selector) => {
    const element = document.querySelector(selector);
    return [selector, {
      labelCount: element?.labels?.length || 0,
      labelText: [...(element?.labels || [])].map((label) => label.textContent.trim()),
      placeholder: element?.getAttribute('placeholder') || null,
      dataCheck: element?.getAttribute('data-check') || null,
    }];
  })));
  return { ax, dom };
}

async function measureErrorHandling(page, client, mode) {
  await clickMode(page, mode);
  const selectors = ['#a11y-error-quantity', '#a11y-error-quantity-message'];
  const ax = await accessibilitySnapshot(client, selectors);
  const dom = await page.evaluate(() => {
    const quantity = document.querySelector('#a11y-error-quantity');
    const message = document.querySelector('#a11y-error-quantity-message');
    const icon = document.querySelector('[data-check="error-identification"]');
    return {
      quantity: {
        ariaInvalid: quantity?.getAttribute('aria-invalid') || null,
        ariaDescribedby: quantity?.getAttribute('aria-describedby') || null,
      },
      message: message ? {
        role: message.getAttribute('role') || null,
        text: message.textContent.trim(),
      } : null,
      visualOnlyIconPresent: Boolean(icon),
    };
  });
  return { ax, dom };
}

async function measureLiveRegions(page, client, mode) {
  await clickMode(page, mode);
  const before = await accessibilitySnapshot(client, ['#a11y-save-status', '#a11y-alert-region']);
  await page.locator('#a11y-save-profile').click();
  await page.locator('#a11y-simulate-error').click();
  await page.waitForTimeout(150);
  const after = await accessibilitySnapshot(client, ['#a11y-save-status', '#a11y-alert-region']);
  const dom = await page.evaluate(() => ({
    saveText: document.querySelector('#a11y-save-status')?.textContent.trim() || '',
    alertText: document.querySelector('#a11y-alert-region')?.textContent.trim() || '',
    saveUpdateCount: document.querySelector('#a11y-save-status')?.getAttribute('data-update-count') || null,
    alertUpdateCount: document.querySelector('#a11y-alert-region')?.getAttribute('data-update-count') || null,
  }));
  return { before, after, dom };
}

async function measureFocusOrder(page, mode) {
  if (mode === 'fixed') {
    await clickMode(page, mode);
  }
  const oracleMode = await page.locator('#a11y-atomic').getAttribute('data-mode');
  const sequence = [];
  const positions = {};
  for (let index = 0; index < 80 && sequence.length < targets.length; index += 1) {
    await page.keyboard.press('Tab');
    const active = await page.evaluate(() => {
      const element = document.activeElement;
      return element ? { id: element.id || null, tag: element.tagName, tabIndex: element.getAttribute('tabindex') } : null;
    });
    if (active?.id && targets.includes(`#${active.id}`) && !sequence.includes(active.id)) {
      sequence.push(active.id);
      positions[active.id] = { tabIndexAttribute: active.tabIndex, hitNumber: sequence.length };
    }
  }
  return { oracleMode, sequence, positions };
}

async function measureTargetSize(page, mode) {
  await clickMode(page, mode);
  return await page.evaluate(() => {
    const buttons = [...document.querySelectorAll('[data-target-size]')].map((button) => {
      const rect = button.getBoundingClientRect();
      return {
        id: button.id,
        width: Math.round(rect.width * 100) / 100,
        height: Math.round(rect.height * 100) / 100,
        declaredSize: button.getAttribute('data-target-size'),
      };
    });
    const container = document.querySelector('[data-target-size]')?.parentElement;
    return {
      buttons,
      gapPx: container ? Number.parseFloat(getComputedStyle(container).gap) : null,
    };
  });
}

const observations = [];

{
  const page = await newPage();
  await page.goto(`${baseUrl}/playground/a11y/form-labels/`, { waitUntil: 'networkidle' });
  const client = await page.context().newCDPSession(page);
  observations.push({
    scenario: 'form-labels',
    probe: 'Chromium accessibility-tree names plus DOM label association',
    broken: await measureFormLabels(page, client, 'broken'),
    fixed: await measureFormLabels(page, client, 'fixed'),
  });
  console.log('[probe] form-labels: accessible names and label association captured');
  await page.close();
}

{
  const page = await newPage();
  await page.goto(`${baseUrl}/playground/a11y/error-handling/`, { waitUntil: 'networkidle' });
  const client = await page.context().newCDPSession(page);
  observations.push({
    scenario: 'error-handling',
    probe: 'Invalid state, described-by association and alert semantics',
    broken: await measureErrorHandling(page, client, 'broken'),
    fixed: await measureErrorHandling(page, client, 'fixed'),
  });
  console.log('[probe] error-handling: invalid state and alert semantics captured');
  await page.close();
}

{
  const page = await newPage();
  await page.goto(`${baseUrl}/playground/a11y/live-regions/`, { waitUntil: 'networkidle' });
  const client = await page.context().newCDPSession(page);
  observations.push({
    scenario: 'live-regions',
    probe: 'Chromium accessibility-tree live-region roles before and after status updates',
    broken: await measureLiveRegions(page, client, 'broken'),
    fixed: await measureLiveRegions(page, client, 'fixed'),
  });
  console.log('[probe] live-regions: roles captured before and after two updates');
  await page.close();
}

for (const mode of ['broken', 'fixed']) {
  const page = await newPage();
  await page.goto(`${baseUrl}/playground/a11y/focus-order/`, { waitUntil: 'networkidle' });
  const measured = await measureFocusOrder(page, mode);
  const row = {
    scenario: 'focus-order',
    probe: 'Real keyboard Tab sequence through the three exercise fields',
    ...(observations.find((item) => item.scenario === 'focus-order') || {}),
  };
  row[mode] = measured;
  const index = observations.findIndex((item) => item.scenario === 'focus-order');
  if (index === -1) observations.push(row);
  else observations[index] = row;
  console.log(`[probe] focus-order: ${mode} Tab sequence captured`);
  await page.close();
}

{
  const page = await newPage();
  await page.goto(`${baseUrl}/playground/a11y/target-size/`, { waitUntil: 'networkidle' });
  observations.push({
    scenario: 'target-size',
    probe: 'Measured CSS hit-target geometry and spacing',
    broken: await measureTargetSize(page, 'broken'),
    fixed: await measureTargetSize(page, 'fixed'),
  });
  console.log('[probe] target-size: CSS geometry captured');
  await page.close();
}

await browser.close();

const byScenario = Object.fromEntries(observations.map((row) => [row.scenario, row]));

const form = byScenario['form-labels'];
if (form.broken.dom['#a11y-email'].labelCount !== 0 || form.broken.ax['#a11y-message'].accessibleName !== '') {
  failures.push('form-labels: broken mode did not expose the expected placeholder-only and empty-name states');
}
if (form.fixed.dom['#a11y-email'].labelCount !== 1 || form.fixed.dom['#a11y-message'].labelCount !== 1 || form.fixed.ax['#a11y-message'].accessibleName !== 'Message') {
  failures.push('form-labels: fixed mode did not expose the expected label associations');
}

const error = byScenario['error-handling'];
if (error.broken.ax['#a11y-error-quantity'].properties.invalid !== 'false' || error.broken.ax['#a11y-error-quantity-message'] !== null || !error.broken.dom.visualOnlyIconPresent) {
  failures.push('error-handling: broken mode did not expose the expected visual-only error state');
}
if (error.fixed.ax['#a11y-error-quantity'].properties.invalid !== 'true' || error.fixed.ax['#a11y-error-quantity'].properties.describedby !== 'a11y-error-quantity-message' || error.fixed.ax['#a11y-error-quantity-message'].role !== 'alert') {
  failures.push('error-handling: fixed mode did not expose invalid state, described-by and alert semantics');
}

const live = byScenario['live-regions'];
if (live.broken.after['#a11y-save-status'].role !== 'generic' || live.broken.after['#a11y-alert-region'].role !== 'generic') {
  failures.push('live-regions: broken mode did not keep generic roles after updates');
}
if (live.fixed.after['#a11y-save-status'].role !== 'status' || live.fixed.after['#a11y-save-status'].properties.live !== 'polite' || live.fixed.after['#a11y-alert-region'].role !== 'alert' || live.fixed.after['#a11y-alert-region'].properties.live !== 'assertive') {
  failures.push('live-regions: fixed mode did not expose polite status and assertive alert roles');
}

const focus = byScenario['focus-order'];
if (focus.broken.sequence.join(' ') !== 'a11y-order-shipping a11y-order-confirm a11y-order-account') {
  failures.push(`focus-order: broken sequence changed: ${focus.broken.sequence.join(' ')}`);
}
if (focus.fixed.sequence.join(' ') !== 'a11y-order-account a11y-order-shipping a11y-order-confirm') {
  failures.push(`focus-order: fixed sequence changed: ${focus.fixed.sequence.join(' ')}`);
}

const target = byScenario['target-size'];
if (!target.broken.buttons.every((button) => button.width === 16 && button.height === 16) || target.broken.gapPx !== 2) {
  failures.push('target-size: broken geometry changed from 16x16 with 2px gaps');
}
if (!target.fixed.buttons.every((button) => button.width === 32 && button.height === 32) || target.fixed.gapPx !== 8) {
  failures.push('target-size: fixed geometry changed from 32x32 with 8px gaps');
}

const summaryRows = [
  {
    scenario: 'form-labels',
    probe: 'names + labels',
    brokenObservation: 'email has no label and only a placeholder-derived name; message has an empty accessible name',
    fixedObservation: 'both fields have label elements; message exposes the accessible name Message',
    evidenceMeaning: 'A placeholder can produce a computed name without proving durable labeling.',
  },
  {
    scenario: 'error-handling',
    probe: 'invalid state + alert',
    brokenObservation: 'quantity is not invalid, has no description, and the visual warning icon is not exposed as an alert',
    fixedObservation: 'quantity is invalid, described by the message, and the message is an assertive alert',
    evidenceMeaning: 'The user can perceive state and recovery instructions, not just see red.',
  },
  {
    scenario: 'live-regions',
    probe: 'role/live properties after updates',
    brokenObservation: 'status and alert containers remain generic after both updates',
    fixedObservation: 'save becomes polite status; failure becomes assertive alert',
    evidenceMeaning: 'The DOM update is visible in both modes, but only fixed mode carries announcement semantics.',
  },
  {
    scenario: 'focus-order',
    probe: 'real Tab sequence',
    brokenObservation: 'shipping → confirm → account',
    fixedObservation: 'account → shipping → confirm',
    evidenceMeaning: 'Positive tabindex reverses the visual order; the fixed mode follows it.',
  },
  {
    scenario: 'target-size',
    probe: 'CSS geometry',
    brokenObservation: 'three controls are 16×16 CSS px with 2 px gaps',
    fixedObservation: 'three controls are 32×32 CSS px with 8 px gaps',
    evidenceMeaning: 'Geometry is measurable independently of speech output.',
  },
];

const output = {
  methodology: {
    measurementDate,
    browser: 'Chromium headless via Playwright 1.66.1',
    baseUrl: baseUrl.includes('127.0.0.1') ? 'local qapractices-web build' : baseUrl,
    probes: [
      'Chrome DevTools Protocol Accessibility.getFullAXTree for roles, accessible names, invalid state, described-by and live-region properties.',
      'Real keyboard Tab presses for focus-order sequence.',
      'DOM bounding boxes and computed gaps for target-size geometry.',
    ],
    limitation: 'These are Chromium observations of controlled web WCAG exercises, not VoiceOver or TalkBack transcripts. They show the kind of observable fact a scripted pass records; they do not replace native-device evidence.',
  },
  observations,
  summaryRows,
  discriminatingProbe: {
    assertions: [
      'Broken and fixed modes expose the documented semantic or behavioral difference in all five linked exercises.',
      'The live-region probe clicks both update buttons before comparing roles.',
      'The focus-order probe uses real Tab keypresses rather than reading data-focus-order.',
    ],
    failures,
  },
};

await writeFile(new URL('./observable-pass-results.json', import.meta.url), `${JSON.stringify(output, null, 2)}\n`);

const csvHeader = ['scenario', 'probe', 'broken_observation', 'fixed_observation', 'evidence_meaning'].join(',');
const csvRows = summaryRows.map((row) => [
  row.scenario,
  row.probe,
  row.brokenObservation,
  row.fixedObservation,
  row.evidenceMeaning,
].map(quoteCsv).join(','));
await writeFile(new URL('./observable-pass-results.csv', import.meta.url), `${csvHeader}\n${csvRows.join('\n')}\n`);

console.log(JSON.stringify({
  scenarios: observations.length,
  probes: summaryRows.map((row) => `${row.scenario}: ${row.brokenObservation} => ${row.fixedObservation}`),
  failures,
}, null, 2));

if (failures.length > 0) process.exitCode = 1;
