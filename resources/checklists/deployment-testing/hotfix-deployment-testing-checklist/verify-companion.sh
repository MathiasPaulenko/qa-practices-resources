#!/usr/bin/env bash
# Verifies the hotfix companion scripts against deterministic fixtures and the
# versioned PASS/FAIL transcripts. The wrong-version and scope-creep cases are
# the negative controls: if either script stops rejecting dangerous input, this
# harness fails.
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$PWD"
TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

make_git_fixture() {
  REPO="$TMP_DIR/repo"
  mkdir -p "$REPO"
  cd "$REPO"
  git init -q -b main
  git config core.autocrlf false
  git config user.name "QA Fixture"
  git config user.email "qa-fixture@example.com"

  commit_all() {
    local message="$1"
    local tick="$2"
    local timestamp
    timestamp=$(printf '2026-01-01T00:%02d:00Z' "$tick")
    GIT_AUTHOR_DATE="$timestamp" GIT_COMMITTER_DATE="$timestamp" git commit -q -m "$message"
  }

  mkdir -p src
  printf 'base v1\n' > src/app.ts
  git add src/app.ts
  commit_all 'chore: base application' 1

  git branch hotfix/wrong-base

  printf 'base v1.2.3\n' > src/app.ts
  git add src/app.ts
  commit_all 'chore: release v1.2.3' 2
  git tag v1.2.3

  git checkout -q hotfix/wrong-base
  printf 'fix without production base\n' > src/fix.ts
  git add src/fix.ts
  commit_all 'fix: commit on wrong base' 3

  git checkout -q -b hotfix/pass v1.2.3
  mkdir -p src/checkout
  printf 'export const cartTotal = (value?: number) => value ?? 0;\n' > src/checkout/cart-total.ts
  git add src/checkout/cart-total.ts
  commit_all 'fix: handle null cart totals on checkout retry' 4

  git checkout -q -b hotfix/zero v1.2.3

  git checkout -q -b hotfix/multi v1.2.3
  mkdir -p src/checkout
  printf 'export const cartTotal = (value?: number) => value ?? 0;\n' > src/checkout/cart-total.ts
  git add src/checkout/cart-total.ts
  commit_all 'fix: handle null cart totals on checkout retry' 5
  printf 'unrelated copy tweak\n' > src/marketing-copy.ts
  git add src/marketing-copy.ts
  commit_all 'chore: unrelated copy tweak' 6

  git checkout -q -b hotfix/scope-creep v1.2.3
  mkdir -p src/checkout
  printf 'export const cartTotal = (value?: number) => value ?? 0;\n' > src/checkout/cart-total.ts
  printf 'unrelated copy tweak\n' > src/marketing-copy.ts
  git add src/checkout/cart-total.ts src/marketing-copy.ts
  commit_all 'fix: handle null cart totals plus unrelated copy' 7

  cd "$ROOT"
}

run_scope_case() {
  local name="$1"
  local branch="$2"
  local extra_args="$3"
  local expected_file="$4"
  local expected_code="$5"

  set +e
  local output
  # shellcheck disable=SC2086
  output=$(cd "$REPO" && "$ROOT/scripts/hotfix-scope-check.sh" v1.2.3 "$branch" $extra_args 2>&1)
  local code=$?
  set -e

  if [ "${CAPTURE_EVIDENCE:-0}" = "1" ]; then
    printf '%s\n' "$output" > "$expected_file"
  fi

  if [ "$code" -ne "$expected_code" ]; then
    printf 'FAIL: %s exited %s, expected %s\n%s\n' "$name" "$code" "$expected_code" "$output" >&2
    return 1
  fi

  if ! diff -u "$expected_file" <(printf '%s\n' "$output"); then
    printf 'FAIL: %s output diverged from %s\n' "$name" "$expected_file" >&2
    return 1
  fi

  printf 'PASS: %s transcript matches (exit %s).\n' "$name" "$code"
}

make_fake_date() {
  FAKE_BIN="$TMP_DIR/fake-bin"
  mkdir -p "$FAKE_BIN"
  cat > "$FAKE_BIN/date" <<'EOF'
#!/usr/bin/env bash
state="${FAKE_DATE_STATE:?missing FAKE_DATE_STATE}"
if [ ! -f "$state" ]; then
  printf '1000000000\n' > "$state"
  printf '1000000000\n'
else
  start=$(cat "$state")
  delta="${FAKE_DATE_DELTA_NS:-42000000}"
  printf '%s\n' $((start + delta))
fi
EOF
  chmod +x "$FAKE_BIN/date"
}

run_post_case() {
  local mode="$1"
  local limit="$2"
  local delta_ns="$3"
  local expected_file="$4"
  local expected_code="$5"
  local port="${PORT:-4174}"

  node mock-health-server.mjs "$port" "$mode" >"$TMP_DIR/mock-$mode.log" 2>&1 &
  local server_pid=$!

  local ready=0
  for _ in $(seq 1 50); do
    if curl -fsS "http://127.0.0.1:$port/health" >/dev/null 2>&1; then
      ready=1
      break
    fi
    sleep 0.1
  done

  if [ "$ready" -ne 1 ]; then
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
    printf 'FAIL: mock server did not become ready for %s\n' "$mode" >&2
    return 1
  fi

  local state_file="$TMP_DIR/date-state-$mode"
  rm -f "$state_file"

  set +e
  local output
  output=$(PATH="$FAKE_BIN:$PATH" FAKE_DATE_STATE="$state_file" FAKE_DATE_DELTA_NS="$delta_ns" ./scripts/post-deploy-verify.sh "http://127.0.0.1:$port/health" 1.2.4-hotfix "$limit" 2>&1)
  local code=$?
  set -e

  kill "$server_pid" 2>/dev/null || true
  wait "$server_pid" 2>/dev/null || true

  if [ "${CAPTURE_EVIDENCE:-0}" = "1" ]; then
    printf '%s\n' "$output" > "$expected_file"
  fi

  if [ "$code" -ne "$expected_code" ]; then
    printf 'FAIL: post-deploy %s exited %s, expected %s\n%s\n' "$mode" "$code" "$expected_code" "$output" >&2
    return 1
  fi

  if ! diff -u "$expected_file" <(printf '%s\n' "$output"); then
    printf 'FAIL: post-deploy %s output diverged from %s\n' "$mode" "$expected_file" >&2
    return 1
  fi

  printf 'PASS: post-deploy %s transcript matches (exit %s).\n' "$mode" "$code"
}

make_git_fixture
make_fake_date

run_scope_case scope-pass hotfix/pass '--max-files 1' evidence/hotfix-scope-pass.txt 0
run_scope_case scope-zero-commit hotfix/zero '' evidence/hotfix-scope-zero-commit.txt 2
run_scope_case scope-multi-commit hotfix/multi '' evidence/hotfix-scope-multi-commit.txt 2
run_scope_case scope-creep hotfix/scope-creep '--max-files 1' evidence/hotfix-scope-creep.txt 2
run_scope_case scope-wrong-base hotfix/wrong-base '' evidence/hotfix-scope-wrong-base.txt 2

run_post_case pass 2000 42000000 evidence/post-deploy-verify-pass.txt 0
run_post_case wrong-version 2000 42000000 evidence/post-deploy-verify-wrong-version.txt 2
run_post_case missing-version 2000 42000000 evidence/post-deploy-verify-missing-version.txt 2
run_post_case slow 100 250000000 evidence/post-deploy-verify-slow.txt 2

printf 'PASS: all hotfix companion checks passed.\n'
