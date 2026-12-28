import { readFileSync, writeFileSync } from 'node:fs';
import { outPath, reportComparison } from '../shared/evidence-output.mjs';

const inputs = JSON.parse(readFileSync(new URL('../data/break-even-inputs.json', import.meta.url), 'utf8'));
const scenarios = inputs.scenarios.map((scenario) => {
  const denominator = scenario.manualRunMinutes - scenario.automatedRunMinutes;
  const netAutomationInvestment = scenario.automationCreationMinutes + scenario.maintenanceMinutes - scenario.manualDesignMinutes;
  const breakEvenRuns = denominator > 0 ? netAutomationInvestment / denominator : null;
  return {
    ...scenario,
    netAutomationInvestmentMinutes: Number(netAutomationInvestment.toFixed(2)),
    perRunSavingMinutes: Number(denominator.toFixed(4)),
    breakEvenRuns: breakEvenRuns === null ? null : Number(breakEvenRuns.toFixed(1)),
  };
});

function pointsFor(scenario, maxRuns) {
  const manual = [];
  const automated = [];
  for (let run = 0; run <= maxRuns; run += Math.max(1, Math.ceil(maxRuns / 80))) {
    manual.push([run, scenario.manualDesignMinutes + run * scenario.manualRunMinutes]);
    automated.push([run, scenario.automationCreationMinutes + scenario.maintenanceMinutes + run * scenario.automatedRunMinutes]);
  }
  return { manual, automated };
}

function escapeXml(value) {
  return String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function renderPanel(scenario, xOffset, yOffset = 0, mobile = false) {
  const width = mobile ? 219 : 270;
  const height = mobile ? 250 : 270;
  const left = mobile ? 34 : 48;
  const top = mobile ? 46 : 48;
  const plotWidth = mobile ? 168 : 205;
  const plotHeight = mobile ? 145 : 165;
  const titleX = xOffset + (mobile ? 8 : left);
  const maxRuns = Math.max(50, Math.ceil((scenario.breakEvenRuns ?? 100) * 1.18));
  const maxCost = Math.max(
    scenario.manualDesignMinutes + maxRuns * scenario.manualRunMinutes,
    scenario.automationCreationMinutes + scenario.maintenanceMinutes + maxRuns * scenario.automatedRunMinutes,
  ) * 1.08;
  const x = (run) => xOffset + left + (run / maxRuns) * plotWidth;
  const y = (cost) => yOffset + top + plotHeight - (cost / maxCost) * plotHeight;
  const { manual, automated } = pointsFor(scenario, maxRuns);
  const manualPoints = manual.map(([run, cost]) => `${x(run).toFixed(1)},${y(cost).toFixed(1)}`).join(' ');
  const automatedPoints = automated.map(([run, cost]) => `${x(run).toFixed(1)},${y(cost).toFixed(1)}`).join(' ');
  const breakX = x(scenario.breakEvenRuns ?? 0);
  const breakCost = scenario.manualDesignMinutes + (scenario.breakEvenRuns ?? 0) * scenario.manualRunMinutes;
  const breakY = y(breakCost);
  const costLabel = mobile
    ? `manual ${scenario.manualRunMinutes}m/run · auto ${scenario.automatedRunMinutes}m/run`
    : `manual ${scenario.manualRunMinutes}m/run · automated ${scenario.automatedRunMinutes}m/run`;
  const yTicks = [0, 0.5, 1].map((part) => {
    const cost = maxCost * part;
    const yy = y(cost);
    return `<line x1="${xOffset + left}" y1="${yy.toFixed(1)}" x2="${xOffset + left + plotWidth}" y2="${yy.toFixed(1)}" stroke="#e5e7eb" stroke-width="1"/><text x="${xOffset + left - 6}" y="${(yy + 4).toFixed(1)}" text-anchor="end" font-size="10" fill="#6b7280">${Math.round(cost)}m</text>`;
  }).join('');
  return `
  <g aria-label="${escapeXml(scenario.label)}">
    <text x="${titleX}" y="${24 + yOffset}" font-size="14" font-weight="700" fill="#111827">${escapeXml(scenario.label)}</text>
    <text x="${titleX}" y="${40 + yOffset}" font-size="11" fill="#4b5563">break-even: ${scenario.breakEvenRuns ? Math.round(scenario.breakEvenRuns) : 'never'} runs</text>
    ${yTicks}
    <line x1="${xOffset + left}" y1="${yOffset + top + plotHeight}" x2="${xOffset + left + plotWidth}" y2="${yOffset + top + plotHeight}" stroke="#374151" stroke-width="1.2"/>
    <line x1="${xOffset + left}" y1="${yOffset + top}" x2="${xOffset + left}" y2="${yOffset + top + plotHeight}" stroke="#374151" stroke-width="1.2"/>
    <polyline points="${manualPoints}" fill="none" stroke="#b45309" stroke-width="3" stroke-linecap="round"/>
    <polyline points="${automatedPoints}" fill="none" stroke="#1d4ed8" stroke-width="3" stroke-linecap="round"/>
    <circle cx="${breakX.toFixed(1)}" cy="${breakY.toFixed(1)}" r="5" fill="#111827"/>
    <text x="${Math.min(breakX + 8, xOffset + left + plotWidth - 54).toFixed(1)}" y="${Math.max(breakY - 8, yOffset + top + 13).toFixed(1)}" font-size="10" fill="#111827">${Math.round(scenario.breakEvenRuns ?? 0)} runs</text>
    <text x="${xOffset + left}" y="${yOffset + top + plotHeight + 24}" font-size="10" fill="#6b7280">0</text>
    <text x="${xOffset + left + plotWidth}" y="${yOffset + top + plotHeight + 24}" text-anchor="end" font-size="10" fill="#6b7280">${maxRuns} executions</text>
    <text x="${xOffset + left}" y="${yOffset + top + plotHeight + 44}" font-size="10" fill="#6b7280">${costLabel}</text>
  </g>`;
}

const panels = scenarios.map((scenario, index) => renderPanel(scenario, index * 285)).join('\n');
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="900" height="310" viewBox="0 0 900 310" role="img" aria-labelledby="title desc" font-family="Inter, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif">
  <title id="title">Manual and automated cumulative cost curves for three break-even scenarios</title>
  <desc id="desc">Three small multiples generated from break-even-inputs.json. Amber lines show manual cumulative cost; blue lines show automated cumulative cost. Black dots mark the calculated break-even execution count.</desc>
  <rect width="900" height="310" fill="#ffffff"/>
  ${panels}
  <g transform="translate(52,292)">
    <line x1="0" y1="0" x2="28" y2="0" stroke="#b45309" stroke-width="3"/><text x="36" y="4" font-size="11" fill="#374151">manual cumulative cost</text>
    <line x1="178" y1="0" x2="206" y2="0" stroke="#1d4ed8" stroke-width="3"/><text x="214" y="4" font-size="11" fill="#374151">automated cumulative cost</text>
    <text x="530" y="4" font-size="10" fill="#6b7280">Each panel has its own y scale; use the numeric inputs for exact comparison.</text>
  </g>
</svg>`;

const mobilePanels = scenarios.map((scenario, index) => renderPanel(scenario, 0, index * 250, true)).join('\n');
const mobileSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="219" height="780" viewBox="0 0 219 780" role="img" aria-labelledby="mobile-title mobile-desc" font-family="Inter, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif">
  <title id="mobile-title">Manual and automated cumulative cost curves, stacked for mobile</title>
  <desc id="mobile-desc">The same three break-even panels as the desktop chart, stacked vertically for narrow screens. Amber lines show manual cumulative cost and blue lines show automated cumulative cost.</desc>
  <rect width="219" height="780" fill="#ffffff"/>
  ${mobilePanels}
  <g transform="translate(8,762)">
    <line x1="0" y1="0" x2="24" y2="0" stroke="#b45309" stroke-width="3"/><text x="30" y="4" font-size="11" fill="#374151">manual</text>
    <line x1="82" y1="0" x2="106" y2="0" stroke="#1d4ed8" stroke-width="3"/><text x="112" y="4" font-size="11" fill="#374151">automated</text>
  </g>
</svg>`;

writeFileSync(outPath('assets/break-even-cost-curves.svg'), `${svg}\n`);
writeFileSync(outPath('assets/break-even-cost-curves-mobile.svg'), `${mobileSvg}\n`);
writeFileSync(outPath('evidence/break-even-scenarios.json'), `${JSON.stringify({ model: inputs.model, unit: inputs.unit, scenarios }, null, 2)}\n`);
reportComparison(['evidence/break-even-scenarios.json', 'assets/break-even-cost-curves.svg', 'assets/break-even-cost-curves-mobile.svg']);
console.log(JSON.stringify(scenarios.map(({ id, breakEvenRuns, perRunSavingMinutes, netAutomationInvestmentMinutes }) => ({ id, breakEvenRuns, perRunSavingMinutes, netAutomationInvestmentMinutes })), null, 2));
