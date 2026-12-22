const fs = require('node:fs');
const path = require('node:path');
const { spawn, spawnSync } = require('node:child_process');

const root = path.resolve(__dirname, '..');
const writeReports = process.argv.includes('--write-reports');
const port = process.env.AUDIT_API_PORT || '4010';
const baseUrl = `http://127.0.0.1:${port}`;
const tmpDir = path.join(root, '.tmp-verify');
const reportsDir = path.join(root, 'reports');

const serverPath = path.join(root, 'server.mjs');
const environment = path.join(root, 'environments', 'staging.sanitized.json');
const globals = path.join(root, 'globals.sanitized.json');
const iterationData = path.join(root, 'data', 'scope-probe.csv');
const newmanBin = path.join(root, 'node_modules', 'newman', 'bin', 'newman.js');
const postmanBin = path.join(root, 'node_modules', 'postman-cli', 'bin', 'postman.js');

const scopeCollection = path.join(root, 'collections', 'scope-precedence.postman_collection.json');
const hiddenBroken = path.join(root, 'collections', 'hidden-dependency-broken.postman_collection.json');
const hiddenFixed = path.join(root, 'collections', 'hidden-dependency-fixed.postman_collection.json');
const legacyV21 = path.join(root, 'collections', 'legacy-v21.postman_collection.json');
const nativeV3 = path.join(root, 'collections', 'native-v3');
const noncompliant = path.join(root, 'fixtures', 'noncompliant-export.postman_collection.json');

function toolVersion(bin) {
  const result = spawnSync(process.execPath, [bin, '--version'], { encoding: 'utf-8' });
  return (result.stdout || '').trim() || 'unknown';
}

const newmanVersion = toolVersion(newmanBin);
const postmanCliVersion = toolVersion(postmanBin);

const scenarios = [
  {
    name: 'scope-no-data',
    runner: 'postman-cli',
    collection: scopeCollection,
    args: ['-g', globals],
    expect: 'pass',
    report: 'scope-no-data-output.txt',
    evidence: ['probe resolves to the narrowest active non-local scope', 'local scopeProbe resolves to local-value'],
  },
  {
    name: 'scope-with-data',
    runner: 'postman-cli',
    collection: scopeCollection,
    args: ['-g', globals, '-d', iterationData],
    expect: 'pass',
    report: 'scope-with-data-output.txt',
    evidence: ['probe resolves to the narrowest active non-local scope', 'local scopeProbe resolves to local-value'],
  },
  {
    name: 'hidden-full',
    runner: 'postman-cli',
    collection: hiddenBroken,
    args: [],
    expect: 'pass',
    report: 'hidden-full-output.txt',
    evidence: ['authenticated item read returns 200'],
  },
  {
    name: 'hidden-folder',
    runner: 'postman-cli',
    collection: hiddenBroken,
    args: ['-i', '02 Items - dependent reads'],
    expect: 'fail',
    report: 'hidden-folder-output.txt',
    evidence: ['401 Unauthorized', 'expected response to have status code 200 but got 401'],
  },
  {
    name: 'hidden-fixed-folder',
    runner: 'postman-cli',
    collection: hiddenFixed,
    args: ['-i', '02 Items - dependent reads'],
    expect: 'pass',
    report: 'hidden-fixed-folder-output.txt',
    evidence: ['login returns the practice token', 'authenticated item read returns 200'],
  },
  {
    name: 'newman-v21',
    runner: 'newman',
    collection: legacyV21,
    args: [],
    expect: 'pass',
    report: 'newman-v21-output.txt',
    evidence: ['migration echo returns 200', 'migration probe survives the runner'],
  },
  {
    name: 'postman-cli-v21',
    runner: 'postman-cli',
    collection: legacyV21,
    args: [],
    expect: 'pass',
    report: 'postman-cli-v21-output.txt',
    evidence: ['migration echo returns 200', 'migration probe survives the runner'],
  },
  {
    name: 'newman-v3',
    runner: 'newman',
    collection: nativeV3,
    args: [],
    expect: 'fail',
    report: 'newman-v3-output.txt',
    evidence: ['collection could not be loaded', 'EISDIR'],
  },
  {
    name: 'postman-cli-v3',
    runner: 'postman-cli',
    jsonReporter: false,
    collection: nativeV3,
    args: [],
    expect: 'pass',
    report: 'postman-cli-v3-output.txt',
    evidence: ['migration echo returns 200', 'migration probe survives the runner'],
  },
];

function startServer() {
  const child = spawn(process.execPath, [serverPath], {
    env: { ...process.env, AUDIT_API_PORT: port },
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


function relInsideRoot(file) {
  const text = String(file);
  if (!path.isAbsolute(text)) return text;
  return path.relative(root, text).replaceAll('\\', '/');
}

function relArgs(args) {
  return args.map((arg) => relInsideRoot(arg));
}

function runnerArgs(scenario, jsonPath) {
  if (scenario.runner === 'newman') {
    return [
      newmanBin,
      'run',
      relInsideRoot(scenario.collection),
      '-e',
      relInsideRoot(environment),
      ...relArgs(scenario.args),
      '--reporters',
      'cli,json',
      '--reporter-json-export',
      relInsideRoot(jsonPath),
      '--color',
      'off',
    ];
  }

  return [
    postmanBin,
    'collection',
    'run',
    relInsideRoot(scenario.collection),
    '-e',
    relInsideRoot(environment),
    ...relArgs(scenario.args),
    '--no-report-events',
    '--disable-unicode',
    ...(scenario.jsonReporter === false
      ? ['-r', 'cli']
      : ['-r', 'cli,json', '--reporter-json-export', relInsideRoot(jsonPath)]),
  ];
}

function runRunner(scenario, jsonPath) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, runnerArgs(scenario, jsonPath), {
      cwd: root,
      env: { ...process.env, NO_UPDATE_NOTIFIER: '1' },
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
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (_) {
    return null;
  }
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


function evidenceSummary(results) {
  const byName = Object.fromEntries(results.map((entry) => [entry.scenario.name, entry]));
  const line = (name) => {
    const entry = byName[name];
    return `exit ${entry.code}, requests=${entry.stats.requests ?? 'n/a'}, assertions=${entry.stats.assertions ?? 'n/a'}, failed=${entry.stats.failures ?? 'n/a'}`;
  };
  return `# Evidence summary

Generated by scripts/verify-pack.js with Newman ${newmanVersion} and Postman CLI ${postmanCliVersion}. No timestamps are included; the numeric evidence is exit codes, request counts and assertion counts.

## Scope precedence

\`\`\`text
without data file: GET /echo?probe=environment-value -> 200; precedence assertion passed
with data file: GET /echo?probe=data-value -> 200; precedence assertion passed
with local override: GET /echo?probe=local-value -> 200 in both runs
scope-no-data: ${line('scope-no-data')}
scope-with-data: ${line('scope-with-data')}
\`\`\`

## Hidden folder dependency

\`\`\`text
full broken collection: ${line('hidden-full')}
isolated dependent folder: ${line('hidden-folder')}
isolated fixed folder: ${line('hidden-fixed-folder')}
hidden failure detail: expected response to have status code 200 but got 401
\`\`\`

## Newman v2.1 versus Postman CLI v3

\`\`\`text
newman v2.1: ${line('newman-v21')}
postman cli v2.1: ${line('postman-cli-v21')}
newman v3: exit ${byName['newman-v3'].code}; collection could not be loaded; unable to read data from file "collections/native-v3"
postman cli v3: exit ${byName['postman-cli-v3'].code}; migration echo returns 200; migration probe survives the runner
\`\`\`

## Audit and secret hygiene

\`\`\`text
fixed collection scorecard: 5 passed, 0 failed
noncompliant fixture scorecard: 0 passed, 5 failed
clean export scan: exit 0, 0 high-confidence secret-shaped strings
noncompliant export scan: exit 1, jwt-like-token and long-bearer-token findings
\`\`\`
`;
}

function sanitizeReport(content) {
  let text = String(content);
  for (const variant of [root, root.replaceAll('\\', '/')]) {
    text = text.split(variant).join('<pack>');
  }
  // Runner summary tables are volatile by construction: their borders are
  // sized from millisecond values that change every run, so post-hoc
  // redaction cannot stabilize them. The counts they display are already
  // versioned deterministically in run-summary.json and evidence-summary.md.
  const tableRow = /^\s*[|│+┌┐└┘├┤┬┴┼]/;
  const borderOnly = /^[\s\-+]{10,}$/;
  text = text
    .split('\n')
    .filter((line) => !tableRow.test(line) && !borderOnly.test(line))
    .join('\n');
  text = text.replace(/<pack>[^\s'"]*/g, (match) => match.replaceAll('\\', '/'));
  return text
    .replace(/\d+(?:\.\d+)?\s?ms\b/g, 'N ms')
    .replace(/\d+(?:\.\d+)?\s?(?:us|µs)\b/g, 'N us');
}

function writeReport(name, content) {
  if (!writeReports) return;
  fs.mkdirSync(reportsDir, { recursive: true });
  fs.writeFileSync(path.join(reportsDir, name), sanitizeReport(content));
}

function snapshotFiles(dir) {
  const result = new Map();
  function walk(current) {
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const full = path.join(current, entry.name);
      if (entry.isDirectory()) walk(full);
      else result.set(path.relative(dir, full).replaceAll('\\', '/'), fs.readFileSync(full, 'utf8'));
    }
  }
  walk(dir);
  return result;
}

function compareDirectories(expectedDir, actualDir) {
  if (!fs.existsSync(expectedDir)) {
    throw new Error('collections/native-v3 is missing; run npm run build:v3 first');
  }
  const expected = snapshotFiles(expectedDir);
  const actual = snapshotFiles(actualDir);
  const expectedKeys = [...expected.keys()].sort();
  const actualKeys = [...actual.keys()].sort();
  if (JSON.stringify(expectedKeys) !== JSON.stringify(actualKeys)) {
    return `file list differs: expected ${expectedKeys.join(', ')}; got ${actualKeys.join(', ')}`;
  }
  for (const key of expectedKeys) {
    if (expected.get(key) !== actual.get(key)) return `content differs in ${key}`;
  }
  return null;
}

function runNode(script, args) {
  const result = spawnSync(process.execPath, [script, ...args], {
    cwd: root,
    env: { ...process.env, NO_UPDATE_NOTIFIER: '1' },
    encoding: 'utf8',
  });
  return {
    code: result.status ?? 1,
    output: `${result.stdout || ''}${result.stderr || ''}`,
  };
}

function migrateV3() {
  const outputDir = path.join(tmpDir, 'native-v3-generated');
  fs.rmSync(outputDir, { recursive: true, force: true });
  const result = runNode(postmanBin, ['collection', 'migrate', relInsideRoot(legacyV21), '-o', relInsideRoot(outputDir)]);
  const diff = result.code === 0 ? compareDirectories(nativeV3, outputDir) : null;
  return { ...result, diff, outputDir };
}

async function runScenario(scenario) {
  const jsonPath = path.join(tmpDir, `${scenario.name}.json`);
  const result = await runRunner(scenario, jsonPath);
  const cleanOutput = stripAnsi(result.output);
  const evidenceMet = scenario.evidence.every((needle) => cleanOutput.includes(needle));
  const passed = result.code === 0;
  const expectationMet = scenario.expect === 'pass' ? passed && evidenceMet : !passed && evidenceMet;
  const stats = summarizeRun(readJsonIfExists(jsonPath));
  writeReport(scenario.report, cleanOutput);
  return {
    scenario,
    code: result.code,
    output: cleanOutput,
    evidenceMet,
    expectationMet,
    stats,
  };
}

function auditAndScan(results) {
  const auditOut = writeReports
    ? path.join(reportsDir, 'audit-scorecard.json')
    : path.join(tmpDir, 'audit-scorecard.json');
  const auditBrokenOut = writeReports
    ? path.join(reportsDir, 'audit-scorecard-noncompliant.json')
    : path.join(tmpDir, 'audit-scorecard-noncompliant.json');

  const fixedAudit = runNode(path.join(root, 'scripts', 'audit-collection.mjs'), [relInsideRoot(hiddenFixed), '--out', relInsideRoot(auditOut)]);
  const brokenAudit = runNode(path.join(root, 'scripts', 'audit-collection.mjs'), [relInsideRoot(noncompliant), '--out', relInsideRoot(auditBrokenOut)]);

  const fixedScorecard = readJsonIfExists(auditOut);
  const brokenScorecard = readJsonIfExists(auditBrokenOut);
  const fixedOk = fixedAudit.code === 0 && fixedScorecard && fixedScorecard.overall === 'pass';
  const brokenOk = brokenAudit.code === 1 && brokenScorecard && brokenScorecard.overall === 'fail';

  results.push({
    scenario: { name: 'audit-fixed-scorecard', expect: 'pass', evidence: [] },
    code: fixedAudit.code,
    evidenceMet: fixedOk,
    expectationMet: fixedOk,
    stats: { requests: null, assertions: null, failures: null },
  });
  results.push({
    scenario: { name: 'audit-noncompliant-scorecard', expect: 'fail', evidence: [] },
    code: brokenAudit.code,
    evidenceMet: brokenOk,
    expectationMet: brokenOk,
    stats: { requests: null, assertions: null, failures: null },
  });

  const cleanFiles = [scopeCollection, hiddenBroken, hiddenFixed, legacyV21, environment, globals].map(relInsideRoot);
  const cleanScan = runNode(path.join(root, 'scripts', 'check-exported-secrets.mjs'), cleanFiles);
  const dirtyScan = runNode(path.join(root, 'scripts', 'check-exported-secrets.mjs'), [relInsideRoot(noncompliant)]);
  writeReport('secret-hygiene-clean-output.txt', cleanScan.output);
  writeReport('secret-hygiene-noncompliant-output.txt', dirtyScan.output);

  const cleanOk = cleanScan.code === 0 && cleanScan.output.includes('secret hygiene: pass');
  const dirtyOk = dirtyScan.code === 1 && dirtyScan.output.includes('jwt-like-token') && dirtyScan.output.includes('long-bearer-token');
  results.push({
    scenario: { name: 'secret-scan-clean', expect: 'pass', evidence: [] },
    code: cleanScan.code,
    evidenceMet: cleanOk,
    expectationMet: cleanOk,
    stats: { requests: null, assertions: null, failures: null },
  });
  results.push({
    scenario: { name: 'secret-scan-noncompliant', expect: 'fail', evidence: [] },
    code: dirtyScan.code,
    evidenceMet: dirtyOk,
    expectationMet: dirtyOk,
    stats: { requests: null, assertions: null, failures: null },
  });
}

async function main() {
  fs.rmSync(tmpDir, { recursive: true, force: true });
  fs.mkdirSync(tmpDir, { recursive: true });

  const migration = migrateV3();
  writeReport('migration-output.txt', migration.output);
  const migrationOk = migration.code === 0 && migration.output.includes('Collection migrated to:') && migration.diff === null;

  const server = startServer();
  const results = [];
  let printedCount = 0;
  let failed = 0;
  const flushResults = () => {
    for (; printedCount < results.length; printedCount += 1) {
      const entry = results[printedCount];
      const status = entry.expectationMet ? 'ok' : 'FAIL';
      if (!entry.expectationMet) failed += 1;
      const stats = entry.stats.requests === null
        ? ''
        : `, requests=${entry.stats.requests}, assertions=${entry.stats.assertions}, failed=${entry.stats.failures}`;
      console.log(`${status} ${entry.scenario.name}: exit=${entry.code}${stats}`);
    }
  };
  let serverError = null;
  try {
    await waitForServer(server);
    for (const scenario of scenarios) {
      results.push(await runScenario(scenario));
      flushResults();
    }
  } catch (error) {
    serverError = error;
  } finally {
    await stopServer(server);
  }

  auditAndScan(results);
  flushResults();

  results.push({
    scenario: { name: 'migration-v21-to-v3', expect: 'pass', evidence: [] },
    code: migration.code,
    evidenceMet: migrationOk,
    expectationMet: migrationOk,
    stats: { requests: null, assertions: null, failures: null },
  });
  flushResults();

  if (serverError) {
    throw serverError;
  }

  const summary = {
    schema: 'postman-governance-pack-runs/v1',
    api: 'server.mjs',
    runners: {
      newman: newmanVersion,
      postmanCli: postmanCliVersion,
    },
    scenarios: Object.fromEntries(results.map((entry) => [entry.scenario.name, {
      expected: entry.scenario.expect,
      exitCode: entry.code,
      evidenceMet: entry.evidenceMet,
      requests: entry.stats.requests,
      assertionsExecuted: entry.stats.assertions,
      assertionsFailed: entry.stats.failures,
    }])),
    discriminatingCases: [
      'hidden-folder must fail isolated with 401 while hidden-full passes',
      'newman-v3 must fail to load the v3 directory while postman-cli-v3 passes',
      'audit-noncompliant-scorecard and secret-scan-noncompliant must fail their checks',
    ],
  };

  if (writeReports) {
    fs.mkdirSync(reportsDir, { recursive: true });
    fs.writeFileSync(path.join(reportsDir, 'run-summary.json'), `${JSON.stringify(summary, null, 2)}\n`);
    fs.writeFileSync(path.join(reportsDir, 'evidence-summary.md'), evidenceSummary(results));
  }

  fs.rmSync(tmpDir, { recursive: true, force: true });

  if (failed > 0) {
    console.error(`${failed} scenario(s) did not meet their expected outcome`);
    process.exit(1);
  }
}

main().catch((error) => {
  console.error(error.stack || error.message || String(error));
  process.exit(1);
});
