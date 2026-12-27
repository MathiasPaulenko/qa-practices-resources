#!/usr/bin/env bash
# Run both local failover drills, render the SVG evidence and validate the artifact contract.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

if [ -n "${PYTHON:-}" ]; then
  PYTHON_BIN="${PYTHON}"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "Python 3.11+ is required" >&2
  exit 1
fi

DATESTAMP="${DATE:-$(date -u +%F)}"
KEEP_ARGS=()
if [ "${KEEP:-0}" = "1" ]; then
  KEEP_ARGS+=(--keep)
fi

echo "[failover-drill] running PostgreSQL drill for ${DATESTAMP}"
"${PYTHON_BIN}" scripts/postgres_failover_drill.py --date "${DATESTAMP}" "${KEEP_ARGS[@]}"

echo "[failover-drill] running HAProxy active/passive drill for ${DATESTAMP}"
"${PYTHON_BIN}" scripts/lb_failover_drill.py --date "${DATESTAMP}" "${KEEP_ARGS[@]}"

echo "[failover-drill] rendering PostgreSQL write timeline"
"${PYTHON_BIN}" scripts/render_failover_timeline.py --date "${DATESTAMP}"

echo "[failover-drill] rendering PostgreSQL consistency evidence"
"${PYTHON_BIN}" scripts/render_failover_consistency.py --date "${DATESTAMP}"

echo "[failover-drill] rendering HAProxy backend transition evidence"
"${PYTHON_BIN}" scripts/render_lb_transition.py --date "${DATESTAMP}"

if "${PYTHON_BIN}" -m pytest --version >/dev/null 2>&1; then
  echo "[failover-drill] validating artifact contracts"
  "${PYTHON_BIN}" -m pytest -q tests/test_artifact_contracts.py
else
  echo "[failover-drill] pytest is not installed; skipping artifact contract tests" >&2
fi
