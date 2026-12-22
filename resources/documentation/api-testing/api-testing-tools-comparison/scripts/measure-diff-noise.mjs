import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const results = path.join(root, 'results');

function git(args, cwd) {
  const result = spawnSync('git', args, { cwd, encoding: 'utf8' });
  if (result.status !== 0) {
    throw new Error(`git ${args.join(' ')} failed: ${result.stderr || result.stdout}`);
  }
  return result.stdout.trim();
}

function writeText(file, text) {
  fs.writeFileSync(file, text.replace(/\r\n/g, '\n'), 'utf8');
}

function replaceOnce(text, needle, replacement, file) {
  const occurrences = text.split(needle).length - 1;
  if (occurrences !== 1) {
    throw new Error(`${file}: expected one insertion point, found ${occurrences}`);
  }
  return text.replace(needle, replacement);
}

function copyFixture(kind, target) {
  if (kind === 'postman-v3') {
    fs.cpSync(path.join(root, 'postman', 'checkout-v3'), target, { recursive: true });
    return;
  }
  if (kind === 'bruno-opencollection') {
    fs.cpSync(path.join(root, 'bruno', 'checkout'), target, { recursive: true });
    return;
  }
  fs.mkdirSync(target, { recursive: true });
  if (kind === 'insomnia-v5') {
    fs.copyFileSync(path.join(root, 'insomnia', 'payfuse-checkout.collection.yaml'), path.join(target, 'payfuse-checkout.collection.yaml'));
    return;
  }
  if (kind === 'postman-v2-1-legacy') {
    fs.copyFileSync(path.join(root, 'legacy', 'postman-v2.1', 'checkout-contract.postman_collection.json'), path.join(target, 'checkout-contract.postman_collection.json'));
    return;
  }
  throw new Error(`unknown fixture kind ${kind}`);
}

function applyHeaderChange(kind, fixtureDir) {
  if (kind === 'postman-v3') {
    const files = fs.readdirSync(fixtureDir).filter((name) => name.endsWith('.request.yaml'));
    for (const name of files) {
      const file = path.join(fixtureDir, name);
      const text = fs.readFileSync(file, 'utf8');
      writeText(file, replaceOnce(
        text,
        '  Authorization: Bearer {{authToken}}\n',
        '  Authorization: Bearer {{authToken}}\n  X-Client-Version: \'2026.1\'\n',
        name,
      ));
    }
    return;
  }

  if (kind === 'bruno-opencollection') {
    const files = fs.readdirSync(fixtureDir).filter((name) => name.endsWith('.yml') && name !== 'opencollection.yml');
    for (const name of files) {
      const file = path.join(fixtureDir, name);
      const text = fs.readFileSync(file, 'utf8');
      writeText(file, replaceOnce(
        text,
        '    - name: Authorization\n      value: Bearer {{authToken}}\n',
        '    - name: Authorization\n      value: Bearer {{authToken}}\n    - name: X-Client-Version\n      value: \'2026.1\'\n',
        name,
      ));
    }
    return;
  }

  if (kind === 'insomnia-v5') {
    const file = path.join(fixtureDir, 'payfuse-checkout.collection.yaml');
    let text = fs.readFileSync(file, 'utf8');
    const needle = '      - name: Authorization\n        value: Bearer {{authToken}}\n';
    const replacement = '      - name: Authorization\n        value: Bearer {{authToken}}\n      - name: X-Client-Version\n        value: \'2026.1\'\n';
    const occurrences = text.split(needle).length - 1;
    if (occurrences !== 4) throw new Error(`insomnia fixture: expected four insertion points, found ${occurrences}`);
    text = text.split(needle).join(replacement);
    writeText(file, text);
    return;
  }

  if (kind === 'postman-v2-1-legacy') {
    const file = path.join(fixtureDir, 'checkout-contract.postman_collection.json');
    const collection = JSON.parse(fs.readFileSync(file, 'utf8'));
    for (const item of collection.item) {
      const headers = item.request.header;
      const index = headers.findIndex((header) => header.key === 'Authorization');
      if (index === -1) throw new Error(`${item.name}: missing Authorization header`);
      headers.splice(index + 1, 0, { key: 'X-Client-Version', value: '2026.1' });
    }
    writeText(file, `${JSON.stringify(collection, null, 2)}\n`);
    return;
  }

  throw new Error(`unknown fixture kind ${kind}`);
}

function parseNumstat(output) {
  if (!output) return [];
  return output.split('\n').filter(Boolean).map((line) => {
    const [added, deleted, ...fileParts] = line.split('\t');
    return {
      file: fileParts.join('\t'),
      linesAdded: Number(added),
      linesDeleted: Number(deleted),
    };
  });
}

function measure(kind, tempRoot) {
  const fixtureDir = path.join(tempRoot, kind);
  fs.mkdirSync(fixtureDir, { recursive: true });
  copyFixture(kind, fixtureDir);
  git(['init', '-q'], fixtureDir);
  git(['add', '-A'], fixtureDir);
  git(['-c', 'user.name=Diff Fixture', '-c', 'user.email=diff-fixture@localhost', 'commit', '-q', '-m', 'baseline'], fixtureDir);

  applyHeaderChange(kind, fixtureDir);

  const numstatOutput = git(['diff', '--numstat'], fixtureDir);
  const entries = parseNumstat(numstatOutput);
  const filesChanged = entries.length;
  const linesAdded = entries.reduce((total, entry) => total + entry.linesAdded, 0);
  const linesDeleted = entries.reduce((total, entry) => total + entry.linesDeleted, 0);
  return {
    format: kind,
    semanticChange: 'add X-Client-Version: 2026.1 to all four requests',
    filesChanged,
    linesAdded,
    linesDeleted,
    totalLinesChanged: linesAdded + linesDeleted,
    changedFiles: entries.map((entry) => entry.file),
    numstat: numstatOutput,
  };
}

const expected = {
  'postman-v3': { filesChanged: 4, linesAdded: 4, linesDeleted: 0 },
  'bruno-opencollection': { filesChanged: 4, linesAdded: 8, linesDeleted: 0 },
  'insomnia-v5': { filesChanged: 1, linesAdded: 8, linesDeleted: 0 },
  'postman-v2-1-legacy': { filesChanged: 1, linesAdded: 16, linesDeleted: 0 },
};

fs.mkdirSync(results, { recursive: true });
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'payfuse-diff-noise-'));
try {
  const rows = ['postman-v3', 'bruno-opencollection', 'insomnia-v5', 'postman-v2-1-legacy'].map((kind) => measure(kind, temp));
  for (const row of rows) {
    const want = expected[row.format];
    for (const key of ['filesChanged', 'linesAdded', 'linesDeleted']) {
      if (row[key] !== want[key]) {
        throw new Error(`${row.format}: expected ${key}=${want[key]}, got ${row[key]}\nnumstat:\n${row.numstat}`);
      }
    }
  }

  const measurement = {
    schemaVersion: 1,
    artifactType: 'api-client-diff-noise-measurement',
    generatedAt: new Date().toISOString(),
    method: 'copy each canonical artifact into a temporary git repository, commit it, apply the same semantic header addition to all four requests, then parse git diff --numstat',
    semanticChange: 'add X-Client-Version: 2026.1 to Create Cart, Add Item, Checkout and Partial Refund',
    rows,
  };
  fs.writeFileSync(path.join(results, 'diff-noise.json'), `${JSON.stringify(measurement, null, 2)}\n`, 'utf8');
  const csv = [
    'format,filesChanged,linesAdded,linesDeleted,totalLinesChanged',
    ...rows.map((row) => [row.format, row.filesChanged, row.linesAdded, row.linesDeleted, row.totalLinesChanged].join(',')),
  ].join('\n');
  fs.writeFileSync(path.join(results, 'diff-noise.csv'), `${csv}\n`, 'utf8');
  console.log('diff noise measurement passed: wrote results/diff-noise.json and results/diff-noise.csv');
  for (const row of rows) {
    console.log(`${row.format}: files=${row.filesChanged} +${row.linesAdded}/-${row.linesDeleted}`);
  }
} finally {
  fs.rmSync(temp, { recursive: true, force: true });
}
