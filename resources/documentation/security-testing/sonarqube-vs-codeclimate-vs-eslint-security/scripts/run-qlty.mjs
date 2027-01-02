import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const runDir = process.env.RUN_DIR ? path.resolve(process.env.RUN_DIR) : path.join(root, 'runs', 'local');
const qltyRepo = path.join(runDir, 'qlty-repo');
const qltyCache = process.env.QLTY_CACHE_DIR ? path.resolve(process.env.QLTY_CACHE_DIR) : path.join(runDir, 'qlty-cache');
const image = 'ghcr.io/qltysh/qlty:0.683.0';
mkdirSync(runDir, { recursive: true });

function dockerPath(value) {
  return value.replace(/\\/g, '/');
}

function run(command, args, options = {}) {
  return spawnSync(command, args, { encoding: 'utf8', ...options });
}

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 1 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

rmSync(qltyRepo, { recursive: true, force: true });
mkdirSync(qltyRepo, { recursive: true });
const cacheWasPrepopulated = existsSync(path.join(qltyCache, 'cache', 'tools'));
mkdirSync(qltyCache, { recursive: true });
for (const entry of ['src', 'negative-control', '.qlty']) {
  cpSync(path.join(root, entry), path.join(qltyRepo, entry), { recursive: true });
}
for (const entry of ['package.json', 'npm-shrinkwrap.json', 'eslint.config.js', '.semgrep.yaml']) {
  cpSync(path.join(root, entry), path.join(qltyRepo, entry));
}
const gitInit = run('git', ['init', '-q'], { cwd: qltyRepo });
if (gitInit.status !== 0) {
  throw new Error(`git init failed: ${gitInit.stderr}`);
}
if (!existsSync(path.join(qltyRepo, '.git'))) {
  throw new Error('Qlty probe repository was not initialized');
}

function runQlty(kind, args, outputName) {
  const started = performance.now();
  const result = run('docker', [
    'run', '--rm',
    '-v', `${dockerPath(qltyRepo)}:/app`,
    '-v', `${dockerPath(qltyCache)}:/root/.qlty`,
    '-w', '/app',
    image,
    kind,
    ...args,
  ]);
  const durationMs = Math.round(performance.now() - started);
  writeFileSync(path.join(runDir, outputName), result.stdout || '', 'utf8');
  writeFileSync(path.join(runDir, outputName.replace(/\.(sarif|json)$/, '.stderr.txt')), result.stderr || '', 'utf8');
  return { durationMs, exitCode: result.status ?? 1 };
}

const checkArgs = ['--all', '--sarif', '--no-fail', '--no-error', '--no-cloud-config', '--no-upgrade-check', '--no-progress'];
const firstCheck = runQlty('check', checkArgs, 'qlty-check.sarif');
const warmChecks = [
  runQlty('check', checkArgs, 'qlty-check-warm.sarif'),
  runQlty('check', checkArgs, 'qlty-check-warm-2.sarif'),
  runQlty('check', checkArgs, 'qlty-check-warm-3.sarif'),
];
const smellArgs = ['--all', '--sarif'];
const smellRuns = [
  runQlty('smells', smellArgs, 'qlty-smells.sarif'),
  runQlty('smells', smellArgs, 'qlty-smells-warm.sarif'),
  runQlty('smells', smellArgs, 'qlty-smells-warm-2.sarif'),
];

const summary = {
  tool: 'qlty',
  cliVersion: '0.683.0',
  image,
  checkExitCode: firstCheck.exitCode,
  firstCheckMs: firstCheck.durationMs,
  cacheMode: cacheWasPrepopulated ? 'prepopulated' : 'fresh',
  warmCheckMedianMs: median(warmChecks.map((run) => run.durationMs)),
  warmCheckRunsMs: warmChecks.map((run) => run.durationMs),
  smellsMedianMs: median(smellRuns.map((run) => run.durationMs)),
  smellRunsMs: smellRuns.map((run) => run.durationMs),
};
writeFileSync(path.join(runDir, 'qlty-timing.json'), `${JSON.stringify(summary, null, 2)}\n`, 'utf8');
console.log(JSON.stringify(summary));
if (firstCheck.exitCode !== 0) {
  process.exitCode = firstCheck.exitCode;
}
