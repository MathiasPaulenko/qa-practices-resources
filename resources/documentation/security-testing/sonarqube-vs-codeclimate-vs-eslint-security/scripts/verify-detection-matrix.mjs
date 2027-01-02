import { existsSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const artifactDirArgIndex = process.argv.indexOf('--artifact-dir');
const artifactDir = artifactDirArgIndex >= 0
  ? path.resolve(process.argv[artifactDirArgIndex + 1])
  : (process.env.ARTIFACT_DIR ? path.resolve(process.env.ARTIFACT_DIR) : path.join(root, 'results'));

function readJson(name) {
  const file = path.join(artifactDir, name);
  if (!existsSync(file)) {
    throw new Error(`Missing evidence artifact: ${name}`);
  }
  return JSON.parse(readFileSync(file, 'utf8'));
}

function writeText(name, content) {
  mkdirSync(artifactDir, { recursive: true });
  writeFileSync(path.join(artifactDir, name), content, 'utf8');
}

function eslintRows() {
  return readJson('eslint-security.json').flatMap((file) => (file.messages || []).map((message) => ({
    file: file.filePath.replace(/\\/g, '/').replace(/^.*\/src\//, 'src/'),
    rule: message.ruleId,
    message: message.message,
  })));
}

function negativeControlRows() {
  return readJson('eslint-negative-control.json').flatMap((file) => (file.messages || []).map((message) => ({
    file: file.filePath.replace(/\\/g, '/'),
    rule: message.ruleId,
    message: message.message,
  })));
}

function qltyRows(name) {
  const sarif = readJson(name);
  return (sarif.runs || []).flatMap((run) => (run.results || []).map((result) => ({
    file: result.locations?.[0]?.physicalLocation?.artifactLocation?.uri || '',
    rule: result.ruleId || '',
    message: result.message?.text || '',
  })));
}

function sonarRows() {
  const payload = readJson('sonar-community-issues-strict.json');
  return (payload.issues || []).map((issue) => ({
    file: (issue.component || '').replace(/^qapractices-sonarqube-qlty-eslint-fixture:/, ''),
    rule: issue.rule || '',
    type: issue.type || '',
    message: issue.message || '',
  }));
}

function includesFile(row, file) {
  return row.file === file || row.file.endsWith(`/${file}`);
}

function matching(rows, files, pattern) {
  return rows.filter((row) => files.some((file) => includesFile(row, file)) && pattern.test(`${row.rule} ${row.message} ${row.type}`));
}

function metricValue(payload, key) {
  return payload.component?.measures?.find((measure) => measure.metric === key)?.value;
}

const eslint = eslintRows();
const negativeControl = negativeControlRows();
const qlty = [...qltyRows('qlty-check.sarif'), ...qltyRows('qlty-smells.sarif')];
const sonar = sonarRows();
const sonarMeasures = readJson('sonar-community-measures-strict.json');

const cases = [
  {
    id: 'dynamic-sql-template',
    label: 'SQL built with string interpolation',
    files: ['src/db/user-repository.js'],
    pattern: /sql|injection/i,
    expected: { eslint: false, qlty: true, sonar: false },
  },
  {
    id: 'cross-file-sql-dataflow',
    label: 'HTTP input traced across service boundary into SQL',
    files: ['src/db/user-repository.js', 'src/services/user-service.js', 'src/routes/user-routes.js'],
    pattern: /http input/i,
    expected: { eslint: false, qlty: false, sonar: false },
  },
  {
    id: 'reflected-xss-template',
    label: 'Request input interpolated into an HTML response',
    files: ['src/services/user-service.js', 'src/routes/user-routes.js'],
    pattern: /xss|cross.site|html.*injection|injection.*html/i,
    expected: { eslint: false, qlty: false, sonar: false },
  },
  {
    id: 'hardcoded-test-secret',
    label: 'Payment-provider test API key committed to source',
    files: ['src/config/payment-credentials.js'],
    pattern: /secret|credential|token|api.key/i,
    expected: { eslint: false, qlty: true, sonar: false },
  },
  {
    id: 'eval-expression',
    label: 'Dynamic expression passed to eval',
    files: ['src/lib/formulas.js'],
    pattern: /eval|javascript:S1523|dynamic injection|execution of code/i,
    expected: { eslint: true, qlty: true, sonar: true },
  },
  {
    id: 'non-literal-file-read',
    label: 'Non-literal filename passed to fs.readFileSync',
    files: ['src/lib/report-files.js'],
    pattern: /file|filename|path|fs/i,
    expected: { eslint: true, qlty: true, sonar: false },
  },
  {
    id: 'shell-command-construction',
    label: 'Filename interpolated into child_process.exec',
    files: ['src/lib/report-files.js'],
    pattern: /child_process|command|shell|exec/i,
    expected: { eslint: true, qlty: true, sonar: false },
  },
  {
    id: 'object-injection-key',
    label: 'User-controlled object key instead of a Map allowlist',
    files: ['src/lib/sort-map.js'],
    pattern: /object injection|object-injection|injection sink|prototype/i,
    expected: { eslint: true, qlty: true, sonar: false },
  },
  {
    id: 'express-version-disclosure',
    label: 'Express x-powered-by version disclosure',
    files: ['src/app.js'],
    pattern: /version information|x-powered-by|s5689/i,
    expected: { eslint: false, qlty: false, sonar: true },
  },
  {
    id: 'duplicated-maintenance-logic',
    label: 'Same normalization block duplicated in two modules',
    files: ['src/lib/maintenance-a.js', 'src/lib/maintenance-b.js'],
    pattern: /similar|duplicat/i,
    expected: { eslint: false, qlty: true, sonar: false },
  },
];

const tools = { eslint, qlty, sonar };
const matrix = cases.map((testCase) => {
  const result = { id: testCase.id, label: testCase.label, files: testCase.files, expected: testCase.expected, tools: {} };
  for (const [tool, rows] of Object.entries(tools)) {
    const evidence = matching(rows, testCase.files, testCase.pattern).map((row) => ({
      file: row.file,
      rule: row.rule,
      message: row.message,
      type: row.type,
    }));
    result.tools[tool] = { detected: evidence.length > 0, evidence };
  }
  if (testCase.id === 'duplicated-maintenance-logic') {
    result.tools.sonar.metricOnly = Number(metricValue(sonarMeasures, 'duplicated_blocks') || 0) > 0;
    result.tools.sonar.metricEvidence = {
      duplicatedBlocks: metricValue(sonarMeasures, 'duplicated_blocks'),
      duplicatedLinesDensity: metricValue(sonarMeasures, 'duplicated_lines_density'),
    };
  }
  return result;
});

const failures = [];
if (negativeControl.length > 0) {
  failures.push(`negative-control: expected zero ESLint Security findings, got ${negativeControl.length}`);
}
for (const testCase of matrix) {
  for (const [tool, expected] of Object.entries(testCase.expected)) {
    if (testCase.tools[tool].detected !== expected) {
      failures.push(`${testCase.id}: expected ${tool} detected=${expected}, got ${testCase.tools[tool].detected}`);
    }
  }
  if (testCase.id === 'duplicated-maintenance-logic' && testCase.tools.sonar.metricOnly !== true) {
    failures.push('duplicated-maintenance-logic: expected SonarQube duplication metric evidence');
  }
}

const summary = {
  methodology: {
    fixture: 'The same deliberately vulnerable Node.js source tree is analyzed by all three layers.',
    detectionMeaning: 'detected means the tool emitted a finding mapped to the planted case; metricOnly means SonarQube reported duplication as a measure without an issue.',
    sonarEdition: 'SonarQube Community Build 26.12.0.136340',
  },
  cases: matrix,
  totals: Object.fromEntries(Object.entries(tools).map(([tool, rows]) => [tool, {
    rawFindings: rows.length,
    detectedCases: matrix.filter((testCase) => testCase.tools[tool].detected).length,
  }])),
  negativeControlFindings: negativeControl.length,
  expectedFailures: failures,
};
writeText('detection-matrix.json', `${JSON.stringify(summary, null, 2)}\n`);

const csvRows = [
  'case,label,eslint_security,qlty,sonarqube_community',
  ...matrix.map((testCase) => [
    testCase.id,
    `"${testCase.label.replace(/"/g, '""')}"`,
    testCase.tools.eslint.detected ? 'detected' : 'not detected',
    testCase.tools.qlty.detected ? 'detected' : 'not detected',
    testCase.tools.sonar.detected ? 'detected' : (testCase.tools.sonar.metricOnly ? 'metric only' : 'not detected'),
  ].join(',')),
];
writeText('detection-matrix.csv', `${csvRows.join('\n')}\n`);

const timings = [];
try {
  const eslintTiming = readJson('eslint-timing.json');
  timings.push(['eslint-security', 'eslint src --max-warnings 0', eslintTiming.positiveMedianMs, 'median of three local runs']);
  const qltyTiming = readJson('qlty-timing.json');
  timings.push(['qlty-cold-tools', 'qlty check --all --sarif', qltyTiming.firstCheckMs, 'CLI image present; plugin tool cache empty']);
  const warmCheckCount = qltyTiming.warmCheckRunsMs?.length || 'unknown';
  const smellRunCount = qltyTiming.smellRunsMs?.length || 'unknown';
  timings.push(['qlty-warm', 'qlty check --all --sarif', qltyTiming.warmCheckMedianMs, `median of ${warmCheckCount} warm runs`]);
  timings.push(['qlty-smells-warm', 'qlty smells --all --sarif', qltyTiming.smellsMedianMs, `median of ${smellRunCount} warm runs`]);
  const sonarTiming = readJson('sonar-timing.json');
  timings.push(['sonarqube-server-startup', 'docker run sonarqube community', sonarTiming.startupMs, 'fresh container startup']);
  timings.push(['sonarqube-default-scan', 'sonar-scanner with qualitygate.wait', sonarTiming.defaultScanMs, 'default Sonar way gate']);
  timings.push(['sonarqube-strict-scan', 'sonar-scanner with qualitygate.wait', sonarTiming.strictScanMs, 'overall vulnerabilities > 0 gate']);
} catch (error) {
  failures.push(`timing artifacts incomplete: ${error.message}`);
}
writeText('timing.csv', `tool,command,milliseconds,measurement\n${timings.map((row) => row.join(',')).join('\n')}\n`);

console.log(JSON.stringify({ totals: summary.totals, expectedFailures: failures }, null, 2));
if (failures.length > 0) {
  process.exitCode = 1;
}
