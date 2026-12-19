const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');

const root = path.resolve(__dirname, '..');
const port = process.env.FINFLOW_PORT || '4010';
const baseUrl = `http://127.0.0.1:${port}`;
const writeReports = process.argv.includes('--write-reports');
const newmanBin = path.join(root, 'node_modules', 'newman', 'bin', 'newman.js');
const tmpDir = path.join(root, '.tmp-newman');
const reportsDir = path.join(root, 'reports');

const collection = path.join(root, 'collections', 'FinFlow-Payments-v3.json');
const environment = path.join(root, 'environments', 'local.json');

const scenarios = [
  {
    name: 'smoke',
    mode: 'fixed',
    report: 'smoke-output.txt',
    expect: 'pass',
    args: [],
  },
  {
    name: 'payments-data',
    mode: 'fixed',
    report: 'payments-data-output.txt',
    expect: 'pass',
    args: ['--folder', 'Payment Cases', '--iteration-data', path.join(root, 'data', 'payments-test-data.csv')],
  },
  {
    name: 'refunds-regression',
    mode: 'regression',
    report: 'refunds-regression-output.txt',
    expect: 'fail',
    failureEvidence: [
      'expected response to have status code 201 but got 422',
      "expected 'RFN-2025-RETRY' to deeply equal 'RFN-2025-OK'",
    ],
    args: ['--folder', 'Refunds', '--iteration-data', path.join(root, 'data', 'refunds-edge-cases.json')],
  },
  {
    name: 'refunds-fixed',
    mode: 'fixed',
    report: 'refunds-fixed-output.txt',
    expect: 'pass',
    args: ['--folder', 'Refunds', '--iteration-data', path.join(root, 'data', 'refunds-edge-cases.json')],
  },
];

function startServer(mode) {
  const child = spawn(process.execPath, [path.join(root, 'server', 'finflow-mock.js')], {
    env: { ...process.env, FINFLOW_MODE: mode, FINFLOW_PORT: port },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  child.stderrText = '';
  child.stderr.on('data', (chunk) => {
    child.stderrText += chunk.toString();
  });
  return child;
}

async function waitForServer(child) {
  for (let attempt = 0; attempt < 60; attempt += 1) {
    if (child.exitCode !== null) {
      throw new Error(`mock server exited early: ${child.stderrText || `code ${child.exitCode}`}`);
    }
    try {
      const response = await fetch(`${baseUrl}/health`);
      if (response.ok) return;
    } catch (_) {
      // Server is still starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 150));
  }
  throw new Error('mock server did not become healthy');
}

function stopServer(child) {
  return new Promise((resolve) => {
    if (child.exitCode !== null) return resolve();
    child.once('exit', () => resolve());
    child.kill();
    setTimeout(() => {
      if (child.exitCode === null) child.kill('SIGKILL');
      resolve();
    }, 1500).unref();
  });
}

function runNewman(scenario, jsonPath) {
  const args = [
    newmanBin,
    'run',
    collection,
    '-e',
    environment,
    ...scenario.args,
    '--reporters',
    'cli,json',
    '--reporter-json-export',
    jsonPath,
    '--color',
    'off',
    '--bail',
  ];

  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, args, { cwd: root, stdio: ['ignore', 'pipe', 'pipe'] });
    let output = '';
    child.stdout.on('data', (chunk) => {
      output += chunk.toString();
    });
    child.stderr.on('data', (chunk) => {
      output += chunk.toString();
    });
    child.on('error', reject);
    child.on('exit', (code) => resolve({ code, output }));
  });
}

function readJsonIfExists(file) {
  if (!fs.existsSync(file)) return null;
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function stripAnsi(text) {
  return text.replace(/\u001b\[[0-9;]*m/g, '');
}

function summarize(json) {
  const stats = json && json.run && json.run.stats;
  if (!stats) return { requests: null, assertions: null, failures: null };
  return {
    requests: stats.requests ? stats.requests.total : null,
    assertions: stats.assertions ? stats.assertions.total : null,
    failures: stats.assertions ? stats.assertions.failed : null,
  };
}

function countCsvRows(file) {
  return fs.readFileSync(file, 'utf8').trim().split(/\r?\n/).length - 1;
}

async function runScenario(scenario) {
  const server = startServer(scenario.mode);
  const jsonPath = path.join(tmpDir, `${scenario.name}.json`);
  try {
    await waitForServer(server);
    const result = await runNewman(scenario, jsonPath);
    const passed = result.code === 0;
    const failureEvidenceMet = (scenario.failureEvidence || []).every((needle) => result.output.includes(needle));
    const expectationMet = scenario.expect === 'pass' ? passed : !passed && failureEvidenceMet;
    const stats = summarize(readJsonIfExists(jsonPath));

    if (writeReports) {
      fs.writeFileSync(path.join(reportsDir, scenario.report), stripAnsi(result.output), 'utf8');
    }

    return { scenario, result, expectationMet, failureEvidenceMet, stats };
  } finally {
    await stopServer(server);
  }
}

async function main() {
  fs.rmSync(tmpDir, { recursive: true, force: true });
  fs.mkdirSync(tmpDir, { recursive: true });
  fs.mkdirSync(reportsDir, { recursive: true });

  const outcomes = [];
  for (const scenario of scenarios) {
    outcomes.push(await runScenario(scenario));
  }

  const coverage = {
    schema: 'finflow-pack-coverage/v1',
    mock: 'server/finflow-mock.js',
    collection: 'collections/FinFlow-Payments-v3.json',
    environment: 'environments/local.json',
    dataFiles: {
      'data/payments-test-data.csv': {
        rows: countCsvRows(path.join(root, 'data', 'payments-test-data.csv')),
        format: 'csv',
      },
      'data/refunds-edge-cases.json': {
        rows: JSON.parse(fs.readFileSync(path.join(root, 'data', 'refunds-edge-cases.json'), 'utf8')).length,
        format: 'json',
      },
    },
    scenarios: Object.fromEntries(outcomes.map(({ scenario, result, failureEvidenceMet, stats }) => [
      scenario.name,
      {
        mode: scenario.mode,
        expected: scenario.expect,
        exitCode: result.code,
        failureEvidenceMet,
        requests: stats.requests,
        assertionsExecuted: stats.assertions,
        assertionsFailed: stats.failures,
      },
    ])),
    discriminatingCase: 'duplicate-charge-retry returns 422/RFN-2025-RETRY in regression mode and 201/RFN-2025-OK in fixed mode',
  };

  if (writeReports) {
    fs.writeFileSync(path.join(reportsDir, 'pack-coverage.json'), `${JSON.stringify(coverage, null, 2)}\n`, 'utf8');
  }

  for (const { scenario, result, expectationMet, stats } of outcomes) {
    const state = expectationMet ? 'ok' : 'FAILED';
    console.log(`${state} ${scenario.name}: exit=${result.code}, requests=${stats.requests}, assertions=${stats.assertions}, failed=${stats.failures}`);
  }

  fs.rmSync(tmpDir, { recursive: true, force: true });

  if (outcomes.some((outcome) => !outcome.expectationMet)) {
    process.exitCode = 1;
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
