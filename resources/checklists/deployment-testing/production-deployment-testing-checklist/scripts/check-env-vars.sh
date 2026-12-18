#!/usr/bin/env bash
# Pre-deploy gate: verify every required environment variable exists in the
# target environment — compared against a reference file, not against memory.
#
# The reference file is your .env.example (or schema): any KEY= or export KEY=
# line counts as a required variable. Alternatively pass the variable names
# directly as arguments.
#
# Usage:
#   ./check-env-vars.sh [path-to-env-reference]   # default: .env.example
#   ./check-env-vars.sh DATABASE_URL JWT_SECRET   # explicit list
#
# Exit 0 when everything required is set and non-empty, 1 otherwise.
set -euo pipefail

missing=0

check_var() {
  if [ -z "${!1:-}" ]; then
    echo "MISSING: $1"
    missing=1
  fi
}

if [ $# -gt 0 ] && [ ! -f "$1" ]; then
  # Explicit variable names as arguments.
  for var in "$@"; do
    check_var "$var"
  done
else
  ref="${1:-.env.example}"
  if [ ! -f "$ref" ]; then
    echo "Reference file not found: $ref" >&2
    echo "Pass a path or explicit variable names." >&2
    exit 2
  fi
  while IFS= read -r var; do
    [ -n "$var" ] && check_var "$var"
  done < <(grep -oE '^(export[[:space:]]+)?[A-Za-z_][A-Za-z0-9_]*=' "$ref" | sed -E 's/^export[[:space:]]+//; s/=$//')
fi

if [ "$missing" -ne 0 ]; then
  echo "Required environment variables are missing — do not deploy." >&2
  exit 1
fi
echo "All required environment variables are set."
