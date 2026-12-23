import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const reportsDir = path.join(root, 'reports');
const chartsDir = path.join(reportsDir, 'charts');
mkdirSync(chartsDir, { recursive: true });

const colors = {
  closed: '#d97706',
  open: '#2563eb',
  latency: '#2563eb',
  retained: '#d97706',
  text: '#111827',
  muted: '#6b7280',
  grid: '#e5e7eb',
  axis: '#9ca3af',
  background: '#ffffff',
};

function readCsvRows(relativePath) {
  const file = path.join(root, relativePath);
  if (!existsSync(file)) {
    throw new Error(`missing measured time series: ${relativePath}`);
  }
  const [headerLine, ...lines] = readFileSync(file, 'utf8').trim().split(/\r?\n/);
  const headers = headerLine.split(',');
  return lines.filter(Boolean).map((line) => Object.fromEntries(
    line.split(',').map((value, index) => [headers[index], Number(value)]),
  ));
}

function readJson(relativePath) {
  const file = path.join(root, relativePath);
  if (!existsSync(file)) {
    throw new Error(`missing measured artifact: ${relativePath}`);
  }
  return JSON.parse(readFileSync(file, 'utf8'));
}

function maxOf(rows, key) {
  return rows.reduce((maximum, row) => Math.max(maximum, row[key] || 0), 0);
}

function niceStep(rawStep) {
  if (rawStep <= 0) return 1;
  const power = 10 ** Math.floor(Math.log10(rawStep));
  const normalized = rawStep / power;
  if (normalized <= 1) return power;
  if (normalized <= 2) return 2 * power;
  if (normalized <= 5) return 5 * power;
  return 10 * power;
}

function ticksFor(maxValue, targetCount = 5) {
  const step = niceStep(maxValue / targetCount);
  const roundedMax = Math.ceil(maxValue / step) * step;
  const ticks = [];
  for (let value = 0; value <= roundedMax + step / 2; value += step) {
    ticks.push(Number(value.toFixed(2)));
  }
  return { ticks, max: roundedMax };
}

function fixed(value, digits = 1) {
  return Number(value).toFixed(digits).replace(/\.0$/, '');
}

function linePath(rows, key, xFor, yFor) {
  return rows
    .map((row, index) => `${index === 0 ? 'M' : 'L'}${fixed(xFor(row.second), 2)},${fixed(yFor(row[key] || 0), 2)}`)
    .join(' ');
}

function stateLinePath(samples, key, xFor, yFor) {
  return samples
    .map((row, index) => `${index === 0 ? 'M' : 'L'}${fixed(xFor(row.second), 2)},${fixed(yFor(row[key] || 0), 2)}`)
    .join(' ');
}

function areaPath(samples, key, xFor, yFor, baseline) {
  const line = stateLinePath(samples, key, xFor, yFor);
  const last = samples.at(-1);
  const first = samples[0];
  return `${line} L${fixed(xFor(last.second), 2)},${fixed(baseline, 2)} L${fixed(xFor(first.second), 2)},${fixed(baseline, 2)} Z`;
}

function svgRoot({ width, height, title, description, body }) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="chart-title chart-desc" font-family="Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif">
<title id="chart-title">${title}</title>
<desc id="chart-desc">${description}</desc>
<rect width="${width}" height="${height}" fill="${colors.background}"/>
${body}
</svg>
`;
}

function legend(items, x, y, compact = false) {
  const parts = [];
  let cursor = x;
  for (const item of items) {
    parts.push(`<line x1="${cursor}" y1="${y}" x2="${cursor + 24}" y2="${y}" stroke="${item.color}" stroke-width="3" stroke-linecap="round"/>`);
    parts.push(`<text x="${cursor + 30}" y="${y + 4}" font-size="${compact ? 11 : 12}" fill="${colors.text}">${item.label}</text>`);
    cursor += compact ? 118 : 142;
  }
  return parts.join('\n');
}

function workloadPanel({ rowsBySeries, top, left, width, height, key, label, unit, maxX, mobile }) {
  const maximumValue = Math.max(...rowsBySeries.map((series) => maxOf(series.rows, key)), 1);
  const { ticks, max } = ticksFor(maximumValue * 1.12, mobile ? 4 : 5);
  const xFor = (value) => left + (value / maxX) * width;
  const yFor = (value) => top + height - (value / max) * height;
  const parts = [];

  parts.push(`<text x="${left}" y="${top - 12}" font-size="${mobile ? 13 : 14}" font-weight="700" fill="${colors.text}">${label}</text>`);
  for (const tick of ticks) {
    const y = yFor(tick);
    parts.push(`<line x1="${left}" y1="${fixed(y, 2)}" x2="${left + width}" y2="${fixed(y, 2)}" stroke="${colors.grid}" stroke-width="1"/>`);
    parts.push(`<text x="${left - 8}" y="${fixed(y + 4, 2)}" text-anchor="end" font-size="${mobile ? 10.5 : 11.5}" fill="${colors.muted}">${fixed(tick)}</text>`);
  }
  parts.push(`<line x1="${left}" y1="${top}" x2="${left}" y2="${top + height}" stroke="${colors.axis}"/>`);
  parts.push(`<line x1="${left}" y1="${top + height}" x2="${left + width}" y2="${top + height}" stroke="${colors.axis}"/>`);

  const degradationX = xFor(5);
  parts.push(`<line x1="${fixed(degradationX, 2)}" y1="${top}" x2="${fixed(degradationX, 2)}" y2="${top + height}" stroke="${colors.muted}" stroke-width="1.2" stroke-dasharray="4 4" opacity="0.75"/>`);

  for (const series of rowsBySeries) {
    parts.push(`<path d="${linePath(series.rows, key, xFor, yFor)}" fill="none" stroke="${series.color}" stroke-width="${mobile ? 2.4 : 2.8}" stroke-linejoin="round" stroke-linecap="round"/>`);
  }

  if (unit) {
    parts.push(`<text x="${left + width}" y="${top - 12}" text-anchor="end" font-size="${mobile ? 10.5 : 11.5}" fill="${colors.muted}">${unit}</text>`);
  }
  return parts.join('\n');
}

function renderWorkloadChart({ mobile = false } = {}) {
  const closedRows = readCsvRows('reports/timeseries/closed-workload.csv');
  const openRows = readCsvRows('reports/timeseries/open-workload.csv');
  const width = mobile ? 380 : 760;
  const height = mobile ? 620 : 460;
  const left = mobile ? 48 : 64;
  const right = mobile ? 18 : 28;
  const chartWidth = width - left - right;
  const panelHeight = mobile ? 170 : 124;
  const firstTop = mobile ? 118 : 102;
  const secondTop = mobile ? 360 : 278;
  const maxX = Math.ceil(Math.max(maxOf(closedRows, 'second'), maxOf(openRows, 'second')));
  const rowsBySeries = [
    { label: 'Closed model', color: colors.closed, rows: closedRows },
    { label: 'Open model', color: colors.open, rows: openRows },
  ];
  const xFor = (value) => left + (value / maxX) * chartWidth;
  const xTickValues = ticksFor(maxX, mobile ? 4 : 7).ticks.filter((tick) => tick <= maxX);
  const parts = [];

  const titleX = mobile ? 20 : left;
  parts.push(`<text x="${titleX}" y="${mobile ? 26 : 30}" font-size="${mobile ? 16 : 19}" font-weight="750" fill="${colors.text}">${mobile ? 'Closed vs open workload degradation' : 'Closed vs open workload under the same degrading API'}</text>`);
  if (mobile) {
    parts.push(`<text x="${titleX}" y="45" font-size="11" fill="${colors.muted}">Measured per second from k6 v2.4.0 JSON output.</text>`);
    parts.push(`<text x="${titleX}" y="61" font-size="11" fill="${colors.muted}">The degradation profile starts at second 5.</text>`);
  } else {
    parts.push(`<text x="${titleX}" y="51" font-size="12.5" fill="${colors.muted}">Measured per second from k6 v2.4.0 JSON output; the degradation profile starts at second 5.</text>`);
  }
  parts.push(legend(rowsBySeries, titleX, mobile ? 86 : 72, mobile));

  parts.push(workloadPanel({
    rowsBySeries,
    top: firstTop,
    left,
    width: chartWidth,
    height: panelHeight,
    key: 'iterations',
    label: 'Iterations completed per second',
    unit: 'iterations/s',
    maxX,
    mobile,
  }));
  parts.push(workloadPanel({
    rowsBySeries,
    top: secondTop,
    left,
    width: chartWidth,
    height: panelHeight,
    key: 'vus_max',
    label: 'Concurrent VUs observed',
    unit: 'VUs',
    maxX,
    mobile,
  }));

  const bottomAxisY = secondTop + panelHeight;
  for (const tick of xTickValues) {
    const x = xFor(tick);
    parts.push(`<line x1="${fixed(x, 2)}" y1="${bottomAxisY}" x2="${fixed(x, 2)}" y2="${bottomAxisY + 5}" stroke="${colors.axis}"/>`);
    parts.push(`<text x="${fixed(x, 2)}" y="${bottomAxisY + 20}" text-anchor="middle" font-size="${mobile ? 10.5 : 11.5}" fill="${colors.muted}">${fixed(tick)}</text>`);
  }
  parts.push(`<text x="${left + chartWidth / 2}" y="${bottomAxisY + (mobile ? 42 : 38)}" text-anchor="middle" font-size="${mobile ? 11.5 : 12}" fill="${colors.muted}">seconds after the first measured journey request</text>`);
  if (mobile) {
    parts.push(`<text x="20" y="${height - 28}" font-size="10" fill="${colors.muted}">Source: reports/timeseries/closed-workload.csv</text>`);
    parts.push(`<text x="20" y="${height - 12}" font-size="10" fill="${colors.muted}">and open-workload.csv. Closed VUs are fixed; open VUs grow.</text>`);
  } else {
    parts.push(`<text x="${left}" y="${height - 10}" font-size="10.5" fill="${colors.muted}">Source: reports/timeseries/closed-workload.csv and open-workload.csv. The closed pool cannot add VUs; the open model does.</text>`);
  }

  return svgRoot({
    width,
    height,
    title: 'Closed versus open k6 workload measured under API degradation',
    description: 'Two measured panels compare completed iterations per second and concurrent virtual users. The closed model loses throughput after degradation starts, while the open model keeps arrival pressure by using more VUs.',
    body: parts.join('\n'),
  });
}

function renderSoakChart({ mobile = false } = {}) {
  const soakRows = readCsvRows('reports/timeseries/soak.csv');
  const soakState = readJson('reports/soak-state-series.json');
  const samples = soakState.samples.map((sample) => ({
    second: sample.second,
    retainedKiB: sample.retainedBytes / 1024,
    retainedBytes: sample.retainedBytes,
  }));
  if (!samples.length) {
    throw new Error('soak-state-series.json has no samples');
  }

  const width = mobile ? 380 : 760;
  const height = mobile ? 500 : 430;
  const left = mobile ? 50 : 64;
  const right = mobile ? 54 : 72;
  const top = mobile ? 116 : 102;
  const chartWidth = width - left - right;
  const chartHeight = mobile ? 300 : 238;
  const bottom = top + chartHeight;
  const maxX = Math.ceil(Math.max(maxOf(soakRows, 'second'), ...samples.map((sample) => sample.second)));
  const latencyScale = ticksFor(maxOf(soakRows, 'journey_duration_avg_ms') * 1.15, mobile ? 4 : 5);
  const retainedScale = ticksFor(maxOf(samples, 'retainedKiB') * 1.12, mobile ? 4 : 5);
  const xFor = (value) => left + (value / maxX) * chartWidth;
  const latencyYFor = (value) => bottom - (value / latencyScale.max) * chartHeight;
  const retainedYFor = (value) => bottom - (value / retainedScale.max) * chartHeight;
  const parts = [];

  const titleX = mobile ? 20 : left;
  parts.push(`<text x="${titleX}" y="${mobile ? 26 : 30}" font-size="${mobile ? 16 : 19}" font-weight="750" fill="${colors.text}">${mobile ? 'Soak canary: latency and retained state' : 'Soak canary: latency rises as retained state accumulates'}</text>`);
  if (mobile) {
    parts.push(`<text x="${titleX}" y="45" font-size="11" fill="${colors.muted}">Measured k6 journey latency correlated with server state.</text>`);
    parts.push(`<text x="${titleX}" y="61" font-size="11" fill="${colors.muted}">Retained bytes are sampled once per second.</text>`);
  } else {
    parts.push(`<text x="${titleX}" y="51" font-size="12.5" fill="${colors.muted}">Measured journey latency from k6 correlated with server-side retained bytes sampled once per second.</text>`);
  }
  parts.push(legend([
    { label: 'journey latency', color: colors.latency },
    { label: 'Retained bytes (KiB)', color: colors.retained },
  ], titleX, mobile ? 86 : 72, mobile));

  for (const tick of latencyScale.ticks) {
    const y = latencyYFor(tick);
    parts.push(`<line x1="${left}" y1="${fixed(y, 2)}" x2="${left + chartWidth}" y2="${fixed(y, 2)}" stroke="${colors.grid}"/>`);
    parts.push(`<text x="${left - 8}" y="${fixed(y + 4, 2)}" text-anchor="end" font-size="${mobile ? 10.5 : 11.5}" fill="${colors.latency}">${fixed(tick)}</text>`);
  }
  for (const tick of retainedScale.ticks) {
    const y = retainedYFor(tick);
    parts.push(`<text x="${left + chartWidth + 8}" y="${fixed(y + 4, 2)}" font-size="${mobile ? 10.5 : 11.5}" fill="${colors.retained}">${fixed(tick)}</text>`);
  }

  parts.push(`<line x1="${left}" y1="${top}" x2="${left}" y2="${bottom}" stroke="${colors.latency}"/>`);
  parts.push(`<line x1="${left + chartWidth}" y1="${top}" x2="${left + chartWidth}" y2="${bottom}" stroke="${colors.retained}"/>`);
  parts.push(`<line x1="${left}" y1="${bottom}" x2="${left + chartWidth}" y2="${bottom}" stroke="${colors.axis}"/>`);

  parts.push(`<path d="${areaPath(samples, 'retainedKiB', xFor, retainedYFor, bottom)}" fill="${colors.retained}" opacity="0.13"/>`);
  parts.push(`<path d="${linePath(soakRows, 'journey_duration_avg_ms', xFor, latencyYFor)}" fill="none" stroke="${colors.latency}" stroke-width="${mobile ? 2.4 : 2.8}" stroke-linejoin="round" stroke-linecap="round"/>`);
  parts.push(`<path d="${stateLinePath(samples, 'retainedKiB', xFor, retainedYFor)}" fill="none" stroke="${colors.retained}" stroke-width="${mobile ? 2.4 : 2.8}" stroke-linejoin="round" stroke-linecap="round"/>`);

  const finalSample = samples.at(-1);
  const finalLatency = soakRows.at(-1)?.journey_duration_avg_ms || 0;
  const labelX = Math.min(left + chartWidth - 8, xFor(finalSample.second) - 8);
  parts.push(`<text x="${fixed(labelX, 2)}" y="${top + 18}" text-anchor="end" font-size="${mobile ? 11 : 12}" font-weight="700" fill="${colors.retained}">final: ${Math.round(finalSample.retainedKiB).toLocaleString('en-US')} KiB retained</text>`);
  parts.push(`<text x="${fixed(labelX, 2)}" y="${top + 36}" text-anchor="end" font-size="${mobile ? 11 : 12}" fill="${colors.latency}">last-second journey avg: ${fixed(finalLatency)} ms</text>`);

  parts.push(`<text x="${left - 8}" y="${top - 12}" text-anchor="end" font-size="${mobile ? 10.5 : 11.5}" fill="${colors.latency}">ms</text>`);
  parts.push(`<text x="${left + chartWidth + 8}" y="${top - 12}" font-size="${mobile ? 10.5 : 11.5}" fill="${colors.retained}">KiB</text>`);

  const xTickValues = ticksFor(maxX, mobile ? 4 : 6).ticks.filter((tick) => tick <= maxX);
  for (const tick of xTickValues) {
    const x = xFor(tick);
    parts.push(`<line x1="${fixed(x, 2)}" y1="${bottom}" x2="${fixed(x, 2)}" y2="${bottom + 5}" stroke="${colors.axis}"/>`);
    parts.push(`<text x="${fixed(x, 2)}" y="${bottom + 20}" text-anchor="middle" font-size="${mobile ? 10.5 : 11.5}" fill="${colors.muted}">${fixed(tick)}</text>`);
  }
  parts.push(`<text x="${left + chartWidth / 2}" y="${bottom + (mobile ? 44 : 40)}" text-anchor="middle" font-size="${mobile ? 11.5 : 12}" fill="${colors.muted}">seconds after the first measured journey request</text>`);
  if (mobile) {
    parts.push(`<text x="20" y="${height - 28}" font-size="10" fill="${colors.muted}">Source: reports/timeseries/soak.csv</text>`);
    parts.push(`<text x="20" y="${height - 12}" font-size="10" fill="${colors.muted}">and reports/soak-state-series.json. Bytes are server-side.</text>`);
  } else {
    parts.push(`<text x="${left}" y="${height - 10}" font-size="10.5" fill="${colors.muted}">Source: reports/timeseries/soak.csv and reports/soak-state-series.json. Retained bytes are server-side measurements.</text>`);
  }

  return svgRoot({
    width,
    height,
    title: 'k6 soak canary correlating journey latency with retained server bytes',
    description: 'The measured journey latency line rises while the practice API retains more bytes in its leak profile, showing cumulative degradation that an end-of-run aggregate cannot explain by itself.',
    body: parts.join('\n'),
  });
}

const outputs = [
  ['closed-open-throughput.svg', renderWorkloadChart()],
  ['closed-open-throughput-mobile.svg', renderWorkloadChart({ mobile: true })],
  ['soak-leak-curve.svg', renderSoakChart()],
  ['soak-leak-curve-mobile.svg', renderSoakChart({ mobile: true })],
];

for (const [fileName, content] of outputs) {
  writeFileSync(path.join(chartsDir, fileName), content);
  console.log(`built reports/charts/${fileName} (${Buffer.byteLength(content)} bytes)`);
}
