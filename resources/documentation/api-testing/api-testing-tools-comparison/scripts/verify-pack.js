const { spawn } = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');

const ROOT = path.resolve(__dirname, '..');
const RESULTS = path.join(ROOT, 'results');
const POSTMAN = path.join('node_modules', 'postman-cli', 'bin', 'postman.js');
const NEWMAN = path.join('node_modules', 'newman', 'bin', 'newman.js');
const BRU = path.join('node_modules', '@usebruno', 'cli', 'bin', 'bru.js');
const ANSI_RE = /\x1b\[[0-9;?]*[a-zA-Z]/g;

function sha256(text) {
  return crypto.createHash('sha256').update(text, 'utf8').digest('hex');
}

function normalize(text) {
  let clean = text.replace(ANSI_RE, '').replace(/\r\n/g, '\n');
  for (const variant of new Set([ROOT, ROOT.replace(/\\/g, '/')])) {
    clean = clean.split(variant).join('<pack>');
  }
  return clean;
}

function requestJson(method, url) {
  return new Promise((resolve, reject) => {
    const req = http.request(url, { method }, (res) => {
      let body = '';
      res.on('data', (chunk) => { body += chunk; });
      res.on('end', () => {
        try {
          resolve({ status: res.statusCode, body: JSON.parse(body || '{}') });
        } catch (error) {
          reject(error);
        }
      });
    });
    req.on('error', reject);
    req.setTimeout(1000, () => req.destroy(new Error('request timed out')));
    req.end();
  });
}

async function waitForHealth(retries = 40) {
  for (let attempt = 0; attempt < retries; attempt += 1) {
    try {
      const result = await requestJson('GET', 'http://127.0.0.1:4021/health');
      if (result.status === 200 && result.body.service === 'payfuse-checkout-practice') {
        return true;
      }
      if (result.status === 200) {
        throw new Error('port 4021 is serving a different application; stop it before running this pack');
      }
    } catch (error) {
      if (error.message.startsWith('port 4021')) throw error;
    }
    await new Promise((resolve) => setTimeout(resolve, 150));
  }
  return false;
}

async function resetApi() {
  const result = await requestJson('POST', 'http://127.0.0.1:4021/reset');
  if (result.status !== 200 || result.body.reset !== true) {
    throw new Error(`practice API reset failed with status ${result.status}`);
  }
}

function insoBinary() {
  if (process.env.INSO_BIN) return process.env.INSO_BIN;
  const executable = process.platform === 'win32' ? 'inso.exe' : 'inso';
  const local = path.join(ROOT, 'tools', 'inso-13.5.0', executable);
  if (fs.existsSync(local)) return local;
  throw new Error('Inso 13.5.0 not found. Run npm run setup:inso first. Alternatively, set INSO_BIN or place the official binary in tools/inso-13.5.0 before running verification.');
}

function runCommand(spec) {
  const started = performance.now();
  const display = spec.display || spec.args.join(' ');
  console.log(`\n$ ${display}`);
  const child = spawn(spec.args[0], spec.args.slice(1), {
    cwd: spec.cwd || ROOT,
    env: { ...process.env, NO_COLOR: '1', FORCE_COLOR: '0', NO_UPDATE_NOTIFIER: '1' },
    stdio: ['ignore', 'pipe', 'pipe'],
    shell: false,
  });

  return new Promise((resolve, reject) => {
    let output = '';
    const onData = (chunk) => {
      output += chunk.toString();
      process.stdout.write(chunk);
    };
    child.stdout.on('data', onData);
    child.stderr.on('data', onData);
    child.on('error', reject);
    child.on('close', (exitCode) => {
      const clean = normalize(output);
      resolve({
        id: spec.id,
        command: display,
        exitCode,
        expectedExitCode: spec.expectedExitCode,
        durationMs: Math.round(performance.now() - started),
        output: clean,
      });
    });
  });
}

function writeOutput(id, output) {
  const file = `${id}-output.txt`;
  fs.writeFileSync(path.join(RESULTS, file), output.endsWith('\n') ? output : `${output}\n`, 'utf8');
  return file;
}

function parsePostman(output) {
  const requests = output.match(/\|\s*requests\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|/);
  const assertions = output.match(/\|\s*assertions\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|/);
  return {
    requests: requests ? { executed: Number(requests[1]), failed: Number(requests[2]) } : null,
    assertions: assertions ? { executed: Number(assertions[1]), failed: Number(assertions[2]) } : null,
  };
}

function parseBruno(output) {
  const requestLines = output.split('\n').filter((line) => /^(Create Cart|Add Item|Checkout|Partial Refund) \(\d{3} /.test(line));
  const passingTests = output.split('\n').filter((line) => /^\s*✓ /.test(line)).length;
  return {
    requests: { executed: requestLines.length, failed: 0 },
    assertions: { executed: passingTests, failed: 0 },
  };
}

function parseInso(output) {
  const requests = output.match(/Test Requests:\s*(\d+) passed,\s*(\d+) total/);
  const tests = output.match(/Tests:\s*(\d+) passed,\s*(\d+) total/);
  return {
    requests: requests ? { executed: Number(requests[2]), failed: Number(requests[2]) - Number(requests[1]) } : null,
    assertions: tests ? { executed: Number(tests[2]), failed: Number(tests[2]) - Number(tests[1]) } : null,
  };
}

function assertCounts(id, counts) {
  if (!counts.requests || counts.requests.executed !== 4 || counts.requests.failed !== 0) {
    throw new Error(`${id}: expected 4 executed requests and 0 failures, got ${JSON.stringify(counts.requests)}`);
  }
  if (!counts.assertions || counts.assertions.executed !== 12 || counts.assertions.failed !== 0) {
    throw new Error(`${id}: expected 12 executed assertions and 0 failures, got ${JSON.stringify(counts.assertions)}`);
  }
}

function sanitizeBrunoJUnit(rawPath, outPath) {
  let xml = fs.readFileSync(rawPath, 'utf8');
  xml = xml.replace(/ hostname="[^"]*"/g, ' hostname="localhost"');
  fs.writeFileSync(outPath, xml, 'utf8');
}

function summarizeInsoReport(rawPath, outPath) {
  const report = JSON.parse(fs.readFileSync(rawPath, 'utf8'));
  const summary = {
    schemaVersion: 1,
    artifactType: 'insomnia-run-summary',
    source: 'inso --output with --includeFullData redact; this file keeps only result metadata',
    stats: report.stats,
    timing: report.timing,
    executions: report.executions.map((execution) => ({
      request: execution.request.name,
      statusCode: execution.response.code,
      responseTimeMs: execution.response.responseTime,
      tests: execution.tests.map((test) => ({
        name: test.testCase,
        status: test.status,
      })),
    })),
  };
  fs.writeFileSync(outPath, `${JSON.stringify(summary, null, 2)}\n`, 'utf8');
  return summary;
}

async function main() {
  fs.mkdirSync(RESULTS, { recursive: true });
  let serverProcess = null;
  let ownsServer = false;

  if (!(await waitForHealth(2))) {
    serverProcess = spawn(process.execPath, ['server.mjs'], {
      cwd: ROOT,
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    serverProcess.stderr.on('data', (chunk) => process.stderr.write(chunk));
    ownsServer = true;
    if (!(await waitForHealth())) {
      throw new Error('practice API did not become healthy on port 4021');
    }
  }

  try {
    await resetApi();
    const inso = insoBinary();
    const versions = {};
    const versionSpecs = [
      ['postmanCli', [process.execPath, POSTMAN, '--version'], 'postman cli'],
      ['newman', [process.execPath, NEWMAN, '--version'], 'newman'],
      ['brunoCli', [process.execPath, BRU, '--version'], 'bru cli'],
      ['inso', [inso, '--version'], 'inso'],
    ];
    for (const [key, args, display] of versionSpecs) {
      const result = await runCommand({ id: `${key}-version`, args, display: `version check: ${display}`, expectedExitCode: 0 });
      versions[key] = normalize(result.output).trim().split('\n').filter(Boolean).pop() || 'unknown';
    }

    const scenarios = [];

    async function runScenario(spec) {
      if (spec.reset !== false) await resetApi();
      const result = await runCommand(spec);
      const outputFile = writeOutput(spec.id, result.output);
      const scenario = {
        id: spec.id,
        label: spec.label,
        format: spec.format,
        command: result.command,
        exitCode: result.exitCode,
        expectedExitCode: result.expectedExitCode,
        durationMs: result.durationMs,
        outputFile,
        outputSha256: sha256(result.output),
      };
      if (spec.parse) {
        const counts = spec.parse(result.output);
        scenario.requests = counts.requests;
        scenario.assertions = counts.assertions;
        if (result.exitCode === 0) assertCounts(spec.id, counts);
      }
      if (spec.failureSignature) {
        scenario.failureSignature = spec.failureSignature;
        if (!result.output.includes(spec.failureSignature)) {
          throw new Error(`${spec.id}: expected failure signature ${spec.failureSignature} was not present`);
        }
      }
      if (result.exitCode !== result.expectedExitCode) {
        throw new Error(`${spec.id}: expected exit ${result.expectedExitCode}, got ${result.exitCode}`);
      }
      scenarios.push(scenario);
      return result;
    }

    await runScenario({
      id: 'postman-v3',
      label: 'Postman CLI on Collection v3 YAML',
      format: 'Postman Collection v3 YAML directory',
      args: [process.execPath, POSTMAN, 'collection', 'run', 'postman/checkout-v3', '-e', 'environments/local.postman_environment.json', '--no-report-events', '--disable-unicode'],
      display: 'postman collection run postman/checkout-v3 -e environments/local.postman_environment.json',
      expectedExitCode: 0,
      parse: parsePostman,
    });

    const brunoRawJUnit = path.join(RESULTS, 'bruno-junit.raw.xml');
    fs.rmSync(brunoRawJUnit, { force: true });
    await runScenario({
      id: 'bruno-opencollection',
      label: 'Bruno CLI on OpenCollection YAML',
      format: 'Bruno OpenCollection YAML',
      cwd: path.join(ROOT, 'bruno', 'checkout'),
      args: [process.execPath, path.join('..', '..', 'node_modules', '@usebruno', 'cli', 'bin', 'bru.js'), 'run', '-r', '--env', 'local', '--reporter-junit', brunoRawJUnit],
      display: 'bru run -r --env local --reporter-junit results/bruno-junit.raw.xml',
      expectedExitCode: 0,
      parse: parseBruno,
    });
    sanitizeBrunoJUnit(brunoRawJUnit, path.join(RESULTS, 'bruno-junit.xml'));
    fs.rmSync(brunoRawJUnit, { force: true });

    const insoRawReport = path.join(RESULTS, 'inso-run.raw.json');
    fs.rmSync(insoRawReport, { force: true });
    await runScenario({
      id: 'insomnia-v5',
      label: 'Inso on Insomnia collection v5 YAML',
      format: 'Insomnia collection.insomnia.rest/5.0 YAML',
      args: [inso, 'run', 'collection', 'wrk_payfuse_checkout_contract_tests', '-w', 'insomnia/payfuse-checkout.collection.yaml', '--env', 'env_payfuse_base', '--output', insoRawReport, '--includeFullData', 'redact', '--acceptRisk'],
      display: 'inso run collection wrk_payfuse_checkout_contract_tests -w insomnia/payfuse-checkout.collection.yaml --env env_payfuse_base --output results/inso-run.raw.json --includeFullData redact --acceptRisk',
      expectedExitCode: 0,
      parse: parseInso,
    });
    summarizeInsoReport(insoRawReport, path.join(RESULTS, 'insomnia-run-summary.json'));
    fs.rmSync(insoRawReport, { force: true });

    await runScenario({
      id: 'newman-v3-negative-control',
      label: 'Newman negative control on Collection v3 directory',
      format: 'Postman Collection v3 YAML directory read by Newman 6',
      args: [process.execPath, NEWMAN, 'run', 'postman/checkout-v3', '-e', 'environments/local.postman_environment.json', '--reporters', 'cli', '--color', 'off'],
      display: 'newman run postman/checkout-v3 -e environments/local.postman_environment.json',
      expectedExitCode: 1,
      reset: false,
      failureSignature: 'EISDIR',
    });

    const summary = {
      schemaVersion: 1,
      artifactType: 'api-client-runner-matrix',
      capturedAt: new Date().toISOString(),
      api: {
        baseUrl: 'http://127.0.0.1:4021',
        flow: 'create cart → add item → checkout → partial refund',
        resetBeforeEachRunner: true,
      },
      environment: {
        node: process.version,
        platform: process.platform,
        arch: process.arch,
        tools: versions,
      },
      scenarios,
    };
    fs.writeFileSync(path.join(RESULTS, 'run-summary.json'), `${JSON.stringify(summary, null, 2)}\n`, 'utf8');
    console.log('\nverification summary: 3/3 current-format runners passed; Newman v3 negative control failed with the expected EISDIR signature');
    console.log('wrote results/run-summary.json, tool stdout captures, bruno-junit.xml and insomnia-run-summary.json');
  } finally {
    if (ownsServer && serverProcess) {
      serverProcess.kill();
    }
  }
}

main().catch((error) => {
  console.error(`\nverification failed: ${error.message}`);
  process.exitCode = 1;
});
