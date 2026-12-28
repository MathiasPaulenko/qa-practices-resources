// Playwright global teardown: compares the reproduction evidence written under
// runs/<timestamp>/ against the versioned canonical evidence. Runs once per
// suite invocation, after every worker finished.
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

export default async function globalTeardown(): Promise<void> {
  if (process.env.EVIDENCE_WRITE_CANONICAL === '1') return;
  const runsDir = join(process.cwd(), 'runs');
  if (!existsSync(runsDir)) return;
  const latest = readdirSync(runsDir).sort().at(-1);
  if (!latest) return;
  const runFile = join(runsDir, latest, 'evidence', 'visual-config-evidence.json');
  const canonicalFile = join(process.cwd(), 'evidence', 'visual-config-evidence.json');
  if (!existsSync(runFile)) return;
  console.log(`\nreproduction written under runs/${latest} — canonical evidence untouched`);
  console.log('comparison vs canonical evidence:');
  if (!existsSync(canonicalFile)) {
    console.log('  visual-config-evidence.json: no canonical counterpart');
    return;
  }
  const run = JSON.parse(readFileSync(runFile, 'utf8')) as Record<string, unknown>;
  const canonical = JSON.parse(readFileSync(canonicalFile, 'utf8')) as Record<string, unknown>;
  const keys = new Set([...Object.keys(run), ...Object.keys(canonical)]);
  let matching = 0;
  for (const key of [...keys].sort()) {
    if (JSON.stringify(run[key]) === JSON.stringify(canonical[key])) {
      matching += 1;
    } else {
      console.log(`  differs: ${key}`);
    }
  }
  console.log(`  visual-config-evidence.json: ${matching} of ${keys.size} top-level fields match canonical`);
}
