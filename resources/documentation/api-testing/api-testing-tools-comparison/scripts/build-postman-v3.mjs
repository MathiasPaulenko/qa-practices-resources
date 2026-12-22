import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const postman = path.join(root, 'node_modules', 'postman-cli', 'bin', 'postman.js');
const source = path.join(root, 'legacy', 'postman-v2.1', 'checkout-contract.postman_collection.json');
const output = path.join(root, 'postman', 'checkout-v3');

fs.rmSync(output, { recursive: true, force: true });
const result = spawnSync(process.execPath, [postman, 'collection', 'migrate', source, '-o', output], {
  cwd: root,
  encoding: 'utf8',
});

process.stdout.write(result.stdout || '');
process.stderr.write(result.stderr || '');
if (result.status !== 0) {
  process.exit(result.status ?? 1);
}

const expected = [
  '.resources/definition.yaml',
  'Create Cart.request.yaml',
  'Add Item.request.yaml',
  'Checkout.request.yaml',
  'Partial Refund.request.yaml',
];
const missing = expected.filter((file) => !fs.existsSync(path.join(output, file)));
if (missing.length > 0) {
  console.error(`migration output is incomplete: missing ${missing.join(', ')}`);
  process.exit(1);
}

console.log(`verified migrated v3 layout: ${expected.length} files`);
