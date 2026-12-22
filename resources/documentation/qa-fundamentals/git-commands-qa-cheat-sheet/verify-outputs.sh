#!/usr/bin/env bash
# verify-outputs.sh — rebuilds the fixture in a temp dir, regenerates the
# transcripts and diffs them against the versioned outputs/. Exit 0 when the
# evidence still reproduces byte for byte, 1 when anything drifted.
#
# Discriminating case for verification: bisect-run-transcript.txt must end with
# the commit "Refactor total calculation into steps" as the first bad commit.
# Sabotage test: edit build-fixture-repo.sh so the refactor keeps the discount
# step — the bisect transcript then diverges (no bad commit exists in range)
# and this script must fail.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

OUTPUT_DIR="$tmp" bash "$here/run-demo.sh" >/dev/null

status=0
for f in release-scope.txt bisect-run-transcript.txt reflog-recovery.txt range-diff.txt; do
  if ! diff -q "$here/outputs/$f" "$tmp/$f" >/dev/null; then
    echo "DRIFT: $f no longer reproduces the versioned output" >&2
    diff -u "$here/outputs/$f" "$tmp/$f" | head -30 >&2 || true
    status=1
  fi
done

if [ "$status" -eq 0 ]; then
  echo "outputs verified: all four transcripts reproduce byte for byte"
fi
exit "$status"
