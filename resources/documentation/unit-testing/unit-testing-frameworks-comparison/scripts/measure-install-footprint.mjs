import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { cpus, totalmem } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { performance } from 'node:perf_hooks';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const cacheRoot = join(root, '.probe-cache');
const footprintRoot = join(cacheRoot, 'footprint');
const resultPath = join(root, 'results', 'install-footprint.json');
const packageJson = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));

const profiles = ['jest', 'vitest', 'mocha'];
const rounds = 3;

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0
    ? Math.round((sorted[middle - 1] + sorted[middle]) / 2)
    : sorted[middle];
}

function walk(nodeModules) {
  let bytes = 0;
  let files = 0;
  const stack = [nodeModules];
  while (stack.length > 0) {
    const current = stack.pop();
    let entries;
    try {
      entries = readdirSync(current, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const entry of entries) {
      const full = join(current, entry.name);
      if (entry.isDirectory()) {
        stack.push(full);
      } else if (entry.isFile()) {
        try {
          bytes += statSync(full).size;
          files += 1;
        } catch {
          // ignore files that vanish mid-walk
        }
      }
    }
  }
  return { bytes, files };
}

function countPackages(nodeModules) {
  let count = 0;
  for (const entry of readdirSync(nodeModules, { withFileTypes: true })) {
    if (!entry.isDirectory() || entry.name.startsWith('.')) continue;
    if (entry.name.startsWith('@')) {
      count += readdirSync(join(nodeModules, entry.name), { withFileTypes: true }).filter((inner) => inner.isDirectory()).length;
    } else {
      count += 1;
    }
  }
  return count;
}

function installOnce(profile, target) {
  rmSync(target, { recursive: true, force: true });
  mkdirSync(target, { recursive: true });
  cpSync(join(root, 'setup-profiles', profile), target, { recursive: true });
  const npmBin = process.platform === 'win32' ? 'npm.cmd' : 'npm';
  const started = performance.now();
  const install = spawnSync(npmBin, ['install', '--no-audit', '--no-fund'], {
    cwd: target,
    encoding: 'utf8',
    shell: process.platform === 'win32',
    timeout: 600000,
  });
  const wallMs = Math.round(performance.now() - started);
  if (install.status !== 0) {
    throw new Error(`install failed for ${profile}: ${(install.stderr ?? '').slice(-600)}`);
  }
  const nodeModules = join(target, 'node_modules');
  const { bytes, files } = walk(nodeModules);
  return {
    durationMs: wallMs,
    nodeModulesBytes: bytes,
    nodeModulesFiles: files,
    installedPackages: countPackages(nodeModules),
  };
}

function measure() {
  const samples = Object.fromEntries(profiles.map((profile) => [profile, []]));
  for (let round = 0; round < rounds; round += 1) {
    for (const profile of profiles) {
      console.log(`footprint round ${round + 1}/${rounds}: ${profile}`);
      const target = join(footprintRoot, profile);
      const sample = installOnce(profile, target);
      console.log(`  ${(sample.durationMs / 1000).toFixed(1)}s, ${(sample.nodeModulesBytes / 1024 / 1024).toFixed(1)} MiB, ${sample.nodeModulesFiles} files, ${sample.installedPackages} packages`);
      samples[profile].push(sample);
    }
  }

  const results = {};
  for (const profile of profiles) {
    const profileSamples = samples[profile];
    const byteValues = [...new Set(profileSamples.map((sample) => sample.nodeModulesBytes))];
    const fileValues = [...new Set(profileSamples.map((sample) => sample.nodeModulesFiles))];
    const packageValues = [...new Set(profileSamples.map((sample) => sample.installedPackages))];
    results[profile] = {
      medianInstallMs: median(profileSamples.map((sample) => sample.durationMs)),
      samplesMs: profileSamples.map((sample) => sample.durationMs),
      nodeModulesBytes: Math.max(...byteValues),
      nodeModulesMebibytes: Math.round((Math.max(...byteValues) / 1024 / 1024) * 10) / 10,
      nodeModulesFiles: Math.max(...fileValues),
      installedPackages: Math.max(...packageValues),
      stableAcrossRounds: byteValues.length === 1 && fileValues.length === 1 && packageValues.length === 1,
    };
  }
  return results;
}

function buildArtifact(results) {
  const cpu = cpus()[0]?.model ?? 'unknown';
  const npmVersion = spawnSync(process.platform === 'win32' ? 'npm.cmd' : 'npm', ['--version'], {
    encoding: 'utf8',
    shell: process.platform === 'win32',
  }).stdout?.trim() ?? 'unknown';
  return {
    purpose: 'Reference install footprint of the three pinned greenfield setup profiles in the supported host environment',
    artifactPolicy: 'Reference measurements. npm run measure:footprint reruns fresh installs without overwriting this file; npm run record:footprint intentionally replaces it after reviewing environment changes.',
    methodology: {
      install: 'Each round copies a setup profile into a fresh directory and runs host npm install with default configuration. The npm cache is warm after the first round, so medians describe a warm-cache install on this machine, not a cold CI bootstrap.',
      footprint: 'node_modules size in bytes and file count measured by a recursive walk after install completes; installedPackages counts top-level node_modules entries with scoped packages counted once.',
      rounds,
      caveat: 'Setup profiles pin direct devDependencies but not the transitive tree, so footprint numbers drift as the registry evolves. stableAcrossRounds false means the three rounds disagreed and the artifact must be re-recorded.',
    },
    environment: {
      node: process.version,
      npm: npmVersion,
      platform: process.platform,
      arch: process.arch,
      cpu,
      logicalCpus: cpus().length,
      totalMemoryGb: Math.round((totalmem() / 1024 ** 3) * 10) / 10,
      versions: {
        jest: packageJson.devDependencies.jest,
        vitest: packageJson.devDependencies.vitest,
        mocha: packageJson.devDependencies.mocha,
      },
    },
    recordedAt: new Date().toISOString().slice(0, 10),
    results,
  };
}

function checkReference() {
  if (!existsSync(resultPath)) {
    throw new Error('results/install-footprint.json is missing');
  }
  const artifact = JSON.parse(readFileSync(resultPath, 'utf8'));
  for (const profile of profiles) {
    const entry = artifact.results?.[profile];
    if (!entry || !Number.isFinite(entry.medianInstallMs) || !Number.isFinite(entry.nodeModulesBytes) || !Number.isFinite(entry.installedPackages)) {
      throw new Error(`install footprint artifact is missing ${profile} measurements`);
    }
    if (entry.stableAcrossRounds !== true) {
      throw new Error(`install footprint for ${profile} was not stable across rounds; re-record or investigate`);
    }
  }
  console.log('install footprint artifact schema and entries are present');
}

function main() {
  const mode = process.argv[2] ?? '--print';
  if (mode === '--check') {
    checkReference();
    return;
  }

  try {
    const results = measure();
    const artifact = buildArtifact(results);
    if (mode === '--record') {
      writeFileSync(resultPath, `${JSON.stringify(artifact, null, 2)}\n`);
      console.log(`recorded ${resultPath}`);
    } else {
      console.log(JSON.stringify(Object.fromEntries(profiles.map((profile) => [profile, {
        medianInstallMs: results[profile].medianInstallMs,
        nodeModulesMebibytes: results[profile].nodeModulesMebibytes,
        installedPackages: results[profile].installedPackages,
      }])), null, 2));
    }
  } finally {
    rmSync(footprintRoot, { recursive: true, force: true });
  }
}

main();
