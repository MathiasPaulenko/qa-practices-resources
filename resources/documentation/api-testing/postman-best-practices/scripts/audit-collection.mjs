import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const target = args.find((arg) => !arg.startsWith('--'));
const outIndex = args.indexOf('--out');
const outPath = outIndex >= 0 ? args[outIndex + 1] : null;

if (!target) {
  console.error('usage: node scripts/audit-collection.mjs <collection.json> [--out reports/audit-scorecard.json]');
  process.exit(2);
}

const root = process.cwd();
const absoluteTarget = path.resolve(target);
const collection = JSON.parse(fs.readFileSync(absoluteTarget, 'utf8'));
const raw = fs.readFileSync(absoluteTarget, 'utf8');

function flattenItems(items, folderTrail = [], requests = [], folders = []) {
  for (const item of items || []) {
    if (Array.isArray(item.item)) {
      folders.push({ name: item.name, description: item.description || '', trail: [...folderTrail, item.name] });
      flattenItems(item.item, [...folderTrail, item.name], requests, folders);
    } else if (item.request) {
      requests.push({ item, folderTrail });
    }
  }
  return { requests, folders };
}

function scriptLines(event) {
  const exec = event?.script?.exec;
  if (Array.isArray(exec)) return exec.join('\n');
  return typeof exec === 'string' ? exec : '';
}

function urlRaw(request) {
  const url = request.item.request.url;
  if (!url) return '';
  return typeof url === 'string' ? url : url.raw || '';
}

const { requests, folders } = flattenItems(collection.item);
const findings = {
  hardcodedUrls: requests
    .filter((request) => /^https?:\/\//.test(urlRaw(request)))
    .map((request) => request.item.name),
  requestsWithoutTests: requests
    .filter((request) => !(request.item.event || []).some((event) => event.listen === 'test' && scriptLines(event).trim()))
    .map((request) => request.item.name),
  foldersWithoutOwners: folders
    .filter((folder) => !/owner\s*:/i.test(folder.description))
    .map((folder) => folder.name),
};

const secretPatterns = [
  ['jwt-like-token', /eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}/g],
  ['stripe-like-secret', /\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{12,}\b/g],
  ['long-bearer-token', /Bearer\s+[A-Za-z0-9._~+/=-]{24,}/gi],
  ['private-key-block', /-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----/g],
];
const secretFindings = [];
for (const [id, regex] of secretPatterns) {
  for (const match of raw.matchAll(regex)) {
    secretFindings.push({ pattern: id, line: raw.slice(0, match.index).split('\n').length });
  }
}

const baseUrlCoverage = requests.length === 0
  ? 0
  : requests.filter((request) => urlRaw(request).includes('{{baseUrl}}')).length / requests.length;

const checks = [
  {
    id: 'no-hardcoded-urls',
    status: findings.hardcodedUrls.length === 0 ? 'pass' : 'fail',
    detail: findings.hardcodedUrls.length === 0
      ? `${requests.length}/${requests.length} request URLs resolve through variables`
      : `hardcoded URL in: ${findings.hardcodedUrls.join(', ')}`,
  },
  {
    id: 'requests-have-tests',
    status: findings.requestsWithoutTests.length === 0 ? 'pass' : 'fail',
    detail: findings.requestsWithoutTests.length === 0
      ? `${requests.length}/${requests.length} requests define post-response tests`
      : `missing tests in: ${findings.requestsWithoutTests.join(', ')}`,
  },
  {
    id: 'no-secret-shaped-strings',
    status: secretFindings.length === 0 ? 'pass' : 'fail',
    detail: secretFindings.length === 0
      ? '0 high-confidence secret-shaped strings'
      : `${secretFindings.length} high-confidence finding(s): ${secretFindings.map((finding) => `${finding.pattern} at line ${finding.line}`).join('; ')}`,
  },
  {
    id: 'folders-have-owners',
    status: findings.foldersWithoutOwners.length === 0 ? 'pass' : 'fail',
    detail: findings.foldersWithoutOwners.length === 0
      ? `${folders.length}/${folders.length} folders declare Owner:`
      : `missing Owner: in folder(s): ${findings.foldersWithoutOwners.join(', ')}`,
  },
  {
    id: 'base-url-variable-coverage',
    status: baseUrlCoverage === 1 ? 'pass' : 'fail',
    detail: `${Math.round(baseUrlCoverage * 100)}% of request URLs use {{baseUrl}}`,
  },
];

const failed = checks.filter((check) => check.status === 'fail');
const scorecard = {
  schema: 'postman-collection-audit/v1',
  target: path.relative(root, absoluteTarget).replaceAll('\\', '/'),
  overall: failed.length === 0 ? 'pass' : 'fail',
  summary: {
    passed: checks.length - failed.length,
    failed: failed.length,
    requests: requests.length,
    folders: folders.length,
  },
  checks,
};

const output = `${JSON.stringify(scorecard, null, 2)}\n`;
if (outPath) {
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, output);
}
process.stdout.write(output);
process.exit(failed.length === 0 ? 0 : 1);
