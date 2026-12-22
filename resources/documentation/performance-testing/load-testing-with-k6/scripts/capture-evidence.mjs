import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { performance } from 'node:perf_hooks';

const root = process.cwd();
const reportsDir = path.join(root, 'reports');
mkdirSync(reportsDir, { recursive: true });

const scenarios = [
  ['smoke', 'scenarios/smoke-test.js', 0, '10s'],
  ['auth-per-iteration', 'scenarios/auth-per-iteration-probe.js', 0, '10s'],
  ['load', 'scenarios/load-test.js', 0, '45s plus ramp-down'],
  ['stress', 'scenarios/stress-test.js', 0, '50s plus ramp-down'],
  ['spike', 'scenarios/spike-test.js', 0, '30s plus ramp-down'],
  ['soak', 'scenarios/soak-test.js', 0, '90s'],
  ['closed-workload', 'scenarios/closed-workload.js', 0, '35s'],
  ['open-workload', 'scenarios/open-workload.js', 0, '35s'],
  ['threshold-fail', 'scenarios/threshold-fail-smoke.js', 99, '5s'],
];

const baseUrl = process.env.K6_BASE_URL || (process.platform === 'linux'
  ? 'http://127.0.0.1:4010'
  : 'http://host.docker.internal:4010');

function runDocker(args) {
  const result = spawnSync('docker', args, { encoding: 'utf8' });
  return {
    code: result.status ?? 1,
    output: `${result.stdout || ''}${result.stderr || ''}`,
  };
}

function dockerArgs(script, summaryPath) {
  const args = ['run', '--rm', '-i'];
  if (process.platform === 'linux') {
    args.push('--network', 'host');
  }
  args.push(
    '-v', `${root}:/work`,
    '-w', '/work',
    'grafana/k6:2.4.0',
    'run', '--quiet',
    '-e', `BASE_URL=${baseUrl}`,
    '--summary-export', summaryPath,
    script,
  );
  return args;
}

async function fetchPracticeApi(path, options = {}, attempts = 5) {
  let lastError;
  for (let attempt = 1; attempt <= attempts; attempt += 1) {
    try {
      const response = await fetch(`http://127.0.0.1:4010${path}`, options);
      if (!response.ok) {
        throw new Error(`practice API ${path} failed with HTTP ${response.status}`);
      }
      return response;
    } catch (error) {
      lastError = error;
      if (attempt < attempts) {
        await new Promise((resolve) => setTimeout(resolve, 250 * attempt));
      }
    }
  }
  throw lastError;
}

async function resetApi() {
  await fetchPracticeApi('/reset', { method: 'POST' });
}

async function apiState() {
  const response = await fetchPracticeApi('/__state');
  const state = await response.json();
  delete state.uptimeMs;
  return state;
}

function cleanOutput(output) {
  return output.replace(/time="[^"]+"/g, 'time="<captured-utc>"');
}

function readSummary(name) {
  const file = path.join(reportsDir, `${name}-summary.json`);
  if (!existsSync(file)) return null;
  return JSON.parse(readFileSync(file, 'utf8'));
}

function metric(summary, name) {
  return summary?.metrics?.[name] || null;
}

function parseSummary(name, code, wallSeconds) {
  const raw = readSummary(name);
  const duration = metric(raw, 'http_req_duration');
  const requests = metric(raw, 'http_reqs');
  const iterations = metric(raw, 'iterations');
  const checks = metric(raw, 'checks');
  const dropped = metric(raw, 'dropped_iterations');
  const orderJourney = metric(raw, 'order_journey_duration');
  const orderWrite = metric(raw, 'order_write_rejected');
  return {
    scenario: name,
    exitCode: code,
    wallSeconds: Number(wallSeconds.toFixed(2)),
    checks: checks ? { passes: checks.passes, fails: checks.fails, value: checks.value } : null,
    httpReqDuration: duration ? {
      avg: duration.avg,
      min: duration.min,
      med: duration.med,
      max: duration.max,
      p90: duration['p(90)'],
      p95: duration['p(95)'],
    } : null,
    httpReqs: requests ? { count: requests.count, rate: requests.rate } : null,
    iterations: iterations ? { count: iterations.count, rate: iterations.rate } : null,
    droppedIterations: dropped ? { count: dropped.count, rate: dropped.rate } : null,
    orderJourneyDuration: orderJourney ? { avg: orderJourney.avg, p95: orderJourney['p(95)'], max: orderJourney.max } : null,
    orderWriteRejected: orderWrite ? { value: orderWrite.value, passes: orderWrite.passes, fails: orderWrite.fails } : null,
  };
}

function evidenceHeader({ name, script, configuredDuration, wallSeconds, versionLine }) {
  const dockerCommand = [
    'docker run --rm -i',
    process.platform === 'linux' ? '--network host' : null,
    '-v <companion>:/work -w /work grafana/k6:2.4.0',
    `run --quiet -e BASE_URL=${baseUrl} --summary-export reports/${name}-summary.json ${script}`,
  ].filter(Boolean).join(' ');
  return [
    '# evidence-capture: load-testing-with-k6',
    `# scenario: ${name}`,
    `# command: ${dockerCommand}`,
    `# k6-version: ${versionLine}`,
    `# target: local deterministic practice API on port 4010`,
    `# configured-duration: ${configuredDuration}`,
    `# measured-wall-time: ${wallSeconds.toFixed(2)}s`,
    '',
  ].join('\n');
}

const version = runDocker(['run', '--rm', 'grafana/k6:2.4.0', 'version']);
const versionOutput = cleanOutput(version.output.trim());
const versionLine = versionOutput.split('\n')[0];
writeFileSync(path.join(reportsDir, 'k6-version.txt'), `${versionOutput}\n`);

const summaries = [];
for (const [name, script, expectedCode, configuredDuration] of scenarios) {
  await resetApi();
  rmSync(path.join(reportsDir, `${name}-summary.json`), { force: true });
  const before = name === 'soak' ? await apiState() : null;
  const start = performance.now();
  const result = runDocker(dockerArgs(script, `reports/${name}-summary.json`));
  const wallSeconds = (performance.now() - start) / 1000;
  const after = name === 'soak' ? await apiState() : null;
  const output = evidenceHeader({ name, script, configuredDuration, wallSeconds, versionLine }) + cleanOutput(result.output);
  writeFileSync(path.join(reportsDir, `${name}-output.txt`), output);
  if (before) {
    writeFileSync(path.join(reportsDir, 'soak-state-before.json'), `${JSON.stringify(before, null, 2)}\n`);
  }
  if (after) {
    writeFileSync(path.join(reportsDir, 'soak-state-after.json'), `${JSON.stringify(after, null, 2)}\n`);
  }
  summaries.push(parseSummary(name, result.code, wallSeconds));
  console.log(`${name}: exit=${result.code} expected=${expectedCode}`);
  if (result.code !== expectedCode) {
    throw new Error(`${name} exited ${result.code}; expected ${expectedCode}`);
  }
}

writeFileSync(
  path.join(reportsDir, 'evidence-summary.json'),
  `${JSON.stringify({
    k6Image: 'grafana/k6:2.4.0',
    k6Version: versionLine,
    target: 'local deterministic practice API',
    scenarios: summaries,
  }, null, 2)}\n`,
);
