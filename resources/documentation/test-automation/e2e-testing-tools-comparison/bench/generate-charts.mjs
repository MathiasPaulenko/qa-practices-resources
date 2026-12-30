import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const inputPath = process.argv.includes('--in') ? process.argv[process.argv.indexOf('--in') + 1] : 'results/local/benchmark-summary.json';
const outDir = process.argv.includes('--out') ? process.argv[process.argv.indexOf('--out') + 1] : 'results/local/charts';

const summary = JSON.parse(await readFile(path.join(root, inputPath), 'utf8'));

const colors = {
  playwright: '#2ead33',
  cypress: '#6c5ce7',
  selenium: '#e74c3c'
};
const workerAlpha = { 1: 'ff', 4: '99' };

function friendlyOs(os) {
  return os.replace('Windows_NT 10.0', 'Windows 11').replace('Darwin', 'macOS').replace('Linux', 'Linux');
}

function escapeXml(value) {
  return String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

function seconds(ms) {
  return (ms / 1000).toFixed(1);
}

function barChart({ title, rows, maxValue, xLabel, formatTick = (ms) => `${seconds(ms)}s` }) {
  const width = 860;
  const leftPad = 150;
  const rowHeight = 34;
  const topPad = 56;
  const height = topPad + rows.length * rowHeight + 48;
  const chartWidth = width - leftPad - 90;
  const parts = [];
  parts.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" font-family="Segoe UI, Arial, sans-serif">`);
  parts.push(`<rect width="${width}" height="${height}" fill="#ffffff"/>`);
  parts.push(`<text x="${leftPad}" y="28" font-size="17" font-weight="600" fill="#1a1a2e">${escapeXml(title)}</text>`);
  const ticks = 4;
  for (let i = 0; i <= ticks; i += 1) {
    const value = (maxValue / ticks) * i;
    const x = leftPad + (chartWidth / ticks) * i;
    parts.push(`<line x1="${x}" y1="${topPad - 8}" x2="${x}" y2="${height - 40}" stroke="#e4e4ef" stroke-width="1"/>`);
    parts.push(`<text x="${x}" y="${height - 24}" font-size="11" fill="#666677" text-anchor="middle">${escapeXml(formatTick(value))}</text>`);
  }
  rows.forEach((row, index) => {
    const y = topPad + index * rowHeight;
    const barWidth = Math.max(2, (row.value / maxValue) * chartWidth);
    parts.push(`<text x="${leftPad - 10}" y="${y + 15}" font-size="12.5" fill="#333344" text-anchor="end">${escapeXml(row.label)}</text>`);
    parts.push(`<rect x="${leftPad}" y="${y}" width="${barWidth}" height="22" rx="3" fill="${row.color}"/>`);
    const approxTextWidth = row.text.length * 6.6;
    const outsideX = leftPad + barWidth + 8;
    if (outsideX + approxTextWidth > width - 8) {
      parts.push(`<text x="${leftPad + barWidth - 8}" y="${y + 15}" font-size="12" fill="#ffffff" text-anchor="end">${escapeXml(row.text)}</text>`);
    } else {
      parts.push(`<text x="${outsideX}" y="${y + 15}" font-size="12" fill="#333344">${escapeXml(row.text)}</text>`);
    }
  });
  parts.push(`<text x="${leftPad + chartWidth / 2}" y="${height - 6}" font-size="11.5" fill="#666677" text-anchor="middle">${escapeXml(xLabel)}</text>`);
  parts.push('</svg>');
  return parts.join('\n');
}

const aggregates = summary.aggregates;
const tools = [...new Set(aggregates.map((entry) => entry.tool))];
const workerConfigs = [...new Set(aggregates.map((entry) => entry.workers))].sort((a, b) => a - b);

const wallRows = [];
for (const tool of tools) {
  for (const workers of workerConfigs) {
    const entry = aggregates.find((item) => item.tool === tool && item.workers === workers);
    if (!entry) continue;
    wallRows.push({
      label: `${tool} · ${workers} worker${workers > 1 ? 's' : ''}`,
      value: entry.medianWallClockMs,
      color: (colors[tool] ?? '#4477aa') + (workerAlpha[workers] ?? 'ff'),
      text: `${seconds(entry.medianWallClockMs)}s median`
    });
  }
}
const maxWall = Math.max(...wallRows.map((row) => row.value)) * 1.08;
const wallChart = barChart({
  title: `Median wall-clock per full run (${summary.methodology.specInstancesPerRun} spec instances, ${friendlyOs(summary.environment.os)}, ${summary.environment.cpus} CPUs)`,
  rows: wallRows,
  maxValue: maxWall,
  xLabel: 'Lower is better. Same seeded scenarios in every tool, zero retries, headless Chrome.'
});

const speedRows = [];
for (const tool of tools) {
  const one = aggregates.find((item) => item.tool === tool && item.workers === 1);
  if (!one?.speedupVsOneWorker) continue;
  const entry = aggregates.find((item) => item.tool === tool && item.workers === Math.max(...workerConfigs));
  speedRows.push({
    label: tool,
    value: entry.speedupVsOneWorker,
    color: colors[tool] ?? '#4477aa',
    text: `${entry.speedupVsOneWorker}x speedup at ${Math.max(...workerConfigs)} workers`
  });
}
const maxSpeed = Math.max(...speedRows.map((row) => row.value)) * 1.08;
const speedChart = barChart({
  title: `Parallel speedup from 1 to ${Math.max(...workerConfigs)} workers (median wall-clock ratio)`,
  rows: speedRows,
  maxValue: maxSpeed,
  xLabel: `Higher is better. Ideal linear scaling at ${Math.max(...workerConfigs)} workers would be ${Math.max(...workerConfigs)}x.`,
  formatTick: (value) => `${value.toFixed(1)}x`
});

await mkdir(path.join(root, outDir), { recursive: true });
await writeFile(path.join(root, outDir, 'benchmark-wall-clock.svg'), wallChart);
await writeFile(path.join(root, outDir, 'benchmark-speedup.svg'), speedChart);
console.log(`wrote ${path.join(outDir, 'benchmark-wall-clock.svg')} and benchmark-speedup.svg`);
