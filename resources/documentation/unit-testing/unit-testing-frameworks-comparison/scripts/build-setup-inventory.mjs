import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const outputPath = join(root, 'results', 'setup-inventory.json');

const profileConfig = {
  jest: {
    files: ['package.json', 'jest.config.cjs', 'tsconfig.json'],
    features: {
      assertions: { status: 'built-in', packages: ['jest'] },
      esmModuleMocking: { status: 'built-in experimental API', packages: ['jest'], evidence: 'typescript/jest/module-mock.test.ts passes with jest.unstable_mockModule and prints the VM Modules experimental warning' },
      coverage: { status: 'built-in', packages: ['jest'] },
      typescriptTranspile: { status: 'external transformer', packages: ['ts-jest', 'typescript'] },
      typecheck: { status: 'separate command', packages: ['typescript'] },
      watch: { status: 'built-in', packages: ['jest'] },
      snapshots: { status: 'built-in', packages: ['jest'] },
    },
  },
  vitest: {
    files: ['package.json', 'tsconfig.json'],
    features: {
      assertions: { status: 'built-in', packages: ['vitest'] },
      esmModuleMocking: { status: 'built-in', packages: ['vitest'], evidence: 'typescript/vitest/module-mock.test.ts passes with vi.mock' },
      coverage: { status: 'external provider package', packages: ['@vitest/coverage-v8'] },
      typescriptTranspile: { status: 'built-in through the Vite pipeline', packages: ['vitest', 'vite'] },
      typecheck: { status: 'separate command', packages: ['typescript'] },
      watch: { status: 'built-in', packages: ['vitest'] },
      snapshots: { status: 'built-in', packages: ['vitest'] },
    },
  },
  mocha: {
    files: ['package.json', '.mocharc.json', 'tsconfig.json'],
    features: {
      assertions: { status: 'external assertion library', packages: ['chai'] },
      esmModuleMocking: { status: 'external loader-based library', packages: ['testdouble'], evidence: 'typescript/mocha/module-mock.test.ts passes only when the .ts replacement path is used; Node prints loader warnings' },
      coverage: { status: 'external coverage tool', packages: ['c8'] },
      typescriptTranspile: { status: 'external loader', packages: ['tsx', 'typescript'] },
      typecheck: { status: 'separate command plus runner types', packages: ['typescript', '@types/mocha'] },
      watch: { status: 'built-in --watch flag', packages: ['mocha'] },
      snapshots: { status: 'not included; no canonical built-in snapshot mechanism', packages: [] },
    },
  },
};

function readJson(path) {
  return JSON.parse(readFileSync(path, 'utf8'));
}

function nonEmptyLines(path) {
  return readFileSync(path, 'utf8')
    .split(/\r?\n/)
    .filter((line) => line.trim().length > 0)
    .length;
}

function installedPackage(name) {
  return readJson(join(root, 'node_modules', name, 'package.json'));
}

function validateFeaturePackages(runner, pkg, features) {
  const missing = [];
  for (const [feature, detail] of Object.entries(features)) {
    for (const dependency of detail.packages) {
      if (!(dependency in pkg.devDependencies)) {
        missing.push(`${feature}:${dependency}`);
      }
    }
  }
  if (missing.length > 0) {
    throw new Error(`${runner} profile is missing feature packages: ${missing.join(', ')}`);
  }
}

function profileInventory(runner) {
  const directory = join(root, 'setup-profiles', runner);
  const pkg = readJson(join(directory, 'package.json'));
  const files = profileConfig[runner].files;
  const configFiles = files.filter((file) => file !== 'package.json');
  validateFeaturePackages(runner, pkg, profileConfig[runner].features);

  return {
    directDevDependencies: Object.keys(pkg.devDependencies).sort(),
    directDevDependencyCount: Object.keys(pkg.devDependencies).length,
    scriptCount: Object.keys(pkg.scripts).length,
    scripts: pkg.scripts,
    setupFiles: files.map((file) => ({
      file,
      nonEmptyLines: nonEmptyLines(join(directory, file)),
    })),
    configFileCountExcludingPackageJson: configFiles.length,
    totalNonEmptySetupLines: files.reduce((total, file) => total + nonEmptyLines(join(directory, file)), 0),
    features: profileConfig[runner].features,
  };
}

function versionGate() {
  const names = ['jest', 'vitest', 'mocha', 'vite', 'ts-jest', 'tsx', 'testdouble', 'c8', 'chai', 'typescript'];
  return Object.fromEntries(names.map((name) => {
    const pkg = installedPackage(name);
    return [name, {
      version: pkg.version,
      nodeEngines: pkg.engines?.node ?? null,
      relevantPeers: Object.fromEntries(Object.entries(pkg.peerDependencies ?? {}).filter(([peer]) => ['vite', 'typescript', 'jest'].includes(peer))),
    }];
  }));
}

function buildArtifact() {
  return {
    purpose: 'Mechanical inventory of minimal greenfield setup profiles for Jest, Vitest and Mocha',
    methodology: 'Counts are derived from the checked-in files in setup-profiles/. Lines are non-empty physical lines, not tokens or install size. The profiles include TypeScript, coverage, watch and module-mocking capability; Mocha snapshots are marked absent rather than forcing a non-standard package.',
    runners: Object.fromEntries(['jest', 'vitest', 'mocha'].map((runner) => [runner, profileInventory(runner)])),
    nodeVersionGate: versionGate(),
  };
}

function stable(value) {
  return `${JSON.stringify(value, null, 2)}\n`;
}

const artifact = buildArtifact();
const mode = process.argv[2] ?? '--check';

if (mode === '--write') {
  writeFileSync(outputPath, stable(artifact));
  console.log('wrote results/setup-inventory.json');
} else {
  if (!existsSync(outputPath)) {
    throw new Error('results/setup-inventory.json is missing; run npm run record:inventory');
  }
  const current = readFileSync(outputPath, 'utf8');
  if (current !== stable(artifact)) {
    throw new Error('results/setup-inventory.json is stale; run npm run record:inventory after reviewing the diff');
  }
  console.log('setup inventory is in sync with setup-profiles');
}
