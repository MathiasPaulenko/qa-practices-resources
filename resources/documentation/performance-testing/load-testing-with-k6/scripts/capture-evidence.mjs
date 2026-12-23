import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { performance } from 'node:perf_hooks';

const root = process.cwd();
const reportsDir = path.join(root, 'reports');
const timeSeriesDir = path.join(reportsDir, 'timeseries');
mkdirSync(timeSeriesDir, { recursive: true });

const seriesScenarios = new Set(['closed-workload', 'open-workload', 'soak']);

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

function runDockerAsync(args) {
  return new Promise((resolve) => {
    const child = spawn('docker', args, { stdio: ['ignore', 'pipe', 'pipe'] });
    let output = '';
    child.stdout.on('data', (chunk) => {
      output += chunk;
    });
    child.stderr.on('data', (chunk) => {
      output += chunk;
    });
    child.on('error', (error) => {
      resolve({ code: 1, output: `${output}${error.message}` });
    });
    child.on('close', (code) => {
      resolve({ code: code ?? 1, output });
    });
  });
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function dockerArgs(script, summaryPath, rawSeriesPath = null) {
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
  );
  if (rawSeriesPath) {
    args.push('--out', `json=${rawSeriesPath}`);
  }
  args.push(script);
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

async function apiState(attempts = 5) {
  const response = await fetchPracticeApi('/__state', {}, attempts);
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

function parseK6Time(value) {
  return Date.parse(value.replace(/(\.\d{3})\d*Z$/, '$1Z'));
}

function percentile(values, percentileRank) {
  if (!values.length) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const index = Math.max(0, Math.min(sorted.length - 1, Math.ceil((percentileRank / 100) * sorted.length) - 1));
  return sorted[index];
}

function rounded(value) {
  return Number(value.toFixed(2));
}

function writeTimeSeriesCsv(rawSeriesPath, outputPath, configuredDuration) {
  const targetMetrics = new Set(['iterations', 'http_reqs', 'http_req_duration', 'order_journey_duration', 'vus']);
  const journeyEndpoints = new Set(['orders', 'product', 'create-order']);
  const points = [];
  for (const line of readFileSync(path.join(root, rawSeriesPath), 'utf8').split(/\r?\n/)) {
    if (!line.trim()) continue;
    const event = JSON.parse(line);
    if (event.type !== 'Point' || !targetMetrics.has(event.metric)) continue;
    const time = parseK6Time(event.data.time);
    if (!Number.isFinite(time)) continue;
    points.push({
      time,
      metric: event.metric,
      value: event.data.value,
      endpoint: event.data.tags?.endpoint || '',
    });
  }

  const firstJourneyRequest = points
    .filter((point) => point.metric === 'http_reqs' && journeyEndpoints.has(point.endpoint))
    .reduce((earliest, point) => Math.min(earliest, point.time), Infinity);
  if (!Number.isFinite(firstJourneyRequest)) {
    throw new Error(`no journey requests found in ${rawSeriesPath}`);
  }

  const bins = new Map();
  const binFor = (second) => {
    if (!bins.has(second)) {
      bins.set(second, {
        iterations: 0,
        httpReqs: 0,
        httpDurations: [],
        journeyDurations: [],
        vusMax: 0,
      });
    }
    return bins.get(second);
  };

  for (const point of points) {
    if (point.time < firstJourneyRequest) continue;
    if ((point.metric === 'http_reqs' || point.metric === 'http_req_duration') && !journeyEndpoints.has(point.endpoint)) continue;
    const second = Math.floor((point.time - firstJourneyRequest) / 1000);
    const bin = binFor(second);
    if (point.metric === 'iterations') bin.iterations += point.value;
    if (point.metric === 'http_reqs') bin.httpReqs += point.value;
    if (point.metric === 'http_req_duration') bin.httpDurations.push(point.value);
    if (point.metric === 'order_journey_duration') bin.journeyDurations.push(point.value);
    if (point.metric === 'vus') bin.vusMax = Math.max(bin.vusMax, point.value);
  }

  const durationSeconds = Number.parseInt(configuredDuration, 10);
  const observedMaxSecond = Math.max(...bins.keys());
  const maxSecond = Number.isFinite(durationSeconds) ? Math.min(observedMaxSecond, durationSeconds - 1) : observedMaxSecond;
  const rows = [];
  for (let second = 0; second <= maxSecond; second += 1) {
    const bin = bins.get(second) || {
      iterations: 0,
      httpReqs: 0,
      httpDurations: [],
      journeyDurations: [],
      vusMax: 0,
    };
    const httpAvg = bin.httpDurations.length ? bin.httpDurations.reduce((sum, value) => sum + value, 0) / bin.httpDurations.length : 0;
    const journeyAvg = bin.journeyDurations.length ? bin.journeyDurations.reduce((sum, value) => sum + value, 0) / bin.journeyDurations.length : 0;
    rows.push([
      second,
      rounded(bin.iterations),
      rounded(bin.httpReqs),
      rounded(httpAvg),
      rounded(percentile(bin.httpDurations, 95)),
      rounded(journeyAvg),
      rounded(percentile(bin.journeyDurations, 95)),
      rounded(bin.vusMax),
    ].join(','));
  }

  writeFileSync(outputPath, `second,iterations,http_reqs,http_duration_avg_ms,http_duration_p95_ms,journey_duration_avg_ms,journey_duration_p95_ms,vus_max\n${rows.join('\n')}\n`);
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
  const captureSeries = seriesScenarios.has(name);
  const rawSeriesPath = captureSeries ? `reports/.raw-${name}.ndjson` : null;
  if (rawSeriesPath) {
    rmSync(path.join(root, rawSeriesPath), { force: true });
  }
  const args = dockerArgs(script, `reports/${name}-summary.json`, rawSeriesPath);
  const start = performance.now();
  const soakSamples = [];
  let result;
  if (name === 'soak') {
    const dockerResult = runDockerAsync(args);
    let dockerFinished = false;
    dockerResult.then(() => {
      dockerFinished = true;
    });
    while (!dockerFinished) {
      const elapsedSeconds = (performance.now() - start) / 1000;
      try {
        const state = await apiState(1);
        soakSamples.push({
          second: Number(elapsedSeconds.toFixed(2)),
          retainedPayloads: state.retainedPayloads,
          retainedBytes: state.retainedBytes,
        });
      } catch {
        // A missed sample must not turn the measurement harness into the system under test.
      }
      await sleep(1000);
    }
    result = await dockerResult;
  } else {
    result = runDocker(args);
  }
  const wallSeconds = (performance.now() - start) / 1000;
  const after = name === 'soak' ? await apiState() : null;
  const output = evidenceHeader({ name, script, configuredDuration, wallSeconds, versionLine }) + cleanOutput(result.output);
  writeFileSync(path.join(reportsDir, `${name}-output.txt`), output);
  if (before) {
    writeFileSync(path.join(reportsDir, 'soak-state-before.json'), `${JSON.stringify(before, null, 2)}\n`);
  }
  if (after) {
    writeFileSync(path.join(reportsDir, 'soak-state-after.json'), `${JSON.stringify(after, null, 2)}\n`);
    writeFileSync(path.join(reportsDir, 'soak-state-series.json'), `${JSON.stringify({ sampleIntervalMs: 1000, samples: soakSamples }, null, 2)}\n`);
  }
  if (captureSeries) {
    writeTimeSeriesCsv(rawSeriesPath, path.join(timeSeriesDir, `${name}.csv`), configuredDuration);
    rmSync(path.join(root, rawSeriesPath), { force: true });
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

const chartBuild = spawnSync(process.execPath, [path.join(root, 'scripts/build-evidence-charts.mjs')], {
  cwd: root,
  encoding: 'utf8',
});
if (chartBuild.stdout) process.stdout.write(chartBuild.stdout);
if (chartBuild.stderr) process.stderr.write(chartBuild.stderr);
if (chartBuild.status !== 0) {
  throw new Error(`evidence chart build exited ${chartBuild.status ?? 1}`);
}
