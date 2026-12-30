import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { buildCsv } from './harness.mjs';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));

async function writeLanguageCsv(dataFile, outputFile) {
  const rows = JSON.parse(await fs.readFile(path.join(root, 'data', dataFile), 'utf8'));
  const output = buildCsv(rows);
  await fs.writeFile(path.join(root, 'csv', outputFile), output, 'utf8');
  process.stdout.write(`wrote csv/${outputFile} (${rows.length} rows)\n`);
}

await fs.mkdir(path.join(root, 'csv'), { recursive: true });
await writeLanguageCsv('checks.json', 'api-security-testing-checklist-owasp.csv');
await writeLanguageCsv('checks.es.json', 'api-security-testing-checklist-owasp.es.csv');
