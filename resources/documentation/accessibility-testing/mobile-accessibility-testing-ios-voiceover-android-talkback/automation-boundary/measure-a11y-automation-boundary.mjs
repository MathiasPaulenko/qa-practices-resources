import { chromium } from 'playwright';
import { writeFile } from 'node:fs/promises';

const baseUrl = (process.env.BASE_URL || 'https://qapractices.com').replace(/\/$/, '');
const measurementDate = process.env.MEASUREMENT_DATE || '2026-12-26';
const axeVersion = '4.13.0';
const scenarios = [
  'color-contrast', 'form-labels', 'image-alt', 'custom-buttons', 'visible-focus',
  'heading-structure', 'focus-trap', 'link-purpose', 'aria-names', 'language-of-parts',
  'table-headers', 'error-handling', 'live-regions', 'focus-order', 'target-size',
  'autocomplete-purpose', 'focus-not-obscured', 'dragging-alternative',
];

const ids = (items) => items.map((item) => item.id);
const quoteCsv = (value) => `"${String(value).replaceAll('"', '""')}"`;

const axeResponse = await fetch(`https://cdnjs.cloudflare.com/ajax/libs/axe-core/${axeVersion}/axe.min.js`);
if (!axeResponse.ok) throw new Error(`Unable to download axe-core ${axeVersion}: HTTP ${axeResponse.status}`);
const axeSource = await axeResponse.text();

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
await page.goto(`${baseUrl}/playground/a11y/color-contrast/`, { waitUntil: 'networkidle' });
await page.addScriptTag({ content: axeSource });
const ruleMetadata = await page.evaluate(() => Object.fromEntries(
  window.axe.getRules()
    .filter((rule) => ['target-size', 'color-contrast'].includes(rule.ruleId))
    .map((rule) => [rule.ruleId, { enabledByDefault: rule.enabled, tags: rule.tags }]),
));

const rows = [];

for (const scenario of scenarios) {
  await page.goto(`${baseUrl}/playground/a11y/${scenario}/`, { waitUntil: 'networkidle' });
  await page.addScriptTag({ content: axeSource });
  const row = { scenario };

  for (const mode of ['broken', 'fixed']) {
    await page.locator(`#a11y-mode-${mode}`).click();
    await page.waitForTimeout(100);
    const oracle = await page.locator('#a11y-oracle').evaluate((el) => ({
      declaredAxeRules: (el.getAttribute('data-axe-rules') || '').split(/\s+/).filter(Boolean),
      manualChecks: (el.getAttribute('data-manual-checks') || '').split(/\s+/).filter(Boolean),
      mode: el.getAttribute('data-mode'),
    }));

    const scans = {};
    for (const [name, scanOptions] of Object.entries({
      default: {},
      targetSizeEnabled: { rules: { 'target-size': { enabled: true } } },
    })) {
      const result = await page.evaluate(async (options) => {
        const target = document.querySelector('#a11y-target');
        return await window.axe.run(target, { resultTypes: ['violations', 'incomplete'], ...options });
      }, scanOptions);
      scans[name] = {
        violations: result.violations.map((v) => ({ id: v.id, impact: v.impact || null, nodes: v.nodes.length })),
        incomplete: result.incomplete.map((v) => ({ id: v.id, impact: v.impact || null, nodes: v.nodes.length })),
      };
    }

    row[mode] = {
      oracleMode: oracle.mode,
      declaredAxeRules: oracle.declaredAxeRules,
      manualChecks: oracle.manualChecks,
      scans,
    };
  }

  const brokenIds = new Set(ids(row.broken.scans.default.violations));
  const fixedIds = new Set(ids(row.fixed.scans.default.violations));
  row.declaredRulesDetectedInBroken = row.broken.declaredAxeRules.filter((id) => brokenIds.has(id));
  row.declaredRulesClearedInFixed = row.broken.declaredAxeRules.filter((id) => brokenIds.has(id) && !fixedIds.has(id));
  rows.push(row);
}

await browser.close();

const summary = rows.map((row) => {
  const declaredCount = row.broken.declaredAxeRules.length;
  const detected = row.declaredRulesDetectedInBroken.length;
  const cleared = row.declaredRulesClearedInFixed.length;
  return {
    scenario: row.scenario,
    declaredAxeRules: row.broken.declaredAxeRules,
    manualChecks: row.broken.manualChecks,
    declaredRuleCount: declaredCount,
    manualCheckCount: row.broken.manualChecks.length,
    defaultBrokenViolationIds: ids(row.broken.scans.default.violations),
    defaultFixedViolationIds: ids(row.fixed.scans.default.violations),
    targetSizeEnabledBrokenViolationIds: ids(row.broken.scans.targetSizeEnabled.violations),
    targetSizeEnabledFixedViolationIds: ids(row.fixed.scans.targetSizeEnabled.violations),
    defaultBrokenIncompleteIds: ids(row.broken.scans.default.incomplete),
    defaultFixedIncompleteIds: ids(row.fixed.scans.default.incomplete),
    declaredRulesDetectedInBroken: row.declaredRulesDetectedInBroken,
    declaredRulesClearedInFixed: row.declaredRulesClearedInFixed,
    automationBoundary: declaredCount === 0
      ? 'no-declared-axe-gate'
      : detected === declaredCount && cleared === declaredCount
        ? 'declared-axe-gate-discriminates'
        : 'declared-axe-gate-partial-or-failing',
  };
});

const failures = [];
for (const row of summary) {
  if (row.declaredRuleCount > 0 && row.automationBoundary !== 'declared-axe-gate-discriminates') {
    failures.push(`${row.scenario}: declared axe gate did not discriminate broken/fixed`);
  }
  if (row.scenario !== 'target-size' && row.defaultFixedViolationIds.length > 0) {
    failures.push(`${row.scenario}: fixed mode still has default violations: ${row.defaultFixedViolationIds.join(' ')}`);
  }
}
const targetSize = summary.find((row) => row.scenario === 'target-size');
if (!targetSize?.targetSizeEnabledBrokenViolationIds.includes('target-size') || targetSize?.targetSizeEnabledFixedViolationIds.includes('target-size')) {
  failures.push('target-size: explicit WCAG 2.2 scan did not discriminate broken/fixed');
}

const output = {
  methodology: {
    measurementDate,
    axeVersion,
    browser: 'Chromium headless via Playwright 1.66.1',
    baseUrl: baseUrl.includes('127.0.0.1') ? 'local qapractices-web build' : baseUrl,
    target: '#a11y-target',
    modes: 'Explicit clicks on #a11y-mode-broken and #a11y-mode-fixed; mode is visual state, not a URL parameter.',
    scanConfigurations: 'default axe-core rules, plus a second scan with the disabled-by-default target-size rule explicitly enabled.',
    limitation: 'The scenarios are controlled web WCAG exercises, not VoiceOver or TalkBack simulators.',
  },
  ruleMetadata,
  scenarios: summary,
  raw: rows,
  discriminableHarness: {
    assertions: [
      'Every declared axe gate is present in broken mode and absent in fixed mode.',
      'The explicitly enabled target-size rule is present in broken mode and absent in fixed mode.',
      'Fixed mode has no remaining default violations outside the intentionally noisy target-size contrast control.',
    ],
    failures,
  },
};

await writeFile(new URL('./axe-playground-results.json', import.meta.url), `${JSON.stringify(output, null, 2)}\n`);

const csvHeader = [
  'scenario', 'declared_axe_rules', 'manual_checks', 'default_broken_violation_ids',
  'default_fixed_violation_ids', 'target_size_enabled_broken_violation_ids',
  'target_size_enabled_fixed_violation_ids', 'default_broken_incomplete_ids',
  'default_fixed_incomplete_ids', 'declared_detected', 'declared_cleared', 'automation_boundary',
].join(',');
const csvRows = summary.map((row) => [
  row.scenario,
  row.declaredAxeRules.join(' '),
  row.manualChecks.join(' '),
  row.defaultBrokenViolationIds.join(' '),
  row.defaultFixedViolationIds.join(' '),
  row.targetSizeEnabledBrokenViolationIds.join(' '),
  row.targetSizeEnabledFixedViolationIds.join(' '),
  row.defaultBrokenIncompleteIds.join(' '),
  row.defaultFixedIncompleteIds.join(' '),
  row.declaredRulesDetectedInBroken.join(' '),
  row.declaredRulesClearedInFixed.join(' '),
  row.automationBoundary,
].map(quoteCsv).join(','));
await writeFile(new URL('./axe-playground-results.csv', import.meta.url), `${csvHeader}\n${csvRows.join('\n')}\n`);

console.log(JSON.stringify({
  scenarios: summary.length,
  noDeclaredAxeGate: summary.filter((row) => row.declaredRuleCount === 0).map((row) => row.scenario),
  discriminatingDeclaredGates: summary.filter((row) => row.automationBoundary === 'declared-axe-gate-discriminates').map((row) => row.scenario),
  explicitTargetSizeDiscriminates: !failures.some((failure) => failure.startsWith('target-size:')),
  failures,
}, null, 2));

if (failures.length > 0) process.exitCode = 1;
