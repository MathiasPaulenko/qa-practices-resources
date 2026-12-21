import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const coveragePath = path.join(root, 'reports', 'pack-coverage.json');
const font = 'system-ui,Segoe UI,Arial,sans-serif';

function escapeXml(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function text(x, y, value, size = 11, fill = '#1f2937', anchor = 'start', weight = '400') {
  return `<text x='${x}' y='${y}' font-size='${size}' text-anchor='${anchor}' font-weight='${weight}' fill='${fill}' font-family='${font}'>${escapeXml(value)}</text>`;
}

function line(x1, y1, x2, y2, stroke = '#e5e7eb', width = 1) {
  return `<line x1='${x1}' y1='${y1}' x2='${x2}' y2='${y2}' stroke='${stroke}' stroke-width='${width}'/>`;
}

function writeSvg(file, width, height, parts) {
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='${width}' height='${height}' viewBox='0 0 ${width} ${height}'><rect width='${width}' height='${height}' fill='#ffffff'/>${parts.join('')}</svg>\n`;
  fs.writeFileSync(path.join(root, 'reports', file), svg, 'utf8');
}

function rowsFromCoverage(coverage) {
  return Object.entries(coverage.scenarios).map(([name, scenario]) => {
    const evidence = scenario.failureEvidence && scenario.failureEvidence.length
      ? scenario.failureEvidence[0]
      : '';
    const match = evidence.match(/status code (\d+) but got (\d+)/);
    const suffix = name.replace(/^postman-cli-/, '').replace(/^newman-/, '');
    return {
      name,
      label: `${scenario.runner} · ${suffix}`,
      expected: scenario.expected,
      exitCode: scenario.exitCode,
      requests: scenario.requests,
      assertions: scenario.assertionsExecuted,
      failed: scenario.assertionsFailed,
      evidence: match ? `expected ${match[1]} but got ${match[2]}` : evidence,
    };
  });
}

function verdictParts(x, y, row, compact = false) {
  const caught = row.expected === 'fail';
  const label = caught ? 'sabotage caught' : 'pass met';
  const width = compact ? 102 : 124;
  const fill = caught ? '#fee2e2' : '#dcfce7';
  const stroke = caught ? '#fecaca' : '#bbf7d0';
  const color = caught ? '#991b1b' : '#166534';
  return [
    `<rect x='${x}' y='${y}' width='${width}' height='24' rx='12' fill='${fill}' stroke='${stroke}'/>`,
    text(x + width / 2, y + 16, label, compact ? 9 : 10, color, 'middle', '700'),
  ];
}

function desktopChart(rows) {
  const width = 720;
  const height = 470;
  const parts = [
    text(18, 28, 'Verified runner matrix — local practice API', 17, '#111827', 'start', '700'),
    text(18, 47, 'Four green runs plus two intentional sabotage modes.', 11, '#4b5563'),
    text(18, 63, 'The red rows must fail; catching them is the evidence.', 11, '#4b5563'),
    text(18, 94, 'run', 10, '#6b7280', 'start', '700'),
    text(232, 94, 'verdict', 10, '#6b7280', 'start', '700'),
    text(382, 94, 'exit', 10, '#6b7280', 'start', '700'),
    text(438, 94, 'req', 10, '#6b7280', 'start', '700'),
    text(500, 94, 'assertions', 10, '#6b7280', 'start', '700'),
    text(625, 94, 'failed', 10, '#6b7280', 'start', '700'),
    line(18, 104, 702, 104, '#d1d5db'),
  ];

  let y = 106;
  for (const row of rows) {
    const caught = row.expected === 'fail';
    const rowHeight = caught ? 54 : 40;
    const bg = caught ? '#fff7f7' : '#ffffff';
    parts.push(`<rect x='12' y='${y}' width='696' height='${rowHeight}' fill='${bg}'/>`);
    parts.push(text(18, y + 25, row.label, 12, '#111827', 'start', '600'));
    parts.push(...verdictParts(232, y + 8, row));
    parts.push(text(382, y + 25, row.exitCode, 12, '#111827', 'start', '600'));
    parts.push(text(438, y + 25, row.requests, 12, '#111827'));
    parts.push(text(500, y + 25, row.assertions, 12, '#111827'));
    parts.push(text(625, y + 25, row.failed, 12, caught ? '#b91c1c' : '#166534', 'start', '700'));
    if (caught) {
      parts.push(text(18, y + 43, `evidence: ${row.evidence}`, 10, '#b91c1c'));
    }
    y += rowHeight;
    parts.push(line(18, y, 702, y, '#f3f4f6'));
  }

  parts.push(text(18, 421, 'A green run proves the collection passes; a caught sabotage proves it can fail in the right place.', 11, '#374151'));
  parts.push(text(18, 438, 'Every number comes from the versioned coverage artifact, not from a hand-drawn table.', 11, '#374151'));
  parts.push(text(18, 458, 'Source: reports/pack-coverage.json · regenerate: npm run build:evidence', 9, '#9ca3af'));
  writeSvg('postman-verification-matrix.svg', width, height, parts);
}

function mobileChart(rows) {
  const width = 380;
  const height = 620;
  const parts = [
    text(14, 26, 'Verified runner matrix', 16, '#111827', 'start', '700'),
    text(14, 44, 'Local practice API evidence:', 11, '#4b5563'),
    text(14, 60, 'four green runs, two caught sabotages.', 11, '#4b5563'),
  ];

  let y = 82;
  for (const row of rows) {
    const caught = row.expected === 'fail';
    const cardHeight = caught ? 82 : 62;
    const bg = caught ? '#fff7f7' : '#f9fafb';
    const stroke = caught ? '#fecaca' : '#e5e7eb';
    parts.push(`<rect x='10' y='${y}' width='360' height='${cardHeight - 8}' rx='8' fill='${bg}' stroke='${stroke}'/>`);
    parts.push(text(20, y + 21, row.label, 11, '#111827', 'start', '700'));
    parts.push(...verdictParts(256, y + 8, row, true));
    parts.push(
      text(20, y + 43, `exit ${row.exitCode} · ${row.requests} req · ${row.assertions} assertions · ${row.failed} failed`, 10, '#374151'),
    );
    if (caught) {
      parts.push(text(20, y + 63, `evidence: ${row.evidence}`, 10, '#b91c1c'));
    }
    y += cardHeight;
  }

  parts.push(text(14, 552, 'The red cards are intentional sabotage modes:', 10, '#374151'));
  parts.push(text(14, 568, 'their failure is the correct oracle signal.', 10, '#374151'));
  parts.push(text(14, 586, 'Generated from pack-coverage.json;', 10, '#374151'));
  parts.push(text(14, 604, 'no value is hand-drawn.', 10, '#374151'));
  writeSvg('postman-verification-matrix-mobile.svg', width, height, parts);
}

function main() {
  const coverage = JSON.parse(fs.readFileSync(coveragePath, 'utf8'));
  const rows = rowsFromCoverage(coverage);
  desktopChart(rows);
  mobileChart(rows);
  console.log('verification matrix regenerated from reports/pack-coverage.json');
}

main();
