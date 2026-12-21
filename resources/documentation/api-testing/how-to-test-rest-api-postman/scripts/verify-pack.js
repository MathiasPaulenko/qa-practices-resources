const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');

const root = path.resolve(__dirname, '..');
const port = process.env.PRACTICE_API_PORT || '4020';
const baseUrl = `http://127.0.0.1:${port}`;
const writeReports = process.argv.includes('--write-reports');
const tmpDir = path.join(root, '.tmp-verify');
const reportsDir = path.join(root, 'reports');

const collection = path.join(root, 'collections', 'local-api-workflow.postman_collection.json');
const environment = path.join(root, 'environments', 'local.postman_environment.json');
const iterationData = path.join(root, 'data', 'user-update-cases.json');
const newmanBin = path.join(root, 'node_modules', 'newman', 'bin', 'newman.js');
const postmanBin = path.join(root, 'node_modules', 'postman-cli', 'bin', 'postman.js');

const scenarios = [
  {
    name: 'newman-fixed',
    runner: 'newman',
    mode: 'fixed',
    expect: 'pass',
    report: 'newman-local-output.txt',
    args: [],
  },
  {
    name: 'postman-cli-fixed',
    runner: 'postman-cli',
    mode: 'fixed',
    expect: 'pass',
    report: 'postman-cli-local-output.txt',
    args: [],
  },
  {
    name: 'newman-data-driven',
    runner: 'newman',
    mode: 'fixed',
    expect: 'pass',
    report: 'newman-data-driven-output.txt',
    args: ['--folder', '03 Data-Driven Validation', '--iteration-data', iterationData],
  },
  {
    name: 'postman-cli-data-driven',
    runner: 'postman-cli',
    mode: 'fixed',
    expect: 'pass',
    report: 'postman-cli-data-driven-output.txt',
    args: ['-i', '03 Data-Driven Validation', '--iteration-data', iterationData],
  },
  {
    name: 'newman-broken-validation',
    runner: 'newman',
    mode: 'broken-validation',
    expect: 'fail',
    report: 'newman-broken-validation-output.txt',
    failureEvidence: ['expected response to have status code 422 but got 201'],
    args: ['--bail'],
  },
  {
    name: 'newman-broken-persistence',
    runner: 'newman',
    mode: 'broken-persistence',
    expect: 'fail',
    report: 'newman-broken-persistence-output.txt',
    failureEvidence: ['expected response to have status code 200 but got 404'],
    args: ['--bail'],
  },
];

function startServer(mode) {
  const child = spawn(process.execPath, [path.join(root, 'practice-api', 'server.mjs')], {
    env: { ...process.env, PRACTICE_API_MODE: mode, PRACTICE_API_PORT: port },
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
      throw new Error(`practice API exited early: ${child.stderrText || `code ${child.exitCode}`}`);
    }
    try {
      const response = await fetch(`${baseUrl}/health`);
      if (response.ok) return;
    } catch (_) {
      // The server is still starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 150));
  }
  throw new Error('practice API did not become healthy');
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

function runnerArgs(scenario, jsonPath) {
  if (scenario.runner === 'newman') {
    return [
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
    ];
  }

  return [
    postmanBin,
    'collection',
    'run',
    collection,
    '-e',
    environment,
    ...scenario.args,
    '--no-report-events',
    '--disable-unicode',
    '-r',
    'cli,json',
    '--reporter-json-export',
    jsonPath,
  ];
}

function runRunner(scenario, jsonPath) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, runnerArgs(scenario, jsonPath), {
      cwd: root,
      stdio: ['ignore', 'pipe', 'pipe'],
    });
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

function stripAnsi(text) {
  return text.replace(/\u001b\[[0-9;]*m/g, '');
}

function readJsonIfExists(file) {
  if (!fs.existsSync(file)) return null;
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function summarizeRun(json) {
  const run = json && json.run;
  const newmanStats = run && run.stats;
  const cliSummary = run && run.summary;
  return {
    requests: newmanStats && newmanStats.requests
      ? newmanStats.requests.total
      : cliSummary && cliSummary.executedRequests ? cliSummary.executedRequests.executed : null,
    assertions: newmanStats && newmanStats.assertions
      ? newmanStats.assertions.total
      : cliSummary && cliSummary.tests ? cliSummary.tests.executed : null,
    failures: newmanStats && newmanStats.assertions
      ? newmanStats.assertions.failed
      : cliSummary && cliSummary.tests ? cliSummary.tests.failed : null,
  };
}

async function runScenario(scenario) {
  const server = startServer(scenario.mode);
  const jsonPath = path.join(tmpDir, `${scenario.name}.json`);
  try {
    await waitForServer(server);
    const result = await runRunner(scenario, jsonPath);
    const cleanOutput = stripAnsi(result.output);
    const passed = result.code === 0;
    const failureEvidenceMet = (scenario.failureEvidence || []).every((needle) => cleanOutput.includes(needle));
    const expectationMet = scenario.expect === 'pass' ? passed : !passed && failureEvidenceMet;
    const stats = summarizeRun(readJsonIfExists(jsonPath));

    if (writeReports) {
      fs.writeFileSync(path.join(reportsDir, scenario.report), cleanOutput, 'utf8');
    }

    return { scenario, result: { ...result, output: cleanOutput }, expectationMet, failureEvidenceMet, stats };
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
    schema: 'postman-practice-pack-coverage/v1',
    api: 'practice-api/server.mjs',
    collection: 'collections/local-api-workflow.postman_collection.json',
    environment: 'environments/local.postman_environment.json',
    dataFile: 'data/user-update-cases.json',
    dataRows: JSON.parse(fs.readFileSync(iterationData, 'utf8')).length,
    scenarios: Object.fromEntries(outcomes.map(({ scenario, result, failureEvidenceMet, stats }) => [
      scenario.name,
      {
        runner: scenario.runner,
        mode: scenario.mode,
        expected: scenario.expect,
        exitCode: result.code,
        failureEvidenceMet,
        failureEvidence: scenario.failureEvidence || [],
        requests: stats.requests,
        assertionsExecuted: stats.assertions,
        assertionsFailed: stats.failures,
      },
    ])),
    discriminatingCases: [
      'broken-validation makes POST /users accept invalid-email as 201; the negative assertion must fail expecting 422',
      'broken-persistence skips writes after POST /users; the read-after-write assertion must fail expecting 200 but receiving 404',
    ],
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
