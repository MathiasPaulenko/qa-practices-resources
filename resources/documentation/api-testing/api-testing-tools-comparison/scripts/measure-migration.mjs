import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const postman = path.join(root, 'node_modules', 'postman-cli', 'bin', 'postman.js');
const bru = path.join(root, 'node_modules', '@usebruno', 'cli', 'bin', 'bru.js');
const legacy = path.join(root, 'legacy', 'postman-v2.1', 'checkout-contract.postman_collection.json');
const results = path.join(root, 'results');

function sha256(text) {
  return crypto.createHash('sha256').update(text, 'utf8').digest('hex');
}

function run(command, args, cwd) {
  const result = spawnSync(command, args, { cwd, encoding: 'utf8' });
  return {
    command: args.join(' ').replaceAll(root, '<pack>'),
    exitCode: result.status ?? 1,
    stdout: (result.stdout || '').replaceAll(root, '<pack>').trim(),
    stderr: (result.stderr || '').replaceAll(root, '<pack>').trim(),
  };
}

function treeStats(dir) {
  const files = [];
  function walk(current) {
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) walk(full);
      if (entry.isFile()) files.push(full);
    }
  }
  walk(dir);
  let bytes = 0;
  let lines = 0;
  const hashes = [];
  for (const file of files.sort()) {
    const buffer = fs.readFileSync(file);
    bytes += buffer.length;
    const text = buffer.toString('utf8');
    lines += text.split('\n').length - 1;
    hashes.push(`${path.relative(dir, file).replaceAll('\\', '/')}:${sha256(text.replace(/\r\n/g, '\n')).slice(0, 12)}`);
  }
  return { files: files.length, bytes, lines, fileHashes: hashes };
}

function readNormalized(file) {
  return fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
}

function compareTrees(generatedDir, committedDir, names) {
  const mismatches = [];
  for (const name of names) {
    if (readNormalized(path.join(generatedDir, name)) !== readNormalized(path.join(committedDir, name))) {
      mismatches.push(name);
    }
  }
  return { matches: mismatches.length === 0, mismatches };
}

fs.mkdirSync(results, { recursive: true });
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'payfuse-migration-'));

try {
  const postmanOut = path.join(temp, 'postman-v3');
  const postmanRun = run(process.execPath, [postman, 'collection', 'migrate', legacy, '-o', postmanOut], root);
  if (postmanRun.exitCode !== 0) throw new Error(`postman collection migrate failed: ${postmanRun.stderr || postmanRun.stdout}`);
  const postmanStats = treeStats(postmanOut);
  const postmanCompare = compareTrees(postmanOut, path.join(root, 'postman', 'checkout-v3'), [
    '.resources/definition.yaml',
    'Create Cart.request.yaml',
    'Add Item.request.yaml',
    'Checkout.request.yaml',
    'Partial Refund.request.yaml',
  ]);

  const brunoOut = path.join(temp, 'bruno-import');
  fs.mkdirSync(brunoOut);
  const brunoRun = run(process.execPath, [bru, 'import', 'postman', '-s', legacy, '-o', brunoOut], root);
  if (brunoRun.exitCode !== 0) throw new Error(`bru import postman failed: ${brunoRun.stderr || brunoRun.stdout}`);
  const brunoGenerated = path.join(brunoOut, 'PayFuse Checkout Contract Tests');
  const brunoStats = treeStats(brunoGenerated);
  const requestNames = ['Create Cart.yml', 'Add Item.yml', 'Checkout.yml', 'Partial Refund.yml'];
  const brunoCompare = compareTrees(brunoGenerated, path.join(root, 'bruno', 'checkout'), requestNames);
  const generatedOpenCollection = readNormalized(path.join(brunoGenerated, 'opencollection.yml'));
  const committedOpenCollection = readNormalized(path.join(root, 'bruno', 'checkout', 'opencollection.yml'));
  const openCollectionMatchesAfterLocalAdaptation = generatedOpenCollection.replace(
    'value: https://staging.payfuse.internal/api/v1',
    'value: http://127.0.0.1:4021',
  ) === committedOpenCollection;

  const canonicalStats = {
    postmanV3: treeStats(path.join(root, 'postman', 'checkout-v3')),
    brunoOpenCollection: treeStats(path.join(root, 'bruno', 'checkout')),
    insomniaV5: treeStats(path.join(root, 'insomnia')),
    legacyPostmanV21: treeStats(path.join(root, 'legacy', 'postman-v2.1')),
  };

  const measurement = {
    schemaVersion: 1,
    artifactType: 'api-client-migration-measurement',
    generatedAt: new Date().toISOString(),
    source: {
      format: 'Postman Collection v2.1 JSON',
      path: 'legacy/postman-v2.1/checkout-contract.postman_collection.json',
      requests: 4,
    },
    migrations: {
      postmanV3: {
        tool: 'Postman CLI 1.102.0',
        command: 'postman collection migrate legacy/postman-v2.1/checkout-contract.postman_collection.json -o <temp>/postman-v3',
        exitCode: postmanRun.exitCode,
        generatedArtifact: postmanStats,
        matchesCommittedV3: postmanCompare.matches,
        mismatches: postmanCompare.mismatches,
      },
      brunoOpenCollection: {
        tool: 'Bruno CLI 4.4.0',
        command: 'bru import postman -s legacy/postman-v2.1/checkout-contract.postman_collection.json -o <temp>/bruno-import',
        exitCode: brunoRun.exitCode,
        generatedArtifact: brunoStats,
        requestFilesMatchCommitted: brunoCompare.matches,
        requestMismatches: brunoCompare.mismatches,
        openCollectionMatchesAfterLocalBaseUrlAdaptation: openCollectionMatchesAfterLocalAdaptation,
      },
      insomniaV5: {
        tool: 'Inso 13.5.0',
        cliImportCommand: null,
        note: 'Inso 13.5.0 exposes run commands but no Postman-to-Insomnia CLI import command; the v5 YAML in this pack is the checked-in canonical artifact.',
        canonicalArtifact: canonicalStats.insomniaV5,
      },
    },
    canonicalArtifacts: canonicalStats,
  };

  if (!postmanCompare.matches) throw new Error(`committed Postman v3 output drifted: ${postmanCompare.mismatches.join(', ')}`);
  if (!brunoCompare.matches) throw new Error(`committed Bruno request output drifted: ${brunoCompare.mismatches.join(', ')}`);
  if (!openCollectionMatchesAfterLocalAdaptation) throw new Error('committed Bruno opencollection.yml differs beyond the intentional local baseUrl adaptation');

  fs.writeFileSync(path.join(results, 'migration-measurements.json'), `${JSON.stringify(measurement, null, 2)}\n`, 'utf8');
  console.log('migration measurement passed: Postman v3 and Bruno request files match their committed outputs; wrote results/migration-measurements.json');
} finally {
  fs.rmSync(temp, { recursive: true, force: true });
}
