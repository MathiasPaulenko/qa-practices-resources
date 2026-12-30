import { spawn, execFileSync } from 'node:child_process';
import { mkdir, readFile, rm, writeFile, copyFile, readdir } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { performance } from 'node:perf_hooks';

const root = process.cwd();
const benchmarkScenarios = ['checkout', 'flaky-timing', 'network'];

function option(name, fallback) {
  const index = process.argv.indexOf(name);
  return index >= 0 ? process.argv[index + 1] : fallback;
}

const repetitions = Number(option('--repetitions', '3'));
const workerConfigs = option('--workers', '1,4').split(',').map(Number);
const repeatSpecs = Number(option('--repeat-specs', '2'));
const outDir = option('--out', 'results/local');
const measuredOn = option('--measured-on', new Date().toISOString().slice(0, 10));

function median(values) {
  if (values.length === 0) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : Math.round((sorted[middle - 1] + sorted[middle]) / 2);
}

function percentile(values, p) {
  if (values.length === 0) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const index = Math.min(sorted.length - 1, Math.ceil((p / 100) * sorted.length) - 1);
  return sorted[index];
}

function commandOutput(args, options = {}) {
  try {
    return execFileSync(args[0], args.slice(1), { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], ...options }).trim();
  } catch {
    return 'unknown';
  }
}

function chromeVersion() {
  const candidates = process.platform === 'win32'
    ? [['C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', '--version'], ['C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe', '--version']]
    : [['google-chrome', '--version'], ['chromium', '--version']];
  for (const candidate of candidates) {
    const version = commandOutput(candidate);
    if (version !== 'unknown') return version.replace(/^Google Chrome\s*/i, '').trim();
  }
  return 'unknown';
}

async function materializeSpecs(tool) {
  const extension = tool === 'playwright' ? 'spec.mjs' : 'cy.js';
  const sourceDir = path.join(root, 'tests', tool);
  const targetDir = path.join(root, 'tests', tool, 'bench-generated');
  await rm(targetDir, { recursive: true, force: true });
  await mkdir(targetDir, { recursive: true });
  for (let copy = 1; copy <= repeatSpecs; copy += 1) {
    for (const scenario of benchmarkScenarios) {
      const source = path.join(sourceDir, `${scenario}.${extension}`);
      const target = path.join(targetDir, `${scenario}-${copy}.${extension}`);
      await copyFile(source, target);
    }
  }
  return targetDir;
}

async function cleanGeneratedSpecs() {
  await rm(path.join(root, 'tests', 'playwright', 'bench-generated'), { recursive: true, force: true });
  await rm(path.join(root, 'tests', 'cypress', 'bench-generated'), { recursive: true, force: true });
}

function spawnCommand(command, args) {
  const env = command.includes('cypress') && process.platform === 'win32'
    ? { ...process.env, CYPRESS_SKIP_VERIFY: process.env.CYPRESS_SKIP_VERIFY ?? 'true' }
    : process.env;
  if (process.platform === 'win32' && command.endsWith('.cmd')) {
    return spawn('cmd.exe', ['/d', '/s', '/c', command, ...args], { cwd: root, env });
  }
  return spawn(command, args, { cwd: root, env });
}

function commandFor(tool, workers) {
  if (tool === 'playwright') {
    return {
      command: process.execPath,
      args: [path.join('node_modules', '@playwright', 'test', 'cli.js'), 'test', 'tests/playwright/bench-generated', '--workers', String(workers), '--reporter=json']
    };
  }
  if (tool === 'cypress') {
    const binary = process.platform === 'win32' ? path.join('node_modules', '.bin', 'cypress.cmd') : path.join('node_modules', '.bin', 'cypress');
    return {
      command: binary,
      args: ['run', '--browser', 'chrome', '--workers', String(workers), '--spec', 'tests/cypress/bench-generated/*.cy.js', '--reporter', 'json']
    };
  }
  return {
    command: process.execPath,
    args: [path.join('tests', 'selenium', 'run-suite.mjs'), '--workers', String(workers), '--repeat-specs', String(repeatSpecs)]
  };
}

function runCommand(tool, workers) {
  const { command, args } = commandFor(tool, workers);
  const printable = `${command} ${args.join(' ')}`;
  return new Promise((resolve) => {
    const started = performance.now();
    const child = spawnCommand(command, args);
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('error', (error) => {
      resolve({ command: printable, wallClockMs: Math.round(performance.now() - started), exitCode: 1, stdout, stderr: `${stderr}\n${error.message}` });
    });
    child.on('close', (exitCode) => {
      resolve({ command: printable, wallClockMs: Math.round(performance.now() - started), exitCode, stdout, stderr });
    });
  });
}

function extractJson(text) {
  const end = text.lastIndexOf('}');
  if (end < 0) throw new Error('no JSON object found');
  for (let start = text.length - 1; start >= 0; start -= 1) {
    if (text[start] !== '{') continue;
    const candidate = text.slice(start, end + 1);
    try {
      return JSON.parse(candidate);
    } catch {
      // keep scanning backwards
    }
  }
  throw new Error('no parseable JSON object found');
}

function extractBalancedJsonObjects(text) {
  const objects = [];
  let depth = 0;
  let start = -1;
  let inString = false;
  let escaped = false;
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    if (inString) {
      if (escaped) escaped = false;
      else if (char === '\\') escaped = true;
      else if (char === '"') inString = false;
      continue;
    }
    if (char === '"') {
      inString = true;
      continue;
    }
    if (char === '{') {
      if (depth === 0 && (index === 0 || text[index - 1] === '\n')) start = index;
      depth += 1;
      continue;
    }
    if (char === '}' && depth > 0) {
      depth -= 1;
      if (depth === 0 && start >= 0) {
        const raw = text.slice(start, index + 1);
        try {
          objects.push({ start, end: index + 1, json: JSON.parse(raw) });
        } catch {
          // Cypress noise is not JSON; only balanced parseable objects are useful.
        }
        start = -1;
      }
    }
  }
  return objects;
}

function scenarioFromFile(file) {
  const normalized = String(file ?? '').replace(/\\/g, '/');
  const match = normalized.match(/(checkout|flaky-timing|network)(?:-\d+)?\.(?:cy\.js|spec\.mjs)$/);
  return match?.[1] ?? null;
}

function addScenarioDuration(target, scenario, duration) {
  if (!scenario || typeof duration !== 'number') return;
  if (!target[scenario]) target[scenario] = [];
  target[scenario].push(Math.round(duration));
}

function sumDurations(scenarioDurations) {
  return Object.values(scenarioDurations).flat().reduce((sum, duration) => sum + duration, 0);
}

function collectPlaywrightSpecs(suite, output = []) {
  for (const spec of suite.specs ?? []) output.push(spec);
  for (const child of suite.suites ?? []) collectPlaywrightSpecs(child, output);
  return output;
}

function cypressSpecOutputs(stdout) {
  return extractBalancedJsonObjects(stdout).map((entry) => {
    const before = stdout.slice(0, entry.start);
    const headers = [...before.matchAll(/Running:\s+([^\s]+\.cy\.js)/g)];
    return { file: headers.at(-1)?.[1] ?? 'unknown', json: entry.json };
  });
}

function statsFromOutput(tool, stdout) {
  if (tool === 'selenium') {
    const line = stdout.trim().split(/\r?\n/).filter(Boolean).at(-1);
    const parsed = JSON.parse(line);
    const scenarioDurations = {};
    for (const result of parsed.results ?? []) {
      if (result.status === 'passed') addScenarioDuration(scenarioDurations, result.scenario, result.durationMs);
    }
    return {
      specCount: parsed.specCount,
      passed: parsed.passed,
      failed: parsed.failed,
      runnerDurationMs: parsed.wallClockMs,
      measuredTestMs: sumDurations(scenarioDurations),
      scenarioDurations,
      details: parsed.results
    };
  }

  if (tool === 'playwright') {
    const parsed = extractJson(stdout);
    const stats = parsed.stats ?? {};
    const passed = (stats.expected ?? 0) + (stats.flaky ?? 0);
    const failed = stats.unexpected ?? 0;
    const scenarioDurations = {};
    for (const suite of parsed.suites ?? []) {
      for (const spec of collectPlaywrightSpecs(suite)) {
        const result = spec.tests?.[0]?.results?.[0];
        if (result?.status === 'passed') addScenarioDuration(scenarioDurations, scenarioFromFile(spec.file), result.duration);
      }
    }
    return {
      specCount: passed + failed + (stats.skipped ?? 0),
      passed,
      failed,
      runnerDurationMs: Math.round(stats.duration ?? 0),
      measuredTestMs: sumDurations(scenarioDurations),
      scenarioDurations,
      details: { expected: stats.expected ?? 0, flaky: stats.flaky ?? 0, skipped: stats.skipped ?? 0 }
    };
  }

  const specOutputs = cypressSpecOutputs(stdout);
  if (specOutputs.length === 0) throw new Error('no Cypress JSON spec objects found');
  const scenarioDurations = {};
  let specCount = 0;
  let passed = 0;
  let failed = 0;
  let pending = 0;
  const starts = [];
  const ends = [];
  for (const output of specOutputs) {
    const stats = output.json.stats ?? {};
    specCount += stats.tests ?? 0;
    passed += stats.passes ?? 0;
    failed += stats.failures ?? 0;
    pending += stats.pending ?? 0;
    if (stats.start) starts.push(Date.parse(stats.start));
    if (stats.end) ends.push(Date.parse(stats.end));
    for (const test of output.json.tests ?? []) {
      if ((output.json.passes ?? []).some((pass) => pass.fullTitle === test.fullTitle)) {
        addScenarioDuration(scenarioDurations, scenarioFromFile(output.file), test.duration);
      }
    }
  }
  return {
    specCount,
    passed,
    failed,
    runnerDurationMs: starts.length && ends.length ? Math.round(Math.max(...ends) - Math.min(...starts)) : null,
    measuredTestMs: sumDurations(scenarioDurations),
    scenarioDurations,
    details: { pending, specFiles: specOutputs.length }
  };
}

async function main() {
  await mkdir(path.join(root, outDir, 'raw'), { recursive: true });
  await cleanGeneratedSpecs();
  const tools = ['playwright', 'cypress', 'selenium'];
  const runs = [];

  try {
    for (const tool of tools) {
      if (tool !== 'selenium') await materializeSpecs(tool);
      for (const workers of workerConfigs) {
        for (let repetition = 1; repetition <= repetitions; repetition += 1) {
          const result = await runCommand(tool, workers);
          const stdoutPath = path.join(outDir, 'raw', `${tool}-w${workers}-r${repetition}.stdout.txt`);
          const stderrPath = path.join(outDir, 'raw', `${tool}-w${workers}-r${repetition}.stderr.txt`);
          await writeFile(path.join(root, stdoutPath), result.stdout);
          await writeFile(path.join(root, stderrPath), result.stderr);
          let stats = { specCount: 0, passed: 0, failed: repeatSpecs * benchmarkScenarios.length, runnerDurationMs: null };
          let parseError = null;
          try {
            stats = statsFromOutput(tool, result.stdout);
          } catch (error) {
            parseError = error instanceof Error ? error.message : String(error);
          }
          runs.push({
            tool,
            workers,
            repetition,
            command: result.command,
            exitCode: result.exitCode,
            wallClockMs: result.wallClockMs,
            stdoutPath,
            stderrPath,
            parseError,
            ...stats
          });
          console.log(`${tool} w${workers} r${repetition}: ${result.wallClockMs}ms exit=${result.exitCode} pass=${stats.passed} fail=${stats.failed}`);
        }
      }
    }
  } finally {
    await cleanGeneratedSpecs();
  }

  const aggregates = [];
  for (const tool of tools) {
    for (const workers of workerConfigs) {
      const selected = runs.filter((run) => run.tool === tool && run.workers === workers);
      const wallTimes = selected.map((run) => run.wallClockMs);
      const runnerTimes = selected.map((run) => run.runnerDurationMs).filter((value) => typeof value === 'number');
      const measuredTestTimes = selected.map((run) => run.measuredTestMs).filter((value) => typeof value === 'number');
      const overheadTimes = selected
        .filter((run) => typeof run.runnerDurationMs === 'number')
        .map((run) => run.wallClockMs - run.runnerDurationMs);
      const medianScenarioMs = {};
      for (const scenario of benchmarkScenarios) {
        const durations = selected.flatMap((run) => run.scenarioDurations?.[scenario] ?? []);
        medianScenarioMs[scenario] = median(durations);
      }
      const passed = selected.reduce((sum, run) => sum + run.passed, 0);
      const failed = selected.reduce((sum, run) => sum + run.failed, 0);
      aggregates.push({
        tool,
        workers,
        repetitions: selected.length,
        successfulRuns: selected.filter((run) => run.exitCode === 0 && run.failed === 0).length,
        medianWallClockMs: median(wallTimes),
        p95WallClockMs: percentile(wallTimes, 95),
        minWallClockMs: Math.min(...wallTimes),
        maxWallClockMs: Math.max(...wallTimes),
        medianRunnerDurationMs: median(runnerTimes),
        medianMeasuredTestMs: median(measuredTestTimes),
        medianRunnerOverheadMs: median(overheadTimes),
        medianScenarioMs,
        specCount: selected.reduce((sum, run) => sum + run.specCount, 0),
        passed,
        failed,
        failureRate: passed + failed === 0 ? null : Number((failed / (passed + failed)).toFixed(4))
      });
    }
  }

  for (const tool of tools) {
    const one = aggregates.find((entry) => entry.tool === tool && entry.workers === 1);
    const four = aggregates.find((entry) => entry.tool === tool && entry.workers === 4);
    if (one && four) {
      for (const entry of [one, four]) {
        entry.speedupVsOneWorker = Number((one.medianWallClockMs / entry.medianWallClockMs).toFixed(2));
      }
    }
  }

  const summary = {
    benchmark: 'selenium-cypress-playwright-playground-ci',
    measuredOn,
    target: 'https://qapractices.com production playground',
    methodology: {
      scenarios: benchmarkScenarios,
      repeatSpecs,
      specInstancesPerRun: benchmarkScenarios.length * repeatSpecs,
      repetitions,
      workerConfigs,
      browser: 'Google Chrome headless',
      fairness: 'same seeded scenarios, JavaScript bindings in all three tools, zero retries, cache/cookie state cleared inside the checkout flow',
      timingDefinitions: 'wallClockMs is external process time; runnerDurationMs is the tool-reported suite span; measuredTestMs is the sum of individual test durations; runnerOverheadMs is wall-clock minus runner duration, so it includes runner startup, browser launch and teardown rather than a separately instrumented setup phase'
    },
    environment: {
      os: `${os.type()} ${os.release()} ${os.arch()}`,
      node: process.version,
      chrome: chromeVersion(),
      cpus: os.cpus().length,
      memoryGb: Math.round(os.totalmem() / 1024 / 1024 / 1024)
    },
    toolVersions: {
      playwright: '1.66.1',
      cypress: '16.7.0',
      seleniumWebdriverJs: '4.55.0'
    },
    aggregates,
    runs
  };

  await writeFile(path.join(root, outDir, 'benchmark-summary.json'), `${JSON.stringify(summary, null, 2)}\n`);
  const rows = ['tool,workers,repetitions,successfulRuns,medianWallClockMs,p95WallClockMs,medianRunnerDurationMs,medianRunnerOverheadMs,checkoutMedianMs,flakyTimingMedianMs,networkMedianMs,specCount,passed,failed,failureRate,speedupVsOneWorker'];
  for (const entry of aggregates) {
    rows.push([
      entry.tool,
      entry.workers,
      entry.repetitions,
      entry.successfulRuns,
      entry.medianWallClockMs,
      entry.p95WallClockMs,
      entry.medianRunnerDurationMs,
      entry.medianRunnerOverheadMs,
      entry.medianScenarioMs.checkout,
      entry.medianScenarioMs['flaky-timing'],
      entry.medianScenarioMs.network,
      entry.specCount,
      entry.passed,
      entry.failed,
      entry.failureRate,
      entry.speedupVsOneWorker ?? ''
    ].join(','));
  }
  await writeFile(path.join(root, outDir, 'benchmark-summary.csv'), `${rows.join('\n')}\n`);
  console.log(`wrote ${path.join(outDir, 'benchmark-summary.json')}`);
}

await main();
