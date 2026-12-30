// Generates the two evidence charts that the wall-clock/speedup charts do not cover:
//  - benchmark-timeline.svg: per-spec execution windows at 1 vs 4 workers (overlap proof)
//  - benchmark-scenarios.svg: median per-spec duration by scenario at 1 worker, from canonical raw runs
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const timelinePath = process.argv.includes('--timeline') ? process.argv[process.argv.indexOf('--timeline') + 1] : 'results/local/spec-timeline.json';
const rawDir = process.argv.includes('--raw') ? process.argv[process.argv.indexOf('--raw') + 1] : 'results/raw';
const outDir = process.argv.includes('--out') ? process.argv[process.argv.indexOf('--out') + 1] : 'results/local/charts';

const colors = { playwright: '#2ead33', cypress: '#6c5ce7', selenium: '#e74c3c' };
const scenarioOrder = ['checkout', 'flaky-timing', 'network'];
const scenarioLabels = { checkout: 'checkout', 'flaky-timing': 'flaky timing', network: 'network' };

function escapeXml(value) {
  return String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

function seconds(ms) {
  return (ms / 1000).toFixed(1);
}

// ---------- timeline chart ----------

function assignLanes(specs) {
  // greedy interval partitioning: minimum number of non-overlapping lanes
  const lanes = [];
  const sorted = [...specs].sort((a, b) => a.startMs - b.startMs);
  const placed = sorted.map((spec) => {
    for (let lane = 0; lane < lanes.length; lane += 1) {
      if (lanes[lane] <= spec.startMs) {
        lanes[lane] = spec.endMs;
        return { ...spec, lane };
      }
    }
    lanes.push(spec.endMs);
    return { ...spec, lane: lanes.length - 1 };
  });
  return { placed, laneCount: lanes.length };
}

async function timelineChart() {
  const timeline = JSON.parse(await readFile(path.join(root, timelinePath), 'utf8'));
  const width = 860;
  const leftPad = 132;
  const rightPad = 76;
  const topPad = 58;
  const rowHeight = 15;
  const groupPad = 14;
  const chartWidth = width - leftPad - rightPad;
  const maxMs = Math.max(...timeline.runs.map((run) => run.wallClockMs)) * 1.02;

  const groups = [];
  for (const tool of ['playwright', 'cypress', 'selenium']) {
    for (const workers of [1, 4]) {
      const run = timeline.runs.find((r) => r.tool === tool && r.workers === workers);
      if (!run) continue;
      const { placed, laneCount } = assignLanes(run.specs);
      groups.push({ tool, workers, run, placed, laneCount });
    }
  }

  let totalRows = 0;
  for (const group of groups) totalRows += group.laneCount;
  const height = topPad + totalRows * rowHeight + groups.length * groupPad + 46;

  const parts = [];
  parts.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" font-family="Segoe UI, Arial, sans-serif">`);
  parts.push(`<rect width="${width}" height="${height}" fill="#ffffff"/>`);
  parts.push(`<text x="${leftPad}" y="28" font-size="16.5" font-weight="600" fill="#1a1a2e">Spec execution windows: 1 worker vs 4 workers (one run per configuration)</text>`);
  parts.push(`<text x="${leftPad}" y="46" font-size="11.5" fill="#666677">Same time scale everywhere. Each bar is one spec instance from start to end; stacked bars are specs running concurrently.</text>`);

  const tickEvery = 10000;
  for (let ms = 0; ms <= maxMs; ms += tickEvery) {
    const x = leftPad + (ms / maxMs) * chartWidth;
    parts.push(`<line x1="${x}" y1="${topPad - 4}" x2="${x}" y2="${height - 34}" stroke="#e4e4ef" stroke-width="1"/>`);
    parts.push(`<text x="${x}" y="${height - 20}" font-size="11" fill="#666677" text-anchor="middle">${ms / 1000}s</text>`);
  }

  let y = topPad;
  for (const group of groups) {
    const color = colors[group.tool] ?? '#4477aa';
    const groupHeight = group.laneCount * rowHeight;
    const midY = y + groupHeight / 2 + 4;
    parts.push(`<text x="${leftPad - 10}" y="${midY - 7}" font-size="12" fill="#333344" text-anchor="end" font-weight="600">${escapeXml(group.tool)}</text>`);
    parts.push(`<text x="${leftPad - 10}" y="${midY + 7}" font-size="11.5" fill="#666677" text-anchor="end">${group.workers} worker${group.workers > 1 ? 's' : ''}</text>`);
    for (const spec of group.placed) {
      const x = leftPad + (spec.startMs / maxMs) * chartWidth;
      const w = Math.max(2, ((spec.endMs - spec.startMs) / maxMs) * chartWidth);
      const barY = y + spec.lane * rowHeight;
      parts.push(`<rect x="${x.toFixed(1)}" y="${barY}" width="${w.toFixed(1)}" height="${rowHeight - 3}" rx="2" fill="${color}" opacity="${group.workers === 1 ? '0.95' : '0.8'}"/>`);
      if (w > 64) {
        parts.push(`<text x="${x + 4}" y="${barY + rowHeight - 6}" font-size="9.5" fill="#ffffff">${escapeXml(spec.spec.replace(/-\d+$/, ''))}</text>`);
      }
    }
    const wallX = leftPad + (group.run.wallClockMs / maxMs) * chartWidth;
    parts.push(`<line x1="${wallX}" y1="${y - 3}" x2="${wallX}" y2="${y + groupHeight}" stroke="#1a1a2e" stroke-width="1.4" stroke-dasharray="3 2"/>`);
    parts.push(`<text x="${Math.min(wallX + 5, width - 64)}" y="${midY + 1}" font-size="11" fill="#1a1a2e" font-weight="600">${seconds(group.run.wallClockMs)}s</text>`);
    y += groupHeight + groupPad;
  }
  parts.push(`<text x="${leftPad + chartWidth / 2}" y="${height - 6}" font-size="11.5" fill="#666677" text-anchor="middle">Dashed line: last spec finished. Measured ${escapeXml(timeline.measuredOn)} on the same seeded suite as the benchmark; single runs, not medians.</text>`);
  parts.push('</svg>');
  return parts.join('\n');
}

// ---------- per-scenario chart ----------

function parseCypressSpecTimes(stdout) {
  const out = [];
  const pairings = [...stdout.matchAll(/Running:\s+(\S+?\.cy\.js)[\s\S]*?(\{\s*"stats"[\s\S]*?\n\})/g)];
  for (const match of pairings) {
    try {
      const data = JSON.parse(match[2]);
      // test-body duration, matching how the article's per-scenario table measures playwright/cypress
      const testMs = (data.tests || []).reduce((sum, test) => sum + (test.duration || 0), 0);
      out.push({ scenario: match[1].replace(/-\d+\.cy\.js$/, ''), durationMs: testMs || data.stats.duration });
    } catch {
      // skip
    }
  }
  return out;
}

function extractJson(text) {
  const end = text.lastIndexOf('}');
  for (let start = text.length - 1; start >= 0; start -= 1) {
    if (text[start] !== '{') continue;
    try {
      return JSON.parse(text.slice(start, end + 1));
    } catch {
      // keep scanning backwards
    }
  }
  throw new Error('no JSON object found');
}

function parsePlaywrightSpecTimes(stdout) {
  const report = extractJson(stdout);
  const out = [];
  for (const suite of report.suites) {
    for (const spec of suite.specs) {
      for (const test of spec.tests) {
        for (const result of test.results) {
          out.push({ scenario: spec.file.split('/').pop().replace(/-\d+\.spec\.mjs$/, ''), durationMs: result.duration });
        }
      }
    }
  }
  return out;
}

function parseSeleniumSpecTimes(stdout) {
  const line = stdout.trim().split(/\r?\n/).filter(Boolean).at(-1);
  const report = JSON.parse(line);
  return report.results.map((r) => ({ scenario: r.scenario, durationMs: r.durationMs }));
}

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

async function scenarioChart() {
  const parsers = { playwright: parsePlaywrightSpecTimes, cypress: parseCypressSpecTimes, selenium: parseSeleniumSpecTimes };
  const files = await readdir(path.join(root, rawDir));
  const data = {};
  for (const tool of ['playwright', 'cypress', 'selenium']) {
    data[tool] = {};
    for (const scenario of scenarioOrder) data[tool][scenario] = [];
    for (let rep = 1; rep <= 3; rep += 1) {
      const file = `${tool}-w1-r${rep}.stdout.txt`;
      if (!files.includes(file)) continue;
      const stdout = await readFile(path.join(root, rawDir, file), 'utf8');
      for (const entry of parsers[tool](stdout)) {
        if (data[tool][entry.scenario]) data[tool][entry.scenario].push(entry.durationMs);
      }
    }
  }

  const width = 860;
  const leftPad = 118;
  const rightPad = 90;
  const topPad = 60;
  const scenarioGroupHeight = 96;
  const barHeight = 20;
  const chartWidth = width - leftPad - rightPad;
  const height = topPad + scenarioOrder.length * scenarioGroupHeight + 52;
  const maxMs = Math.max(...['playwright', 'cypress', 'selenium'].flatMap((tool) => scenarioOrder.map((s) => median(data[tool][s] || [0])))) * 1.12;

  const parts = [];
  parts.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" font-family="Segoe UI, Arial, sans-serif">`);
  parts.push(`<rect width="${width}" height="${height}" fill="#ffffff"/>`);
  parts.push(`<text x="${leftPad}" y="30" font-size="16.5" font-weight="600" fill="#1a1a2e">Median per-spec duration by scenario at 1 worker (6 instances per tool-scenario)</text>`);

  const ticks = 4;
  for (let i = 0; i <= ticks; i += 1) {
    const ms = (maxMs / ticks) * i;
    const x = leftPad + (chartWidth / ticks) * i;
    parts.push(`<line x1="${x}" y1="${topPad - 8}" x2="${x}" y2="${height - 40}" stroke="#e4e4ef" stroke-width="1"/>`);
    parts.push(`<text x="${x}" y="${height - 24}" font-size="11" fill="#666677" text-anchor="middle">${(ms / 1000).toFixed(0)}s</text>`);
  }

  scenarioOrder.forEach((scenario, groupIndex) => {
    const groupY = topPad + groupIndex * scenarioGroupHeight;
    parts.push(`<text x="${leftPad - 12}" y="${groupY + 34}" font-size="12.5" fill="#333344" text-anchor="end" font-weight="600">${escapeXml(scenarioLabels[scenario])}</text>`);
    ['playwright', 'cypress', 'selenium'].forEach((tool, toolIndex) => {
      const values = data[tool][scenario];
      if (!values.length) return;
      const med = median(values);
      const barY = groupY + toolIndex * (barHeight + 5);
      const barWidth = Math.max(2, (med / maxMs) * chartWidth);
      parts.push(`<rect x="${leftPad}" y="${barY}" width="${barWidth.toFixed(1)}" height="${barHeight}" rx="3" fill="${colors[tool]}"/>`);
      parts.push(`<text x="${leftPad + 6}" y="${barY + 14}" font-size="10.5" fill="#ffffff" font-weight="600">${escapeXml(tool)}</text>`);
      const label = `${seconds(med)}s`;
      const lx = leftPad + barWidth + 7;
      parts.push(`<text x="${lx}" y="${barY + 14}" font-size="11.5" fill="#333344">${label}</text>`);
    });
  });
  parts.push(`<text x="${leftPad + chartWidth / 2}" y="${height - 6}" font-size="11.5" fill="#666677" text-anchor="middle">Lower is better, test-body medians from the canonical benchmark runs (1 worker, 3 reps). Selenium includes driver launch: its runner has no separate test boundary.</text>`);
  parts.push('</svg>');
  return parts.join('\n');
}

await mkdir(path.join(root, outDir), { recursive: true });
const written = [];
try {
  const timeline = await timelineChart();
  await writeFile(path.join(root, outDir, 'benchmark-timeline.svg'), timeline);
  written.push('benchmark-timeline.svg');
} catch (error) {
  console.log(`skipping timeline chart: ${error.message}`);
}
const scenarios = await scenarioChart();
await writeFile(path.join(root, outDir, 'benchmark-scenarios.svg'), scenarios);
written.push('benchmark-scenarios.svg');
console.log(`wrote ${written.map((f) => path.join(outDir, f)).join(' and ')}`);
