#!/usr/bin/env bash
# run-demo.sh — builds the fixture repo and captures the three demo transcripts
# versioned in outputs/. Set OUTPUT_DIR to redirect the capture (used by
# verify-outputs.sh). Every echoed "$" line is a command that really runs.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
out="${OUTPUT_DIR:-$here/outputs}"
mkdir -p "$out"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

bash "$here/build-fixture-repo.sh" "$work/repo" >/dev/null
cd "$work/repo"
cp "$here/check.sh" ./check.sh  # untracked on purpose: survives bisect checkouts

run() {
  local line="" arg
  for arg in "$@"; do
    case "$arg" in
      *[!a-zA-Z0-9._/~-]*) line+=" '$arg'" ;;
      *) line+=" $arg" ;;
    esac
  done
  printf '$%s\n' "$line"
  "$@" 2>&1
  printf '\n'
}

# --- demo 1: scope regression testing between releases ----------------------
{
  run git log v1.0.0..v2.0.0 --oneline --no-merges
  run git diff --name-only v1.0.0..v2.0.0
  run git diff --stat v1.0.0..v2.0.0
} > "$out/release-scope.txt"

# --- demo 2: recover a commit lost to reset --hard ---------------------------
# Runs before the bisect demo so the reflog transcript is free of bisect noise.
{
  printf '# test-notes.md is created with exploratory session notes and staged\n\n'
  echo "- login with expired session cookie loops back to /login" > test-notes.md
  git add test-notes.md
  GIT_AUTHOR_DATE="@1736726400 +0000" GIT_COMMITTER_DATE="@1736726400 +0000" \
    run git commit -m "Add exploratory test notes"
  run git reset --hard HEAD~1
  run ls test-notes.md
  run git reflog -4
  lost="$(git rev-parse 'HEAD@{1}')"
  run git reset --hard "$lost"
  run ls test-notes.md
} > "$out/reflog-recovery.txt" 2>&1 || true

# ls of a missing file exits non-zero; the demo continues on purpose, so the
# capture above never aborts the script.

# --- demo 3: hunt the regression with git bisect run -------------------------
{
  run git bisect start
  run git bisect bad v2.0.0
  run git bisect good v1.0.0
  run git bisect run bash ./check.sh
  run git bisect reset
} > "$out/bisect-run-transcript.txt"

# --- demo 4: retest scope after the force-push -------------------------------
{
  run git range-diff pr-42...pr-42-v2
} > "$out/range-diff.txt"

echo "outputs written to $out"
