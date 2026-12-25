import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const source = JSON.parse(readFileSync(join(root, 'matrix-source.json'), 'utf8'));

function csvCell(value) {
  const text = Array.isArray(value) ? value.join(' | ') : String(value ?? '');
  return `"${text.replaceAll('"', '""')}"`;
}

function markdownCell(value) {
  const text = Array.isArray(value) ? value.map((step, index) => `${index + 1}. ${step}`).join('<br>') : String(value ?? '');
  return text.replaceAll('|', '\\|');
}

const header = ['id', 'layer', 'execution', 'priority', 'scenario', 'preconditions', 'testData', 'steps', 'expected', 'automationNote'];
const csv = [header.join(',')]
  .concat(source.cases.map((testCase) => header.map((key) => csvCell(testCase[key])).join(',')))
  .join('\n') + '\n';

const layers = [...new Set(source.cases.map((testCase) => testCase.layer))];
const markdown = layers.map((layer) => {
  const rows = source.cases.filter((testCase) => testCase.layer === layer).map((testCase) => [
    `#### ${testCase.id}: ${testCase.scenario}`,
    '',
    '| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |',
    '|---|---|---|---|---|---|---|---|',
    `| ${testCase.id} | ${markdownCell(testCase.scenario)} | ${markdownCell(testCase.preconditions)} | ${markdownCell(testCase.testData)} | ${markdownCell(testCase.steps)} | ${markdownCell(testCase.expected)} | ${markdownCell(testCase.automationNote)} | ${testCase.priority} |`,
    '',
  ].join('\n'));
  return `### ${layer}\n\n${rows.join('\n')}`;
}).join('\n');

mkdirSync(join(root, 'generated'), { recursive: true });
writeFileSync(join(root, 'browser-back-button-history-test-cases.csv'), csv);
writeFileSync(join(root, 'browser-back-button-history-test-cases.json'), `${JSON.stringify(source, null, 2)}\n`);
writeFileSync(join(root, 'generated', 'test-case-tables.en.md'), `${markdown.trimEnd()}\n`);
console.log(`Generated ${source.cases.length} matrix rows across ${layers.length} layers`);
