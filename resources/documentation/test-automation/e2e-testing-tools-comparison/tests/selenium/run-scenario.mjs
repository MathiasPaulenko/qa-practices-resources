import { performance } from 'node:perf_hooks';
import { createDriver } from './lib/browser.mjs';

const scenarioName = process.argv[2];
if (!scenarioName) {
  console.error('Usage: node tests/selenium/run-scenario.mjs <scenario>');
  process.exit(2);
}

const scenario = await import(`./scenarios/${scenarioName}.mjs`);
const started = performance.now();
const driver = await createDriver({ bidi: scenario.requiresBidi === true });
let status = 'passed';
let error = null;
try {
  await scenario.run(driver);
} catch (err) {
  status = 'failed';
  error = err instanceof Error ? err.message : String(err);
} finally {
  await driver.quit().catch(() => {});
}
const durationMs = Math.round(performance.now() - started);
console.log(JSON.stringify({ tool: 'selenium', scenario: scenarioName, status, durationMs, error }));
if (status === 'failed') process.exit(1);
