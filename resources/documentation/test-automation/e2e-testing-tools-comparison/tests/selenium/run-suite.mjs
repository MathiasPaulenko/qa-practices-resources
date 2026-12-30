import { spawn } from 'node:child_process';
import { performance } from 'node:perf_hooks';
import { createDriver } from './lib/browser.mjs';

function option(name, fallback) {
  const index = process.argv.indexOf(name);
  return index >= 0 ? process.argv[index + 1] : fallback;
}

const workers = Number(option('--workers', '1'));
const repeatSpecs = Number(option('--repeat-specs', '1'));
const baseScenarios = option('--scenarios', 'checkout,flaky-timing,network').split(',');
const tasks = Array.from({ length: repeatSpecs }, (_, copy) =>
  baseScenarios.map((scenario) => ({ scenario, copy: copy + 1 }))
).flat();

async function runInProcess(task) {
  const startedAt = new Date().toISOString();
  const started = performance.now();
  const scenario = await import(`./scenarios/${task.scenario}.mjs`);
  const driver = await createDriver({ bidi: scenario.requiresBidi === true });
  try {
    await scenario.run(driver);
    return { ...task, status: 'passed', durationMs: Math.round(performance.now() - started), startedAt };
  } catch (error) {
    return { ...task, status: 'failed', durationMs: Math.round(performance.now() - started), startedAt, error: error instanceof Error ? error.message : String(error) };
  } finally {
    await driver.quit().catch(() => {});
  }
}

function runChild(task) {
  return new Promise((resolve) => {
    const startedAt = new Date().toISOString();
    const child = spawn(process.execPath, ['tests/selenium/run-scenario.mjs', task.scenario], { cwd: process.cwd() });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('close', (code) => {
      try {
        const line = stdout.trim().split(/\r?\n/).filter(Boolean).at(-1);
        const parsed = JSON.parse(line);
        resolve({ ...task, status: parsed.status, durationMs: parsed.durationMs, startedAt, error: parsed.error ?? undefined });
      } catch {
        resolve({ ...task, status: 'failed', durationMs: 0, startedAt, error: stderr.trim() || `child exited ${code}` });
      }
    });
  });
}

async function runPool(items, size) {
  const results = [];
  let next = 0;
  async function worker() {
    while (next < items.length) {
      const task = items[next++];
      results.push(await runChild(task));
    }
  }
  await Promise.all(Array.from({ length: Math.min(size, items.length) }, worker));
  return results;
}

const started = performance.now();
let results = [];
if (workers <= 1) {
  for (const task of tasks) results.push(await runInProcess(task));
} else {
  results = await runPool(tasks, workers);
}
const failed = results.filter((result) => result.status !== 'passed');
const summary = {
  tool: 'selenium',
  workers,
  repeatSpecs,
  specCount: tasks.length,
  passed: results.length - failed.length,
  failed: failed.length,
  wallClockMs: Math.round(performance.now() - started),
  results: results.sort((a, b) => a.scenario.localeCompare(b.scenario) || a.copy - b.copy)
};
console.log(JSON.stringify(summary));
if (failed.length > 0) process.exit(1);
