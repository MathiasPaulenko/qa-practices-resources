// Measures per-spec start/end timestamps for one 1-worker and one 4-worker run per tool,
// using the same invocations as run-benchmark.mjs. Output feeds the overlap timeline chart.
import { spawn } from 'node:child_process';
import { copyFile, mkdir, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const outDir = process.argv.includes('--out') ? process.argv[process.argv.indexOf('--out') + 1] : 'results/local';
const repeatSpecs = 2;
const benchmarkScenarios = ['checkout', 'flaky-timing', 'network'];

function spawnCommand(command, args) {
  const env = command.includes('cypress') && process.platform === 'win32'
    ? { ...process.env, CYPRESS_SKIP_VERIFY: process.env.CYPRESS_SKIP_VERIFY ?? 'true' }
    : process.env;
  if (process.platform === 'win32' && command.endsWith('.cmd')) {
    return spawn('cmd.exe', ['/d', '/s', '/c', command, ...args], { cwd: root, env });
  }
  return spawn(command, args, { cwd: root, env });
}

function run(command, args) {
  return new Promise((resolve) => {
    const child = spawnCommand(command, args);
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('close', (exitCode) => resolve({ exitCode, stdout, stderr }));
  });
}

async function materializeSpecs(tool) {
  const extension = tool === 'playwright' ? 'spec.mjs' : 'cy.js';
  const sourceDir = path.join(root, 'tests', tool);
  const targetDir = path.join(root, 'tests', tool, 'bench-generated');
  await rm(targetDir, { recursive: true, force: true });
  await mkdir(targetDir, { recursive: true });
  for (let copy = 1; copy <= repeatSpecs; copy += 1) {
    for (const scenario of benchmarkScenarios) {
      await copyFile(path.join(sourceDir, `${scenario}.${extension}`), path.join(targetDir, `${scenario}-${copy}.${extension}`));
    }
  }
}

function extractJson(text) {
  const end = text.lastIndexOf('}');
  for (let start = text.length - 1; start >= 0; start -= 1) {
    if (text[start] !== '{') continue;
    try {
      return JSON.parse(text.slice(start, end + 1));
    } catch {
      // keep scanning backwards
    }
  }
  throw new Error('no JSON object found');
}

function parsePlaywright(stdout) {
  const report = extractJson(stdout);
  const specs = [];
  for (const suite of report.suites) {
    for (const spec of suite.specs) {
      for (const test of spec.tests) {
        for (const result of test.results) {
          const start = new Date(result.startTime).getTime();
          specs.push({ spec: spec.file.split('/').pop().replace(/\.spec\.mjs$/, ''), startMs: start, endMs: start + result.duration, status: result.status });
        }
      }
    }
  }
  return specs;
}

function parseCypress(stdout) {
  const specs = [];
  const pairings = [...stdout.matchAll(/Running:\s+(\S+?\.cy\.js)[\s\S]*?(\{\s*"stats"[\s\S]*?\n\})/g)];
  for (const match of pairings) {
    try {
      const data = JSON.parse(match[2]);
      specs.push({
        spec: match[1].replace(/\.cy\.js$/, ''),
        startMs: new Date(data.stats.start).getTime(),
        endMs: new Date(data.stats.end).getTime(),
        status: data.stats.failures > 0 ? 'failed' : 'passed'
      });
    } catch {
      // skip unparseable block
    }
  }
  return specs;
}

function parseSelenium(stdout) {
  const line = stdout.trim().split(/\r?\n/).filter(Boolean).at(-1);
  const report = JSON.parse(line);
  return report.results.map((result) => ({
    spec: `${result.scenario}-${result.copy}`,
    startMs: new Date(result.startedAt).getTime(),
    endMs: new Date(result.startedAt).getTime() + result.durationMs,
    status: result.status
  }));
}

function commandFor(tool, workers) {
  if (tool === 'playwright') {
    return { command: process.execPath, args: [path.join('node_modules', '@playwright', 'test', 'cli.js'), 'test', 'tests/playwright/bench-generated', '--workers', String(workers), '--reporter=json'] };
  }
  if (tool === 'cypress') {
    const binary = process.platform === 'win32' ? path.join('node_modules', '.bin', 'cypress.cmd') : path.join('node_modules', '.bin', 'cypress');
    return { command: binary, args: ['run', '--browser', 'chrome', '--workers', String(workers), '--spec', 'tests/cypress/bench-generated/*.cy.js', '--reporter', 'json'] };
  }
  return { command: process.execPath, args: [path.join('tests', 'selenium', 'run-suite.mjs'), '--workers', String(workers), '--repeat-specs', String(repeatSpecs)] };
}

const parsers = { playwright: parsePlaywright, cypress: parseCypress, selenium: parseSelenium };

const measuredOn = new Date().toISOString().slice(0, 10);
const timeline = { measuredOn, repeatSpecs, scenarios: benchmarkScenarios, runs: [] };

for (const tool of ['playwright', 'cypress', 'selenium']) {
  if (tool !== 'selenium') await materializeSpecs(tool);
  for (const workers of [1, 4]) {
    const { command, args } = commandFor(tool, workers);
    process.stdout.write(`timeline: ${tool} w${workers} running...\n`);
    const { exitCode, stdout, stderr } = await run(command, args);
    const specs = parsers[tool](stdout);
    if (specs.length === 0) {
      process.stdout.write(`timeline: WARNING no specs parsed for ${tool} w${workers} (exit ${exitCode})\n`);
      await writeFile(path.join(root, outDir, `timeline-debug-${tool}-w${workers}.txt`), `${stdout}\n---stderr---\n${stderr}`);
      continue;
    }
    const t0 = Math.min(...specs.map((s) => s.startMs));
    const end = Math.max(...specs.map((s) => s.endMs));
    timeline.runs.push({
      tool,
      workers,
      exitCode,
      specCount: specs.length,
      failedCount: specs.filter((s) => s.status !== 'passed' && s.status !== 'expected' && s.status !== 'timedOut').length,
      wallClockMs: end - t0,
      specs: specs
        .map((s) => ({ spec: s.spec, startMs: s.startMs - t0, endMs: s.endMs - t0, status: s.status }))
        .sort((a, b) => a.startMs - b.startMs)
    });
    process.stdout.write(`timeline: ${tool} w${workers} -> ${specs.length} specs, wall ${(end - t0) / 1000}s\n`);
  }
}

await rm(path.join(root, 'tests', 'playwright', 'bench-generated'), { recursive: true, force: true });
await rm(path.join(root, 'tests', 'cypress', 'bench-generated'), { recursive: true, force: true });
await mkdir(path.join(root, outDir), { recursive: true });
await writeFile(path.join(root, outDir, 'spec-timeline.json'), JSON.stringify(timeline, null, 2));
process.stdout.write(`wrote ${outDir}/spec-timeline.json\n`);
