import { spawn } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { performance } from 'node:perf_hooks';

const root = process.cwd();
const port = 4021;
const baseUrl = `http://127.0.0.1:${port}`;
const server = spawn(process.execPath, ['mock-api.mjs'], {
  cwd: root,
  env: { ...process.env, PORT: String(port) },
  stdio: ['ignore', 'pipe', 'pipe'],
});

const results = [];

function record(name, ok, detail = '') {
  results.push({ name, ok, detail });
  console.log(`${ok ? 'ok' : 'not ok'} ${name}${detail ? `: ${detail}` : ''}`);
}

async function waitForApi() {
  const deadline = Date.now() + 5000;
  while (Date.now() < deadline) {
    try {
      const response = await fetch(`${baseUrl}/health`);
      if (response.ok) return;
    } catch {
      // server is still starting
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error('practice API did not start');
}

async function json(response) {
  return response.json();
}

function readCsvRows(relativePath) {
  const file = path.join(root, relativePath);
  if (!existsSync(file)) return [];
  const [headerLine, ...lines] = readFileSync(file, 'utf8').trim().split(/\r?\n/);
  const headers = headerLine.split(',');
  return lines.filter(Boolean).map((line) => Object.fromEntries(line.split(',').map((value, index) => [headers[index], Number(value)])));
}

function average(rows) {
  if (!rows.length) return 0;
  return rows.reduce((sum, value) => sum + value, 0) / rows.length;
}

try {
  await waitForApi();

  const invalidLogin = await fetch(`${baseUrl}/auth/token`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email: 'load@qapractices.dev', password: 'wrong' }),
  });
  record('invalid login is rejected', invalidLogin.status === 401, `HTTP ${invalidLogin.status}`);

  const missingAuth = await fetch(`${baseUrl}/orders?status=pending`);
  record('missing bearer token is rejected', missingAuth.status === 401, `HTTP ${missingAuth.status}`);

  const login = await fetch(`${baseUrl}/auth/token`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email: 'load@qapractices.dev', password: 'correct-horse' }),
  });
  const loginBody = await json(login);
  record('practice login returns the seeded token', login.status === 200 && loginBody.access_token === 'load-test-token');

  const headers = { authorization: 'Bearer load-test-token', 'content-type': 'application/json' };
  const pending = await fetch(`${baseUrl}/orders?status=pending&limit=20`, { headers });
  const pendingBody = await json(pending);
  record('seeded pending orders keep their shape', pending.status === 200 && pendingBody.data.length === 2, `count=${pendingBody.data?.length}`);

  const invalidOrder = await fetch(`${baseUrl}/orders`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ items: [{ sku: 'QAP-LOAD-042', quantity: 0 }] }),
  });
  const invalidOrderBody = await json(invalidOrder);
  record('invalid order quantity returns the oracle error', invalidOrder.status === 422 && invalidOrderBody.error === 'ORDER_ITEMS_INVALID', `HTTP ${invalidOrder.status}`);

  const validOrder = await fetch(`${baseUrl}/orders`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ items: [{ sku: 'QAP-LOAD-042', quantity: 1 }] }),
  });
  record('valid order is accepted', validOrder.status === 201, `HTTP ${validOrder.status}`);

  const degradationHeaders = {
    ...headers,
    'x-load-profile': 'degrading',
    'x-load-run': 'verify-pack',
  };
  const firstStart = performance.now();
  await fetch(`${baseUrl}/orders?status=pending`, { headers: degradationHeaders });
  const firstMs = performance.now() - firstStart;
  await new Promise((resolve) => setTimeout(resolve, 5200));
  const secondStart = performance.now();
  await fetch(`${baseUrl}/orders?status=pending`, { headers: degradationHeaders });
  const secondMs = performance.now() - secondStart;
  record('degrading profile measurably slows order reads', secondMs > firstMs + 80, `before=${firstMs.toFixed(1)}ms after=${secondMs.toFixed(1)}ms`);

  const users = readFileSync(path.join(root, 'data/users.csv'), 'utf8').trim().split('\n');
  record('CSV data feeds two practice users', users.length === 3 && users[1].includes('load@qapractices.dev'));

  const closed = readFileSync(path.join(root, 'scenarios/closed-workload.js'), 'utf8');
  const open = readFileSync(path.join(root, 'scenarios/open-workload.js'), 'utf8');
  record('closed workload uses a fixed user pool', closed.includes("executor: 'constant-vus'"));
  record('open workload uses a fixed arrival rate', open.includes("executor: 'constant-arrival-rate'") && open.includes('preAllocatedVUs'));

  const failScript = readFileSync(path.join(root, 'scenarios/threshold-fail-smoke.js'), 'utf8');
  record('threshold failure probe is intentionally impossible', failScript.includes('p(95)<1'));

  const workflowPath = path.join(root, '.github/workflows/k6-load.yml');
  const workflow = existsSync(workflowPath) ? readFileSync(workflowPath, 'utf8') : '';
  record('CI workflow pins k6 2.4.0 and generates the archived summary', workflow.includes('grafana/k6:2.4.0') && workflow.includes('--summary-export'));

  const summaryPath = path.join(root, 'reports/evidence-summary.json');
  const summary = existsSync(summaryPath) ? JSON.parse(readFileSync(summaryPath, 'utf8')) : null;
  const thresholdEvidence = summary?.scenarios?.find((item) => item.scenario === 'threshold-fail');
  record('versioned evidence proves the failing threshold exit code', thresholdEvidence?.exitCode === 99, `exit=${thresholdEvidence?.exitCode}`);

  const closedSeries = readCsvRows('reports/timeseries/closed-workload.csv');
  const openSeries = readCsvRows('reports/timeseries/open-workload.csv');
  const requiredSeriesHeaders = ['second', 'iterations', 'http_reqs', 'http_duration_avg_ms', 'http_duration_p95_ms', 'journey_duration_avg_ms', 'journey_duration_p95_ms', 'vus_max'];
  const seriesShapeOk = [closedSeries, openSeries].every((rows) => rows.length === 35 && requiredSeriesHeaders.every((header) => header in rows[0]));
  record('closed and open workloads keep per-second time series', seriesShapeOk, `closed=${closedSeries.length} open=${openSeries.length}`);

  const lateClosedRate = average(closedSeries.slice(-10).map((row) => row.iterations));
  const lateOpenRate = average(openSeries.slice(-10).map((row) => row.iterations));
  record('open workload time series proves sustained arrival pressure', lateOpenRate > lateClosedRate * 1.5 && lateOpenRate > 15, `closed=${lateClosedRate.toFixed(1)}/s open=${lateOpenRate.toFixed(1)}/s`);

  const soakSeries = readCsvRows('reports/timeseries/soak.csv');
  record('soak time series excludes the incomplete drain second', soakSeries.length === 90, `rows=${soakSeries.length}`);

  const soakStateSeriesPath = path.join(root, 'reports/soak-state-series.json');
  const soakStateSeries = existsSync(soakStateSeriesPath) ? JSON.parse(readFileSync(soakStateSeriesPath, 'utf8')) : null;
  const soakSamples = soakStateSeries?.samples || [];
  const firstSoakSample = soakSamples[0] || {};
  const lastSoakSample = soakSamples.at(-1) || {};
  record('soak state series records cumulative retention', soakSamples.length >= 80 && lastSoakSample.retainedBytes > firstSoakSample.retainedBytes + 1000000, `samples=${soakSamples.length} bytes=${lastSoakSample.retainedBytes}`);

  const closedOpenChartPath = path.join(root, 'reports/charts/closed-open-throughput.svg');
  const soakChartPath = path.join(root, 'reports/charts/soak-leak-curve.svg');
  const closedOpenChart = existsSync(closedOpenChartPath) ? readFileSync(closedOpenChartPath, 'utf8') : '';
  const soakChart = existsSync(soakChartPath) ? readFileSync(soakChartPath, 'utf8') : '';
  const closedOpenMobileChartPath = path.join(root, 'reports/charts/closed-open-throughput-mobile.svg');
  const soakMobileChartPath = path.join(root, 'reports/charts/soak-leak-curve-mobile.svg');
  const closedOpenMobileChart = existsSync(closedOpenMobileChartPath) ? readFileSync(closedOpenMobileChartPath, 'utf8') : '';
  const soakMobileChart = existsSync(soakMobileChartPath) ? readFileSync(soakMobileChartPath, 'utf8') : '';
  record('workload evidence chart is generated from measured series', closedOpenChart.includes('<svg') && closedOpenChart.includes('Closed model') && closedOpenChart.includes('Open model') && closedOpenChart.length > 5000, `bytes=${closedOpenChart.length}`);
  record('workload evidence chart keeps a readable mobile variant', closedOpenMobileChart.includes('<svg') && closedOpenMobileChart.includes('Closed model') && closedOpenMobileChart.length > 4000, `bytes=${closedOpenMobileChart.length}`);
  record('soak evidence chart correlates latency with retained bytes', soakChart.includes('<svg') && soakChart.includes('Retained bytes') && soakChart.includes('journey') && soakChart.length > 5000, `bytes=${soakChart.length}`);
  record('soak evidence chart keeps a readable mobile variant', soakMobileChart.includes('<svg') && soakMobileChart.includes('Retained bytes') && soakMobileChart.length > 4000, `bytes=${soakMobileChart.length}`);
  const compactWorkloadCopy = closedOpenMobileChart.includes('Closed vs open workload degradation') && closedOpenMobileChart.includes('and open-workload.csv. Closed VUs are fixed');
  const compactSoakCopy = soakMobileChart.includes('Soak canary: latency and retained state') && soakMobileChart.includes('and reports/soak-state-series.json.');
  record('mobile evidence charts use compact titles and split source lines', compactWorkloadCopy && compactSoakCopy);

  if (results.some((item) => !item.ok)) {
    process.exitCode = 1;
  }
} finally {
  server.kill();
}
