import { spawn } from 'node:child_process';
import { mkdir, readdir, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const outDir = process.argv.includes('--out') ? process.argv[process.argv.indexOf('--out') + 1] : 'results/local';
const sampleRoot = path.join('artifacts', 'debug-sample');
const measuredOn = process.argv.includes('--measured-on') ? process.argv[process.argv.indexOf('--measured-on') + 1] : new Date().toISOString().slice(0, 10);

function spawnCommand(command, args, env = process.env) {
  if (process.platform === 'win32' && command.endsWith('.cmd')) {
    return spawn('cmd.exe', ['/d', '/s', '/c', command, ...args], { cwd: root, env });
  }
  return spawn(command, args, { cwd: root, env });
}

function run(command, args, env) {
  return new Promise((resolve) => {
    const child = spawnCommand(command, args, env);
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('close', (exitCode) => resolve({ exitCode, stdout, stderr, command: `${command} ${args.join(' ')}` }));
  });
}

async function walk(dir) {
  const absolute = path.join(root, dir);
  const files = [];
  async function visit(current) {
    let entries = [];
    try {
      entries = await readdir(current, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) await visit(full);
      else if (entry.isFile()) files.push(full);
    }
  }
  await visit(absolute);
  const details = [];
  for (const file of files) {
    const info = await stat(file);
    details.push({ path: path.relative(root, file).replaceAll(path.sep, '/'), bytes: info.size, extension: path.extname(file).toLowerCase() || '(none)' });
  }
  const byExtension = {};
  for (const file of details) {
    if (!byExtension[file.extension]) byExtension[file.extension] = { files: 0, bytes: 0 };
    byExtension[file.extension].files += 1;
    byExtension[file.extension].bytes += file.bytes;
  }
  return {
    files: details,
    byExtension,
    totalBytes: details.reduce((sum, file) => sum + file.bytes, 0)
  };
}

const playwrightCli = path.join('node_modules', '@playwright', 'test', 'cli.js');
const cypressBinary = process.platform === 'win32' ? path.join('node_modules', '.bin', 'cypress.cmd') : path.join('node_modules', '.bin', 'cypress');
const runs = [
  {
    tool: 'playwright',
    command: process.execPath,
    args: [playwrightCli, 'test', 'tests/playwright/network.spec.mjs', '--workers=1', '--reporter=line', '--output', path.join(sampleRoot, 'playwright')],
    env: { ...process.env, ARTIFACTS: '1' },
    artifactDir: path.join(sampleRoot, 'playwright')
  },
  {
    tool: 'cypress',
    command: cypressBinary,
    args: ['run', '--browser', 'chrome', '--spec', 'tests/cypress/network.cy.js'],
    env: { ...process.env, ARTIFACTS: '1', CYPRESS_SKIP_VERIFY: process.platform === 'win32' ? (process.env.CYPRESS_SKIP_VERIFY ?? 'true') : process.env.CYPRESS_SKIP_VERIFY },
    artifactDir: path.join('artifacts', 'cypress')
  },
  {
    tool: 'selenium',
    command: process.execPath,
    args: ['tests/selenium/run-scenario.mjs', 'network'],
    env: { ...process.env, ARTIFACTS: '1' },
    artifactDir: path.join(sampleRoot, 'selenium')
  }
];

await mkdir(path.join(root, outDir), { recursive: true });
const results = [];
for (const item of runs) {
  const result = await run(item.command, item.args, item.env);
  const artifacts = await walk(item.artifactDir);
  results.push({
    tool: item.tool,
    scenario: 'network',
    status: result.exitCode === 0 ? 'passed' : 'failed',
    exitCode: result.exitCode,
    command: item.command,
    artifactDirectory: item.artifactDir.replaceAll(path.sep, '/'),
    totalBytes: artifacts.totalBytes,
    byExtension: artifacts.byExtension,
    files: artifacts.files
  });
  console.log(`${item.tool}: ${result.exitCode === 0 ? 'passed' : 'failed'}, ${artifacts.totalBytes} bytes across ${artifacts.files.length} files`);
}

const summary = {
  measuredOn,
  note: 'One passing network scenario per tool with ARTIFACTS=1 where the runner supports it. This measures debugging artifacts produced by the companion configuration; it is separate from benchmark timing because tracing and video change runtime cost.',
  results
};
await writeFile(path.join(root, outDir, 'artifact-summary.json'), `${JSON.stringify(summary, null, 2)}\n`);
if (results.some((result) => result.status !== 'passed')) process.exit(1);
