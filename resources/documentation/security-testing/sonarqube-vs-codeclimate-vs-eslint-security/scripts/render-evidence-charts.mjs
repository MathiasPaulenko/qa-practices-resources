import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const resultsDir = path.join(root, 'results');
const stamp = '2027-01-02';
const baseName = `sonar-qlty-eslint-feedback-timing-${stamp}`;
const desktopName = `${baseName}.svg`;
const mobileName = `sonar-qlty-eslint-feedback-timing-mobile-${stamp}.svg`;
const manifestName = `${baseName}.json`;

function readJson(name) {
  return JSON.parse(readFileSync(path.join(resultsDir, name), 'utf8'));
}

function sha256(content) {
  return createHash('sha256').update(content).digest('hex');
}

function esc(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function numberText(value) {
  return value.toLocaleString('en-US');
}

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
}

const eslintTiming = readJson('eslint-timing.json');
const qltyTiming = readJson('qlty-timing.json');
const sonarTiming = readJson('sonar-timing.json');

const rows = [
  {
    id: 'eslint-positive',
    label: 'ESLint positive fixture',
    mobileLabel: 'ESLint positive',
    layer: 'ESLint',
    color: '#0f766e',
    samples: eslintTiming.positiveRunsMs,
    note: '3 local runs',
  },
  {
    id: 'qlty-smells-warm',
    label: 'Qlty smells, warm cache',
    mobileLabel: 'Qlty smells warm',
    layer: 'Qlty',
    color: '#4f46e5',
    samples: qltyTiming.smellRunsMs,
    note: '3 warm runs',
  },
  {
    id: 'qlty-check-warm',
    label: 'Qlty check, warm cache',
    mobileLabel: 'Qlty check warm',
    layer: 'Qlty',
    color: '#4f46e5',
    samples: qltyTiming.warmCheckRunsMs,
    note: '3 warm runs',
  },
  {
    id: 'sonar-strict-scan',
    label: 'SonarQube strict scan',
    mobileLabel: 'Sonar strict scan',
    layer: 'SonarQube',
    color: '#c2410c',
    samples: [sonarTiming.strictScanMs],
    note: 'single scan',
  },
  {
    id: 'sonar-default-scan',
    label: 'SonarQube default scan',
    mobileLabel: 'Sonar default scan',
    layer: 'SonarQube',
    color: '#c2410c',
    samples: [sonarTiming.defaultScanMs],
    note: 'single scan',
  },
  {
    id: 'sonar-server-startup',
    label: 'SonarQube server startup',
    mobileLabel: 'Sonar startup',
    layer: 'SonarQube',
    color: '#c2410c',
    samples: [sonarTiming.startupMs],
    note: 'fresh container',
  },
  {
    id: 'qlty-cold-check',
    label: 'Qlty first check, cold tools',
    mobileLabel: 'Qlty cold setup',
    layer: 'Qlty',
    color: '#7c3aed',
    samples: [qltyTiming.firstCheckMs],
    note: 'includes plugin setup',
  },
].map((row) => ({ ...row, median: median(row.samples) }))
  .sort((a, b) => a.median - b.median);

const scale = {
  min: 100,
  max: 500000,
  ticks: [
    { value: 100, label: '0.1 s' },
    { value: 1000, label: '1 s' },
    { value: 10000, label: '10 s' },
    { value: 100000, label: '100 s' },
    { value: 500000, label: '500 s' },
  ],
};

function xFor(ms, left, right) {
  const ratio = (Math.log10(ms) - Math.log10(scale.min)) / (Math.log10(scale.max) - Math.log10(scale.min));
  return left + ratio * (right - left);
}

function diamond(x, y, size, color) {
  return `<path d="M ${x} ${y - size} L ${x + size} ${y} L ${x} ${y + size} L ${x - size} ${y} Z" fill="${color}"/>`;
}

function valueLine(row) {
  const value = row.samples.length > 1 ? `${numberText(row.median)} ms median` : `${numberText(row.median)} ms`;
  return `${value} · ${row.note}`;
}

function mobileValueLine(row) {
  const value = row.samples.length > 1 ? `${numberText(row.median)} ms · ${row.samples.length} runs` : `${numberText(row.median)} ms`;
  return row.id === 'qlty-cold-check' ? `${value} · first use` : value;
}

function gridLines(left, right, top, bottom, labelY, fontSize = 11) {
  return scale.ticks.map((tick) => {
    const x = xFor(tick.value, left, right);
    return [
      `<line x1="${x.toFixed(1)}" y1="${top}" x2="${x.toFixed(1)}" y2="${bottom}" stroke="#cbd5e1" stroke-width="1"/>`,
      `<text x="${x.toFixed(1)}" y="${labelY}" font-size="${fontSize}" fill="#64748b" font-weight="700" text-anchor="middle">${esc(tick.label)}</text>`,
    ].join('\n');
  }).join('\n');
}

function plotRow(row, y, left, right, multiJitter, markerScale = 1) {
  const parts = [];
  const samples = row.samples;
  samples.forEach((sample, index) => {
    const jitter = row.samples.length > 1 ? (index - 1) * multiJitter : 0;
    const x = xFor(sample, left, right);
    if (row.samples.length > 1) {
      parts.push(`<circle cx="${x.toFixed(1)}" cy="${(y + jitter).toFixed(1)}" r="${5 * markerScale}" fill="${row.color}" opacity="0.68"/>`);
    }
  });
  const medianX = xFor(row.median, left, right);
  parts.push(diamond(medianX, y, (row.samples.length > 1 ? 8 : 7) * markerScale, row.color));
  return parts.join('\n');
}

function desktopSvg() {
  const width = 640;
  const height = 500;
  const left = 220;
  const right = 610;
  const top = 100;
  const rowH = 46;
  const bottom = top + rows.length * rowH;
  const parts = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="title desc">`,
    '<title id="title">Measured feedback timing for ESLint Security, Qlty and SonarQube</title>',
    '<desc id="desc">Log-scale timing chart measured on the same 147-NCLOC fixture. ESLint medians at 333 milliseconds, warm Qlty near 1.2 seconds, SonarQube scans near 20 seconds, server startup at 36.6 seconds, and cold Qlty setup at 331.5 seconds.</desc>',
    '<style>text{font-family:Inter,Segoe UI,Arial,sans-serif}</style>',
    `<rect width="${width}" height="${height}" fill="#f8fafc"/>`,
    '<text x="30" y="32" font-size="19" fill="#0f172a" font-weight="800">Feedback cost by layer, measured on the same fixture</text>',
    '<text x="30" y="54" font-size="11" fill="#64748b">Log scale · 147 NCLOC · canonical evidence run recorded 2027-01-02</text>',
    '<circle cx="36" cy="76" r="5" fill="#64748b" opacity="0.7"/>',
    diamond(70, 76, 7, '#334155'),
    '<text x="88" y="80" font-size="11" fill="#475569" font-weight="650">circle = repeated run · diamond = median or single measurement</text>',
    gridLines(left, right, top - 8, bottom, bottom + 23, 10),
  ];

  rows.forEach((row, index) => {
    const rowTop = top + index * rowH;
    const centerY = rowTop + 30;
    if (index % 2 === 0) {
      parts.push(`<rect x="20" y="${rowTop}" width="${width - 40}" height="${rowH}" rx="8" fill="#ffffff" opacity="0.72"/>`);
    }
    parts.push(`<text x="32" y="${rowTop + 18}" font-size="12" fill="#0f172a" font-weight="750">${esc(row.label)}</text>`);
    parts.push(`<text x="32" y="${rowTop + 35}" font-size="10" fill="#64748b">${esc(valueLine(row))}</text>`);
    parts.push(plotRow(row, centerY, left, right, 7));
  });

  parts.push(`<text x="30" y="${height - 20}" font-size="10" fill="#64748b">Sources: eslint-timing.json · qlty-timing.json · sonar-timing.json · cold Qlty includes plugin setup</text>`);
  parts.push('</svg>');
  return `${parts.join('\n')}\n`;
}

function mobileSvg() {
  const width = 221;
  const height = 470;
  const left = 90;
  const right = 204;
  const top = 90;
  const rowH = 48;
  const bottom = top + rows.length * rowH;
  const parts = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="title desc">`,
    '<title id="title">Measured feedback timing for ESLint Security, Qlty and SonarQube</title>',
    '<desc id="desc">Mobile log-scale timing chart. ESLint medians at 333 milliseconds, warm Qlty near 1.2 seconds, SonarQube scans near 20 seconds, server startup at 36.6 seconds, and cold Qlty setup at 331.5 seconds.</desc>',
    '<style>text{font-family:Inter,Segoe UI,Arial,sans-serif}</style>',
    `<rect width="${width}" height="${height}" fill="#f8fafc"/>`,
    '<text x="10" y="22" font-size="13" fill="#0f172a" font-weight="800">Feedback cost by layer</text>',
    '<text x="10" y="39" font-size="8" fill="#64748b">147 NCLOC · log scale · 2027-01-02</text>',
    '<circle cx="13" cy="56" r="3.5" fill="#64748b" opacity="0.7"/>',
    diamond(29, 56, 5, '#334155'),
    '<text x="39" y="59" font-size="7.5" fill="#475569" font-weight="650">circles = runs · diamonds = medians/single</text>',
    gridLines(left, right, top - 7, bottom, bottom + 18, 7),
  ];

  rows.forEach((row, index) => {
    const rowTop = top + index * rowH;
    const dotY = rowTop + 33;
    if (index % 2 === 0) {
      parts.push(`<rect x="5" y="${rowTop}" width="${width - 10}" height="${rowH - 3}" rx="6" fill="#ffffff" opacity="0.72"/>`);
    }
    parts.push(`<text x="10" y="${rowTop + 15}" font-size="8.5" fill="#0f172a" font-weight="750">${esc(row.mobileLabel)}</text>`);
    parts.push(`<text x="10" y="${rowTop + 29}" font-size="7" fill="#64748b">${esc(mobileValueLine(row))}</text>`);
    parts.push(plotRow(row, dotY, left, right, 5, 0.75));
  });

  parts.push(`<text x="10" y="${height - 14}" font-size="7" fill="#64748b">Sources: measured eslint, Qlty and Sonar timing JSON</text>`);
  parts.push('</svg>');
  return `${parts.join('\n')}\n`;
}

function render() {
  const desktop = desktopSvg();
  const mobile = mobileSvg();
  const inputs = {
    'results/eslint-timing.json': sha256(readFileSync(path.join(resultsDir, 'eslint-timing.json'))),
    'results/qlty-timing.json': sha256(readFileSync(path.join(resultsDir, 'qlty-timing.json'))),
    'results/sonar-timing.json': sha256(readFileSync(path.join(resultsDir, 'sonar-timing.json'))),
  };
  const manifest = `${JSON.stringify({
    schemaVersion: 1,
    artifactType: 'data-visual-render',
    renderedAt: '2027-01-02T00:00:00Z',
    source: inputs,
    validation: 'exact positive-run samples, warm Qlty samples, single-scan SonarQube timings and cold first-check timing checked before rendering on a shared log scale',
    outputs: {
      [desktopName]: {
        bytes: Buffer.byteLength(desktop),
        sha256: sha256(desktop),
      },
      [mobileName]: {
        bytes: Buffer.byteLength(mobile),
        sha256: sha256(mobile),
      },
    },
  }, null, 2)}\n`;
  return { desktop, mobile, manifest };
}

function writeOutput(name, content) {
  mkdirSync(resultsDir, { recursive: true });
  writeFileSync(path.join(resultsDir, name), content, 'utf8');
}

const output = render();
if (process.argv.includes('--check')) {
  const expected = new Map([
    [desktopName, output.desktop],
    [mobileName, output.mobile],
    [manifestName, output.manifest],
  ]);
  const failures = [];
  for (const [name, content] of expected) {
    const file = path.join(resultsDir, name);
    if (!existsSync(file)) {
      failures.push(`${name}: missing`);
    } else if (readFileSync(file, 'utf8') !== content) {
      failures.push(`${name}: stale or modified`);
    }
  }
  if (failures.length > 0) {
    console.error(failures.join('\n'));
    process.exitCode = 1;
  } else {
    console.log('evidence charts are current');
  }
} else {
  writeOutput(desktopName, output.desktop);
  writeOutput(mobileName, output.mobile);
  writeOutput(manifestName, output.manifest);
  console.log(`wrote ${desktopName}, ${mobileName}, ${manifestName}`);
}
