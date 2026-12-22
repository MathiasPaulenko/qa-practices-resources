import fs from 'node:fs';
import path from 'node:path';

const files = process.argv.slice(2).filter((arg) => !arg.startsWith('--'));

if (files.length === 0) {
  console.error('usage: node scripts/check-exported-secrets.mjs <exported-json> [...more files]');
  process.exit(2);
}

const patterns = [
  {
    id: 'jwt-like-token',
    regex: /eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}/g,
  },
  {
    id: 'stripe-like-secret',
    regex: /\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{12,}\b/g,
  },
  {
    id: 'long-bearer-token',
    regex: /Bearer\s+[A-Za-z0-9._~+/=-]{24,}/gi,
  },
  {
    id: 'private-key-block',
    regex: /-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----/g,
  },
];

const findings = [];

for (const file of files) {
  const text = fs.readFileSync(file, 'utf8');
  for (const pattern of patterns) {
    for (const match of text.matchAll(pattern.regex)) {
      const line = text.slice(0, match.index).split('\n').length;
      findings.push({ file, line, pattern: pattern.id });
    }
  }
}

if (findings.length > 0) {
  console.log(`secret hygiene: fail — ${findings.length} high-confidence finding(s)`);
  for (const finding of findings) {
    console.log(`${path.normalize(finding.file)}:${finding.line}: ${finding.pattern}`);
  }
  process.exit(1);
}

console.log(`secret hygiene: pass — 0 high-confidence secret-shaped strings in ${files.length} exported file(s)`);
