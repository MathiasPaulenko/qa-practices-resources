import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { cpus, totalmem } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { performance } from 'node:perf_hooks';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const cacheRoot = join(root, '.probe-cache');
const npmCliPrefix = join(cacheRoot, 'npm-cli');
const npmCliPath = join(npmCliPrefix, 'node_modules', 'npm', 'bin', 'npm-cli.js');
const installsRoot = join(cacheRoot, 'installs');
const resultPath = join(root, 'results', 'node20-runtime-probes.json');
const packageJson = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));

const npmPin = '11.20.0';
const node20Pin = '20.20.2';
const node20Prefix = join(cacheRoot, 'node20');
const node20Bin = join(node20Prefix, 'node_modules', 'node', 'bin', process.platform === 'win32' ? 'node.exe' : 'node');

function stripAnsi(value) {
  return value.replace(/\u001B\[[0-?]*[ -/]*[@-~]/g, '');
}

function run(argv, options = {}) {
  const started = performance.now();
  const result = spawnSync(argv[0], argv.slice(1), {
    cwd: options.cwd ?? root,
    encoding: 'utf8',
    maxBuffer: 32 * 1024 * 1024,
    shell: false,
    timeout: options.timeoutMs ?? 240000,
  });
  const wallMs = Math.round(performance.now() - started);
  const output = stripAnsi(`${result.stdout ?? ''}\n${result.stderr ?? ''}`);
  return {
    exitCode: result.status ?? -1,
    output,
    wallMs,
    spawnError: result.error ? String(result.error) : null,
  };
}

function runUnderNode20(args, options = {}) {
  return run([node20Bin, ...args], options);
}

function bootstrapInstall(prefix, spec) {
  mkdirSync(prefix, { recursive: true });
  const pkgJson = join(prefix, 'package.json');
  if (!existsSync(pkgJson)) {
    writeFileSync(pkgJson, JSON.stringify({ name: 'probe-tooling-cache', private: true }, null, 2));
  }
  const npmBin = process.platform === 'win32' ? 'npm.cmd' : 'npm';
  const install = spawnSync(npmBin, ['install', '--prefix', prefix, '--no-audit', '--no-fund', spec], {
    encoding: 'utf8',
    shell: process.platform === 'win32',
    timeout: 300000,
  });
  if (install.status !== 0) {
    throw new Error(`could not install ${spec}: ${install.stderr ?? ''}`.slice(0, 600));
  }
}

function fragment(hit, needle) {
  if (!hit) return null;
  const lines = hit.split('\n').filter((line) => line.includes(needle));
  return lines.length > 0 ? lines[0].trim() : null;
}

function ensureTooling() {
  if (!existsSync(npmCliPath)) {
    console.log(`installing pinned npm ${npmPin} into the probe cache`);
    bootstrapInstall(npmCliPrefix, `npm@${npmPin}`);
  }
  if (!existsSync(node20Bin)) {
    console.log(`installing pinned node ${node20Pin} into the probe cache`);
    bootstrapInstall(node20Prefix, `node@${node20Pin}`);
  }
}

const runtimeProbes = [
  {
    id: 'jest-typescript-esm-mock',
    label: 'jest TypeScript ESM module mock',
    args: ['--experimental-vm-modules', 'node_modules/jest/bin/jest.js', '--config', 'jest.typescript.config.cjs', '--runInBand'],
    expectPass: true,
    evidenceNeedle: 'Tests:',
  },
  {
    id: 'vitest-typescript-esm-mock',
    label: 'vitest TypeScript ESM module mock',
    args: ['node_modules/vitest/vitest.mjs', 'run', 'typescript/vitest'],
    expectPass: true,
    evidenceNeedle: 'Tests',
  },
  {
    id: 'vitest-smoke',
    label: 'vitest smoke suite',
    args: ['node_modules/vitest/vitest.mjs', 'run', 'src/math.test.ts'],
    expectPass: true,
    evidenceNeedle: 'Tests',
  },
  {
    id: 'mocha-smoke',
    label: 'mocha smoke suite with testdouble loader',
    args: ['--loader=testdouble', 'node_modules/mocha/bin/mocha.js', 'src/math.test.mocha.js'],
    expectPass: true,
    evidenceNeedle: 'passing',
  },
  {
    id: 'mocha-typescript-deprecated-loader-wiring',
    label: 'mocha + tsx + testdouble TypeScript mock, deprecated --loader wiring',
    args: ['--import=tsx', '--loader=testdouble', 'node_modules/mocha/bin/mocha.js', 'typescript/mocha/module-mock.test.ts', 'typescript/mocha/typed-math.test.ts'],
    expectPass: false,
    evidenceNeedle: 'Quibble',
  },
  {
    id: 'mocha-typescript-register-wiring',
    label: 'mocha + tsx + testdouble TypeScript mock, module.register wiring',
    args: ['--import=tsx', '--import=data:text/javascript,import{register}from"node:module";import{pathToFileURL}from"node:url";register("testdouble",pathToFileURL("./"));', 'node_modules/mocha/bin/mocha.js', 'typescript/mocha/module-mock.test.ts', 'typescript/mocha/typed-math.test.ts'],
    expectPass: true,
    evidenceNeedle: 'passing',
  },
  {
    id: 'c8-coverage-smoke',
    label: 'c8 coverage over the mocha smoke suite',
    args: ['node_modules/c8/bin/c8.js', '--report-dir=coverage/.node20-probe', 'node_modules/mocha/bin/mocha.js', 'src/math.test.mocha.js'],
    expectPass: true,
    evidenceNeedle: 'passing',
  },
];

function probeEntry(probe) {
  return {
    id: probe.id,
    label: probe.label,
    command: [`node@${node20Pin}`, ...probe.args],
    expectPass: probe.expectPass,
    evidenceNeedle: probe.evidenceNeedle,
  };
}

function runRuntimeProbes() {
  const results = [];
  for (const probe of runtimeProbes) {
    console.log(`node20 probe: ${probe.label}`);
    const outcome = runUnderNode20(probe.args);
    const evidence = fragment(outcome.output, probe.evidenceNeedle);
    const passed = outcome.exitCode === 0;
    const matchesExpectation = passed === probe.expectPass;
    console.log(`  exit ${outcome.exitCode} (${passed ? 'pass' : 'fail'}) - expected ${probe.expectPass ? 'pass' : 'fail'}${matchesExpectation ? '' : ' [MISMATCH]'}`);
    if (evidence) console.log(`  evidence: ${evidence.slice(0, 140)}`);
    results.push({
      ...probeEntry(probe),
      exitCode: outcome.exitCode,
      passed,
      matchesExpectation,
      evidenceFragment: evidence,
      outputTail: outcome.output.trim().split('\n').slice(-6).join('\n').slice(0, 900),
    });
  }
  return results;
}

function parseEbadengine(output) {
  const offenders = new Set();
  for (const line of output.split('\n')) {
    const match = line.match(/notsup Not compatible with your version of node\/npm: (\S+)/);
    if (match) offenders.add(match[1]);
  }
  return [...offenders].sort();
}

function runInstallProbes() {
  const results = [];
  for (const profile of ['jest', 'vitest', 'mocha']) {
    for (const mode of ['engine-strict', 'default']) {
      const target = join(installsRoot, `${profile}-${mode}`);
      rmSync(target, { recursive: true, force: true });
      mkdirSync(target, { recursive: true });
      cpSync(join(root, 'setup-profiles', profile), target, { recursive: true });
      const args = [npmCliPath, 'install', '--no-audit', '--no-fund'];
      if (mode === 'engine-strict') args.push('--engine-strict');
      console.log(`node20 install probe: ${profile} profile, ${mode}`);
      const outcome = runUnderNode20(args, { cwd: target, timeoutMs: 600000 });
      const offenders = parseEbadengine(outcome.output);
      const installed = outcome.exitCode === 0;
      console.log(`  exit ${outcome.exitCode} in ${(outcome.wallMs / 1000).toFixed(1)}s${offenders.length > 0 ? ` - EBADENGINE: ${offenders.join(', ')}` : ''}`);
      results.push({
        id: `${profile}-profile-${mode}`,
        profile,
        mode,
        command: [`node@${node20Pin}`, `npm@${npmPin}`, 'install', '--no-audit', '--no-fund', ...(mode === 'engine-strict' ? ['--engine-strict'] : [])],
        exitCode: outcome.exitCode,
        installed,
        durationMs: outcome.wallMs,
        ebadenginePackages: offenders,
        outputTail: outcome.output.trim().split('\n').slice(-6).join('\n').slice(0, 900),
      });
    }
  }
  return results;
}

function node20Version() {
  const probe = runUnderNode20(['--version']);
  return probe.output.trim().split('\n')[0] ?? 'unknown';
}

function buildArtifact(runtime, installs) {
  const cpu = cpus()[0]?.model ?? 'unknown';
  return {
    purpose: 'Observed behavior of the pinned greenfield harness under Node 20, outside or at the edge of declared engine ranges',
    artifactPolicy: 'Reference outcomes. npm run probe:node20 reruns every probe and prints fresh results without overwriting this file; npm run record:node20 intentionally refreshes it.',
    methodology: {
      node20: `Executed through the node@${node20Pin} binary installed into the local probe cache; no system Node installation required.`,
      runtimeProbes: 'Each runtime probe runs inside this harness copy with its pinned dependencies already installed. expectPass encodes the outcome observed when the artifact was recorded; matchesExpectation false signals a changed ecosystem and the artifact must be re-recorded.',
      installProbes: 'Each install probe copies a setup profile into a fresh directory and runs the pinned npm CLI under Node 20. engine-strict uses --engine-strict; default uses npm defaults.',
      caveat: 'Passing a runtime probe outside declared engine ranges means the smoke path executed on this machine, not that the combination is supported. The declared ranges remain the support contract.',
    },
    environment: {
      hostNode: process.version,
      node20: node20Version(),
      npm: npmPin,
      platform: process.platform,
      arch: process.arch,
      cpu,
      logicalCpus: cpus().length,
      totalMemoryGb: Math.round((totalmem() / 1024 ** 3) * 10) / 10,
      versions: {
        jest: packageJson.devDependencies.jest,
        vitest: packageJson.devDependencies.vitest,
        mocha: packageJson.devDependencies.mocha,
        chai: packageJson.devDependencies.chai,
        testdouble: packageJson.devDependencies.testdouble,
        tsx: packageJson.devDependencies.tsx,
        c8: packageJson.devDependencies.c8,
      },
    },
    recordedAt: new Date().toISOString().slice(0, 10),
    runtimeProbes: runtime,
    installProbes: installs,
  };
}

function checkReference() {
  if (!existsSync(resultPath)) {
    throw new Error('results/node20-runtime-probes.json is missing');
  }
  const artifact = JSON.parse(readFileSync(resultPath, 'utf8'));
  for (const probe of runtimeProbes) {
    const entry = artifact.runtimeProbes?.find((candidate) => candidate.id === probe.id);
    if (!entry || typeof entry.exitCode !== 'number') {
      throw new Error(`node20 artifact is missing runtime probe ${probe.id}`);
    }
    if (entry.matchesExpectation !== true) {
      throw new Error(`node20 runtime probe ${probe.id} no longer matches its recorded expectation; re-record or investigate`);
    }
  }
  for (const profile of ['jest', 'vitest', 'mocha']) {
    for (const mode of ['engine-strict', 'default']) {
      const entry = artifact.installProbes?.find((candidate) => candidate.id === `${profile}-profile-${mode}`);
      if (!entry || typeof entry.installed !== 'boolean') {
        throw new Error(`node20 artifact is missing install probe ${profile}-profile-${mode}`);
      }
    }
  }
  console.log('node20 probe artifact schema and entries are present');
}

function main() {
  const mode = process.argv[2] ?? '--print';
  if (mode === '--check') {
    checkReference();
    return;
  }

  ensureTooling();
  try {
    const runtime = runRuntimeProbes();
    const installs = runInstallProbes();
    const artifact = buildArtifact(runtime, installs);

    const mismatches = runtime.filter((probe) => !probe.matchesExpectation);
    if (mismatches.length > 0) {
      console.log(`warning: ${mismatches.length} runtime probe(s) no longer match their recorded expectations: ${mismatches.map((probe) => probe.id).join(', ')}`);
    }

    if (mode === '--record') {
      writeFileSync(resultPath, `${JSON.stringify(artifact, null, 2)}\n`);
      console.log(`recorded ${resultPath}`);
    } else {
      console.log(JSON.stringify({
        runtime: Object.fromEntries(runtime.map((probe) => [probe.id, probe.passed ? 'pass' : `fail(exit ${probe.exitCode})`])),
        installs: Object.fromEntries(installs.map((probe) => [probe.id, probe.installed ? 'installed' : `blocked(exit ${probe.exitCode})`])),
      }, null, 2));
    }
  } finally {
    rmSync(installsRoot, { recursive: true, force: true });
    rmSync(join(root, 'coverage', '.node20-probe'), { recursive: true, force: true });
  }
}

main();
