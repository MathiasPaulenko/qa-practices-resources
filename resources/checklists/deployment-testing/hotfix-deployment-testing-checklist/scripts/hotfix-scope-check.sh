#!/usr/bin/env bash
# hotfix-scope-check.sh — verify a hotfix branch contains only the fix.
#
# A hotfix ships on a ticking clock: every commit and file beyond the fix is
# unreviewed risk. This script lists what the hotfix branch adds on top of the
# production tag and fails when the scope exceeds the limits you choose.
#
# Usage:
#   ./hotfix-scope-check.sh v1.2.3 hotfix/1.2.4 [--max-commits 1] [--max-files 3]
#
# Exit codes:
#   0 — scope is clean within the selected limits
#   1 — usage error or missing refs
#   2 — scope violation (wrong base, no fix, too many commits or too many files)

set -euo pipefail

usage() {
  echo "Usage: $0 <production-tag> <hotfix-branch> [--max-commits N] [--max-files N]" >&2
  echo "Example: $0 v1.2.3 hotfix/1.2.4 --max-commits 1 --max-files 2" >&2
}

if [ "$#" -lt 2 ]; then
  usage
  exit 1
fi

TAG="$1"
BRANCH="$2"
shift 2

MAX_COMMITS=1
MAX_FILES=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --max-commits)
      [ "$#" -ge 2 ] || { usage; exit 1; }
      MAX_COMMITS="$2"
      shift 2
      ;;
    --max-files)
      [ "$#" -ge 2 ] || { usage; exit 1; }
      MAX_FILES="$2"
      shift 2
      ;;
    *)
      usage
      exit 1
      ;;
  esac
done

case "$MAX_COMMITS" in
  ''|*[!0-9]*) echo "ERROR: --max-commits must be a positive integer." >&2; exit 1 ;;
esac
case "$MAX_FILES" in
  ''|*[!0-9]*) echo "ERROR: --max-files must be a non-negative integer." >&2; exit 1 ;;
esac

if [ "$MAX_COMMITS" -lt 1 ]; then
  echo "ERROR: --max-commits must be at least 1." >&2
  exit 1
fi

git rev-parse --verify --quiet "refs/tags/$TAG^{}" >/dev/null || {
  echo "ERROR: tag '$TAG' does not exist. Branch from the production tag, not develop." >&2
  exit 1
}
git rev-parse --verify --quiet "refs/heads/$BRANCH^{}" >/dev/null || {
  echo "ERROR: branch '$BRANCH' does not exist." >&2
  exit 1
}

if ! git merge-base --is-ancestor "$TAG" "$BRANCH"; then
  echo "FAIL: '$BRANCH' is not based on production tag '$TAG'." >&2
  echo "Branch from the tag: git checkout -b $BRANCH $TAG" >&2
  exit 2
fi

COMMITS=$(git log --oneline "$TAG..$BRANCH")
if [ -z "$COMMITS" ]; then
  COUNT=0
else
  COUNT=$(printf '%s\n' "$COMMITS" | wc -l | tr -d ' ')
fi

FILES=$(git diff --name-only "$TAG" "$BRANCH")
if [ -z "$FILES" ]; then
  FILE_COUNT=0
else
  FILE_COUNT=$(printf '%s\n' "$FILES" | wc -l | tr -d ' ')
fi

echo "Commits on $BRANCH since $TAG:"
if [ "$COUNT" -eq 0 ]; then
  echo "(none)"
else
  echo "$COMMITS"
fi
echo

echo "Changed files ($FILE_COUNT):"
if [ "$FILE_COUNT" -eq 0 ]; then
  echo "(none)"
else
  echo "$FILES"
fi
echo

if [ "$COUNT" -eq 0 ]; then
  echo "FAIL: expected the fix on top of $TAG, found 0 commits." >&2
  echo "The hotfix branch has no fix to verify." >&2
  exit 2
fi

if [ "$COUNT" -gt "$MAX_COMMITS" ]; then
  echo "FAIL: expected at most $MAX_COMMITS commit(s), found $COUNT." >&2
  echo "Every extra commit is unreviewed risk — split it out before deploying." >&2
  exit 2
fi

if [ "$MAX_FILES" -gt 0 ] && [ "$FILE_COUNT" -gt "$MAX_FILES" ]; then
  echo "FAIL: expected at most $MAX_FILES file(s) for this fix, found $FILE_COUNT." >&2
  echo "Review the diff before deploying; every extra file is scope you did not test." >&2
  exit 2
fi

COMMIT_WORD=commits
[ "$COUNT" -eq 1 ] && COMMIT_WORD=commit
FILE_WORD=files
[ "$FILE_COUNT" -eq 1 ] && FILE_WORD=file

echo "PASS: clean scope — $COUNT $COMMIT_WORD and $FILE_COUNT $FILE_WORD on top of $TAG."
