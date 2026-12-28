// Reproduction-vs-canonical output discipline for every evidence writer in
// this companion. Default runs write into runs/<timestamp>/ and compare
// against the versioned canonical evidence; only --write-canonical overwrites
// the files the page cites, which is a maintenance operation.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const companionRoot = fileURLToPath(new URL('../', import.meta.url));
export const writeCanonical = process.argv.includes('--write-canonical');

function stamp() {
  return new Date().toISOString().replace(/[-:]/g, '').replace(/\..+$/, '');
}

let runDir = null;

export function outputRoot() {
  if (writeCanonical) return companionRoot;
  if (!runDir) {
    runDir = join(companionRoot, 'runs', stamp());
    mkdirSync(runDir, { recursive: true });
  }
  return runDir;
}

// resolves a companion-relative path such as 'evidence/execution-measurement.json'
// inside the active output root, creating parent directories as needed
export function outPath(relativePath) {
  const target = join(outputRoot(), relativePath);
  mkdirSync(dirname(target), { recursive: true });
  return target;
}

const ENVIRONMENT_KEY = /^(measuredAt|capturedAt|generatedAt|os|nodeVersion|playwrightVersion|chromiumVersion|pythonVersion|hashes|targetUrl|viewport|trims?|durations?)$/i;

function flattenLeaves(value, prefix, out) {
  if (Array.isArray(value)) {
    out[`${prefix}#length`] = value.length;
    return out;
  }
  if (value && typeof value === 'object') {
    for (const [key, item] of Object.entries(value)) {
      flattenLeaves(item, prefix ? `${prefix}.${key}` : key, out);
    }
    return out;
  }
  out[prefix] = value;
  return out;
}

function compareJson(runFile, canonicalFile, label) {
  const run = flattenLeaves(JSON.parse(readFileSync(runFile, 'utf8')), '', {});
  const canonical = flattenLeaves(JSON.parse(readFileSync(canonicalFile, 'utf8')), '', {});
  const significant = [];
  const environmental = [];
  let matching = 0;
  for (const key of new Set([...Object.keys(run), ...Object.keys(canonical)])) {
    if (!(key in run) || !(key in canonical)) {
      (ENVIRONMENT_KEY.test(key.split('.').pop()) ? environmental : significant).push(`${key}: only in ${key in run ? 'reproduction' : 'canonical'}`);
      continue;
    }
    if (run[key] === canonical[key]) {
      matching += 1;
      continue;
    }
    const leaf = key.split('.').pop().replace(/#length$/, '');
    const detail = typeof run[key] === 'number' && typeof canonical[key] === 'number' && canonical[key] !== 0
      ? `${canonical[key]} -> ${run[key]} (${(((run[key] - canonical[key]) / canonical[key]) * 100).toFixed(1)}%)`
      : `${JSON.stringify(canonical[key])} -> ${JSON.stringify(run[key])}`;
    (ENVIRONMENT_KEY.test(leaf) ? environmental : significant).push(`${key}: ${detail}`);
  }
  console.log(`  ${label}: ${matching} invariant fields match`);
  for (const line of significant) console.log(`    differs: ${line}`);
  for (const line of environmental) console.log(`    [environment] ${line}`);
  return significant.length === 0;
}

function sha256(path) {
  return createHash('sha256').update(readFileSync(path)).digest('hex');
}

// prints the reproduction-vs-canonical comparison for the relative paths the
// script just wrote; returns true when every file is consistent
export function reportComparison(relativePaths) {
  if (writeCanonical) {
    console.log('canonical evidence overwritten (--write-canonical); no comparison to report');
    return true;
  }
  console.log(`\nreproduction written under ${join('runs', runDir ? runDir.split(/[\\/]/).pop() : '')} — canonical evidence untouched`);
  console.log('comparison vs canonical evidence:');
  let consistent = true;
  for (const rel of relativePaths) {
    const runFile = join(outputRoot(), rel);
    const canonicalFile = join(companionRoot, rel);
    if (!existsSync(canonicalFile)) {
      console.log(`  ${rel}: no canonical counterpart`);
      consistent = false;
      continue;
    }
    if (rel.endsWith('.json')) {
      consistent = compareJson(runFile, canonicalFile, rel) && consistent;
      continue;
    }
    const runHash = sha256(runFile);
    const canonicalHash = sha256(canonicalFile);
    if (runHash === canonicalHash) {
      console.log(`  ${rel}: byte-identical to canonical`);
    } else if (/\.(svg|txt|csv|json)$/.test(rel)
      && readFileSync(runFile, 'utf8').replace(/\r\n/g, '\n') === readFileSync(canonicalFile, 'utf8').replace(/\r\n/g, '\n')) {
      // git may materialize CRLF in the working tree, which is not evidence drift
      console.log(`  ${rel}: identical to canonical up to line endings`);
    } else {
      console.log(`  ${rel}: differs from canonical (binary or text artifact; inspect runs output)`);
      consistent = false;
    }
  }
  return consistent;
}
