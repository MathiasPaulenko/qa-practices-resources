import { spawnSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const runDir = process.env.RUN_DIR ? path.resolve(process.env.RUN_DIR) : path.join(root, 'runs', 'local');
const eslintCli = path.join(root, 'node_modules', 'eslint', 'bin', 'eslint.js');
mkdirSync(runDir, { recursive: true });

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
}

function runEslint(target, outputName) {
  const started = performance.now();
  const result = spawnSync(process.execPath, [eslintCli, target, '--max-warnings', '0', '--format', 'json'], {
    cwd: root,
    encoding: 'utf8',
  });
  const durationMs = Math.round(performance.now() - started);
  writeFileSync(path.join(runDir, outputName), result.stdout || '[]\n', 'utf8');
  writeFileSync(path.join(runDir, outputName.replace(/\.json$/, '.stderr.txt')), result.stderr || '', 'utf8');
  return { durationMs, exitCode: result.status ?? 1 };
}

const positiveRuns = [];
for (let index = 0; index < 3; index += 1) {
  positiveRuns.push(runEslint('src', 'eslint-security.json'));
}
const negativeRun = runEslint('negative-control', 'eslint-negative-control.json');

const summary = {
  tool: 'eslint',
  cliVersion: '10.17.0',
  pluginVersion: 'eslint-plugin-security 4.2.1',
  positiveExitCode: positiveRuns[0].exitCode,
  negativeExitCode: negativeRun.exitCode,
  positiveMedianMs: median(positiveRuns.map((run) => run.durationMs)),
  positiveRunsMs: positiveRuns.map((run) => run.durationMs),
  negativeMs: negativeRun.durationMs,
};
writeFileSync(path.join(runDir, 'eslint-timing.json'), `${JSON.stringify(summary, null, 2)}\n`, 'utf8');
console.log(JSON.stringify(summary));
