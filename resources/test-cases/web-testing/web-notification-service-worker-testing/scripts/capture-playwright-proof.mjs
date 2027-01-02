import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const cli = fileURLToPath(new URL('../node_modules/@playwright/test/cli.js', import.meta.url));
const raw = execFileSync(process.execPath, [cli, 'test', '--reporter=list'], {
  encoding: 'utf8',
  stdio: ['ignore', 'pipe', 'pipe'],
});
const clean = raw
  .replace(/\u001b\[[0-9;]*m/g, '')
  .replace(/\(\d+(?:\.\d+)?m?s\)/g, '(duration)')
  .replace(/tests\\/g, 'tests/')
  .replace(/\r/g, '');
writeFileSync('evidence/playwright-cdp-run.txt', clean);
console.log('wrote evidence/playwright-cdp-run.txt');
