import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const root = path.resolve(process.cwd());
const source = path.join(root, 'collections', 'legacy-v21.postman_collection.json');
const output = path.join(root, 'collections', 'native-v3');
const postmanBin = path.join(root, 'node_modules', 'postman-cli', 'bin', 'postman.js');

fs.rmSync(output, { recursive: true, force: true });
const result = spawnSync(process.execPath, [postmanBin, 'collection', 'migrate', source, '-o', output], {
  cwd: root,
  env: { ...process.env, NO_UPDATE_NOTIFIER: '1' },
  encoding: 'utf8',
});

process.stdout.write(result.stdout || '');
process.stderr.write(result.stderr || '');
if (result.status !== 0) process.exit(result.status ?? 1);
