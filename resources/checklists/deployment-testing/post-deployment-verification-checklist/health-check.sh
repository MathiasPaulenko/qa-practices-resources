#!/usr/bin/env bash
# Post-deploy health check — verifies the health endpoint returns 200
# and required components report "up".
#
# Usage:
#   BASE_URL=https://api.yourdomain.com ./health-check.sh
#
# Requires: bash, curl, node
set -euo pipefail

BASE_URL="${BASE_URL:?Set BASE_URL to your API host, e.g. https://api.yourdomain.com}"

read -r -d '' CHECK_HEALTH <<'NODE' || true
let input = '';
process.stdin.on('data', (chunk) => {
  input += chunk;
});
process.stdin.on('end', () => {
  let body;
  try {
    body = JSON.parse(input);
  } catch {
    console.log('FAIL: health response is not valid JSON');
    process.exit(1);
  }

  console.log(JSON.stringify(body, null, 2));

  if (body.status !== 'healthy') {
    console.log(`FAIL: status is '${body.status}', expected 'healthy'`);
    process.exit(1);
  }

  for (const component of ['database', 'cache']) {
    const value = body[component] ?? 'missing';
    if (value !== 'up') {
      console.log(`FAIL: component '${component}' is '${value}'`);
      process.exit(1);
    }
  }

  console.log('PASS: health endpoint healthy, database and cache up.');
});
NODE

printf 'Checking %s/health ...\n' "$BASE_URL"
response=$(curl -fsS "$BASE_URL/health" -H "Accept: application/json")
printf '%s' "$response" | node -e "$CHECK_HEALTH"
