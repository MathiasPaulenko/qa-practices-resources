#!/usr/bin/env bash
set -euo pipefail

python "$(dirname "$0")/../scripts/cost_model.py" \
  --android-minutes 300 \
  --ios-minutes 120 \
  --format text
