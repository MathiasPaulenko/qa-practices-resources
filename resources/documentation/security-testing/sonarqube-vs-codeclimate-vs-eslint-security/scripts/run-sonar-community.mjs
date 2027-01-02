import { spawnSync } from 'node:child_process';
import { cpSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const runDir = process.env.RUN_DIR ? path.resolve(process.env.RUN_DIR) : path.join(root, 'runs', 'local');
const scanWorkspace = path.join(runDir, 'sonar-workspace');
const serverImage = 'sonarqube:26.12.0.136340-community';
const scannerImage = 'sonarsource/sonar-scanner-cli:12.5.0.4351_8.5.0';
const projectKey = 'qapractices-sonarqube-qlty-eslint-fixture';
const gateName = 'Fixture overall security';
const networkName = 'qapractices-sonar-fixture';
const containerName = 'qapractices-sonar-community-fixture';
const host = 'http://localhost:19000';
const containerHost = `http://${containerName}:9000`;
const adminPassword = 'Fixture-Local-Only!2027';
mkdirSync(runDir, { recursive: true });
rmSync(scanWorkspace, { recursive: true, force: true });
mkdirSync(scanWorkspace, { recursive: true });
for (const entry of ['src']) {
  cpSync(path.join(root, entry), path.join(scanWorkspace, entry), { recursive: true });
}
for (const entry of ['package.json', 'npm-shrinkwrap.json', 'sonar-project.properties']) {
  cpSync(path.join(root, entry), path.join(scanWorkspace, entry));
}

function dockerPath(value) {
  return value.replace(/\\/g, '/');
}

function docker(args, options = {}) {
  return spawnSync('docker', args, { encoding: 'utf8', ...options });
}

function write(name, content) {
  writeFileSync(path.join(runDir, name), content || '', 'utf8');
}

function writeJson(name, value) {
  write(name, `${JSON.stringify(value, null, 2)}\n`);
}

async function api(endpoint, { method = 'GET', user, password, body } = {}) {
  const response = await fetch(`${host}${endpoint}`, {
    method,
    headers: {
      authorization: `Basic ${Buffer.from(`${user}:${password}`).toString('base64')}`,
      'content-type': 'application/x-www-form-urlencoded',
    },
    body,
  });
  const text = await response.text();
  let json = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    json = null;
  }
  return { status: response.status, text, json };
}

async function post(endpoint, user, password, params) {
  return api(endpoint, {
    method: 'POST',
    user,
    password,
    body: new URLSearchParams(params).toString(),
  });
}

async function waitForSonar() {
  const started = performance.now();
  const deadline = started + 240000;
  for (;;) {
    try {
      const response = await fetch(`${host}/api/system/status`);
      if (response.ok) {
        const body = await response.json();
        if (body.status === 'UP') {
          return Math.round(performance.now() - started);
        }
      }
    } catch {
      // The container is still booting.
    }
    if (performance.now() > deadline) {
      throw new Error('Timed out waiting for SonarQube Community Build');
    }
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
}

function cleanup() {
  docker(['rm', '-f', containerName]);
  docker(['network', 'rm', networkName]);
}

function imageSize(image) {
  const result = docker(['image', 'inspect', image, '--format', '{{.Size}}']);
  return result.status === 0 ? Number(result.stdout.trim()) : null;
}

function scan(label, token) {
  const started = performance.now();
  const result = docker([
    'run', '--rm',
    '--network', networkName,
    '-v', `${dockerPath(scanWorkspace)}:/usr/src`,
    scannerImage,
    `-Dsonar.host.url=${containerHost}`,
    `-Dsonar.token=${token}`,
  ]);
  const durationMs = Math.round(performance.now() - started);
  write(`sonar-community-scan-${label}.stdout.txt`, result.stdout);
  write(`sonar-community-scan-${label}.stderr.txt`, result.stderr);
  return { durationMs, exitCode: result.status ?? 1 };
}

async function configureStrictGate(token) {
  const created = await post('/api/qualitygates/create', token, '', { name: gateName });
  if (![200, 400].includes(created.status)) {
    throw new Error(`Quality gate creation failed (${created.status}): ${created.text}`);
  }
  const condition = await post('/api/qualitygates/create_condition', token, '', {
    gateName,
    metric: 'vulnerabilities',
    op: 'GT',
    error: '0',
  });
  if (![200, 400].includes(condition.status)) {
    throw new Error(`Quality gate condition failed (${condition.status}): ${condition.text}`);
  }
  const shown = await api(`/api/qualitygates/show?name=${encodeURIComponent(gateName)}`, { user: token, password: '' });
  for (const item of shown.json?.conditions || []) {
    if (item.metric !== 'vulnerabilities') {
      await post('/api/qualitygates/delete_condition', token, '', { id: item.id });
    }
  }
  const selected = await post('/api/qualitygates/select', token, '', { projectKey, gateName });
  if (selected.status !== 204) {
    throw new Error(`Quality gate selection failed (${selected.status}): ${selected.text}`);
  }
}

async function collect(prefix, token) {
  const encodedProject = encodeURIComponent(projectKey);
  const responses = {
    issues: await api(`/api/issues/search?componentKeys=${encodedProject}&resolved=false&ps=500`, { user: token, password: '' }),
    qualitygate: await api(`/api/qualitygates/project_status?projectKey=${encodedProject}`, { user: token, password: '' }),
    measures: await api(`/api/measures/component?component=${encodedProject}&metricKeys=bugs,vulnerabilities,security_hotspots,code_smells,duplicated_lines_density,duplicated_blocks,coverage,ncloc`, { user: token, password: '' }),
  };
  for (const [name, response] of Object.entries(responses)) {
    writeJson(`sonar-community-${name}${prefix ? `-${prefix}` : ''}.json`, response.json);
  }
  return Object.fromEntries(Object.entries(responses).map(([name, response]) => [name, response.status]));
}

if (process.argv.includes('--cleanup-only')) {
  cleanup();
  process.exit(0);
}

try {
  docker(['rm', '-f', containerName]);
  docker(['network', 'rm', networkName]);
  const network = docker(['network', 'create', networkName]);
  if (network.status !== 0) throw new Error(network.stderr);
  const server = docker([
    'run', '-d', '--name', containerName,
    '--network', networkName,
    '-p', '19000:9000',
    '-e', 'SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true',
    serverImage,
  ]);
  if (server.status !== 0) throw new Error(server.stderr);

  const startupMs = await waitForSonar();
  const passwordChange = await post('/api/users/change_password', 'admin', 'admin', {
    login: 'admin',
    previousPassword: 'admin',
    password: adminPassword,
  });
  if (![200, 204].includes(passwordChange.status)) {
    throw new Error(`Password change failed (${passwordChange.status}): ${passwordChange.text}`);
  }
  const tokenResponse = await post('/api/user_tokens/generate', 'admin', adminPassword, { name: 'fixture-scan' });
  if (tokenResponse.status !== 200 || !tokenResponse.json?.token) {
    throw new Error(`Token generation failed (${tokenResponse.status}): ${tokenResponse.text}`);
  }
  const token = tokenResponse.json.token;

  const defaultScan = scan('default', token);
  const defaultStatuses = await collect('default', token);
  await configureStrictGate(token);
  const strictScan = scan('strict', token);
  const strictStatuses = await collect('strict', token);

  const summary = {
    tool: 'sonarqube-community-build',
    serverVersion: '26.12.0.136340',
    scannerVersion: '8.5.0.16571',
    serverImage,
    scannerImage,
    serverImageBytes: imageSize(serverImage),
    scannerImageBytes: imageSize(scannerImage),
    startupMs,
    defaultScanMs: defaultScan.durationMs,
    defaultScanExitCode: defaultScan.exitCode,
    strictScanMs: strictScan.durationMs,
    strictScanExitCode: strictScan.exitCode,
    defaultApiStatuses: defaultStatuses,
    strictApiStatuses: strictStatuses,
  };
  writeJson('sonar-timing.json', summary);
  console.log(JSON.stringify(summary));
  if (!process.argv.includes('--keep')) cleanup();
  if (defaultScan.exitCode !== 0 || strictScan.exitCode === 0) {
    process.exitCode = 1;
  }
} catch (error) {
  if (!process.argv.includes('--keep')) cleanup();
  console.error(error instanceof Error ? error.message : String(error));
  process.exitCode = 1;
}
