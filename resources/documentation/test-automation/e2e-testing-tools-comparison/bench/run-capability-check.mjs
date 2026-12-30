import { spawn } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const outDir = process.argv.includes('--out') ? process.argv[process.argv.indexOf('--out') + 1] : 'results/local';
const measuredOn = process.argv.includes('--measured-on') ? process.argv[process.argv.indexOf('--measured-on') + 1] : new Date().toISOString().slice(0, 10);

function spawnCommand(command, args) {
  const env = command.includes('cypress') && process.platform === 'win32'
    ? { ...process.env, CYPRESS_SKIP_VERIFY: process.env.CYPRESS_SKIP_VERIFY ?? 'true' }
    : process.env;
  if (process.platform === 'win32' && command.endsWith('.cmd')) {
    return spawn('cmd.exe', ['/d', '/s', '/c', command, ...args], { cwd: root, env });
  }
  return spawn(command, args, { cwd: root, env });
}

function run(command, args) {
  return new Promise((resolve) => {
    const child = spawnCommand(command, args);
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('close', (exitCode) => resolve({ exitCode, stdout, stderr, command: `${command} ${args.join(' ')}` }));
  });
}

function cypressBinary() {
  return process.platform === 'win32' ? path.join('node_modules', '.bin', 'cypress.cmd') : path.join('node_modules', '.bin', 'cypress');
}

const playwrightCli = path.join('node_modules', '@playwright', 'test', 'cli.js');
const checks = [
  {
    tool: 'playwright',
    capability: 'sibling-payment-iframes',
    command: process.execPath,
    args: [playwrightCli, 'test', 'tests/playwright/iframes.spec.mjs', '--workers=1', '--reporter=json']
  },
  {
    tool: 'playwright',
    capability: 'network-response-injection',
    command: process.execPath,
    args: [playwrightCli, 'test', 'tests/playwright/network-interception.spec.mjs', '--workers=1', '--reporter=json']
  },
  {
    tool: 'cypress',
    capability: 'sibling-payment-iframes',
    command: cypressBinary(),
    args: ['run', '--browser', 'chrome', '--spec', 'tests/cypress/iframes.cy.js', '--reporter', 'json']
  },
  {
    tool: 'cypress',
    capability: 'network-response-injection',
    command: cypressBinary(),
    args: ['run', '--browser', 'chrome', '--spec', 'tests/cypress/network-interception.cy.js', '--reporter', 'json']
  },
  {
    tool: 'selenium',
    capability: 'sibling-payment-iframes',
    command: process.execPath,
    args: ['tests/selenium/run-scenario.mjs', 'iframes']
  },
  {
    tool: 'selenium',
    capability: 'network-response-injection',
    command: process.execPath,
    args: ['tests/selenium/run-scenario.mjs', 'network-interception']
  }
];

await mkdir(path.join(root, outDir, 'capability-raw'), { recursive: true });
const results = [];
for (const check of checks) {
  const result = await run(check.command, check.args);
  const base = `${check.tool}-${check.capability}`;
  await writeFile(path.join(root, outDir, 'capability-raw', `${base}.stdout.txt`), result.stdout);
  await writeFile(path.join(root, outDir, 'capability-raw', `${base}.stderr.txt`), result.stderr);
  results.push({
    tool: check.tool,
    capability: check.capability,
    status: result.exitCode === 0 ? 'passed' : 'failed',
    exitCode: result.exitCode,
    command: result.command,
    stdoutPath: `${outDir}/capability-raw/${base}.stdout.txt`,
    stderrPath: `${outDir}/capability-raw/${base}.stderr.txt`
  });
  console.log(`${check.tool} ${check.capability}: ${result.exitCode === 0 ? 'passed' : 'failed'}`);
}

const matrix = {
  measuredOn,
  target: 'https://qapractices.com production playground',
  results,
  interpretation: {
    'network-response-injection': 'Playwright uses page.route, Cypress uses cy.intercept, and Selenium uses WebDriver BiDi network.provideResponse. In selenium-webdriver 4.55 the generated BiDi module is marked unsupported/internal, so the capability exists but without the same stable high-level API contract.',
    'sibling-payment-iframes': "All three can select sibling frames by stable data-frame-field attributes. Playwright exposes frameLocator as a first-class locator; Selenium uses explicit context switching. Cypress can query same-origin frame documents directly, but this scenario needs modifyObstructiveCode: false because the default rewrite suppresses the payment frames' window.parent.postMessage integration."
  }
};
await writeFile(path.join(root, outDir, 'capability-matrix.json'), `${JSON.stringify(matrix, null, 2)}\n`);
if (results.some((result) => result.status !== 'passed')) process.exit(1);
