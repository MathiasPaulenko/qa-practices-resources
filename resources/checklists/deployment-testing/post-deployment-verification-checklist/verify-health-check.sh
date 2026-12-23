#!/usr/bin/env bash
# Verifies health-check.sh against the deterministic mock server and the
# versioned PASS/FAIL transcripts. The cache-down case is the negative control:
# if component verification disappears, this harness fails.
set -euo pipefail

cd "$(dirname "$0")"
PORT="${PORT:-4173}"

run_case() {
  local mode="$1"
  local expected_file="$2"
  local expected_code="$3"

  node mock-health-server.mjs "$PORT" "$mode" >/tmp/post-deploy-health-mock.log 2>&1 &
  local server_pid=$!

  local ready=0
  for _ in $(seq 1 50); do
    if curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
      ready=1
      break
    fi
    sleep 0.1
  done

  if [ "$ready" -ne 1 ]; then
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
    printf 'FAIL: mock server did not become ready on port %s\n' "$PORT" >&2
    return 1
  fi

  set +e
  local output
  output=$(BASE_URL="http://127.0.0.1:$PORT" ./health-check.sh 2>&1)
  local code=$?
  set -e

  kill "$server_pid" 2>/dev/null || true
  wait "$server_pid" 2>/dev/null || true

  if [ "$code" -ne "$expected_code" ]; then
    printf 'FAIL: %s exited %s, expected %s\n' "$mode" "$code" "$expected_code" >&2
    return 1
  fi

  if ! diff -u "$expected_file" <(printf '%s\n' "$output"); then
    printf 'FAIL: %s output diverged from %s\n' "$mode" "$expected_file" >&2
    return 1
  fi

  printf 'PASS: %s transcript matches (exit %s).\n' "$mode" "$code"
}

run_case healthy evidence/health-check-pass.txt 0
run_case cache-down evidence/health-check-fail.txt 1
