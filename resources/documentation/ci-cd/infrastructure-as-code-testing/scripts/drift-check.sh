#!/usr/bin/env bash
# Minimal drift check — run on a schedule (cron or CI).
# terraform plan -detailed-exitcode: 0 = no changes, 1 = error, 2 = drift.
set -euo pipefail

module_dir="${1:-.}"

if [ ! -d "$module_dir" ]; then
  echo "Usage: $0 [terraform-module-directory]"
  exit 1
fi

cd "$module_dir"

terraform plan -detailed-exitcode > /dev/null || status=$?
status=${status:-0}

if [ "$status" -eq 2 ]; then
  echo "Drift detected: infrastructure changed outside of Terraform."
  exit 1
elif [ "$status" -ne 0 ]; then
  echo "terraform plan errored — check credentials, backend access, and state lock."
  exit 1
fi

echo "No drift detected."
