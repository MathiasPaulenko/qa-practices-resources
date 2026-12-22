#!/usr/bin/env bash
# cold-start.sh — measure native Android cold start via adb am start -W.
# Usage: ./cold-start.sh <package> <activity> [iterations]
# Example: ./cold-start.sh com.example.app com.example.app/.MainActivity 20

set -euo pipefail

PACKAGE="${1:?Usage: $0 <package> <activity> [iterations]}"
ACTIVITY="${2:?Usage: $0 <package> <activity> [iterations]}"
ITERATIONS="${3:-20}"

times=()

for i in $(seq 1 "$ITERATIONS"); do
  # Force-stop so every run is a real cold start, then let the system settle.
  adb shell am force-stop "$PACKAGE"
  sleep 1

  output=$(adb shell am start -W -n "$ACTIVITY")
  total_ms=$(echo "$output" | grep -oE 'TotalTime: [0-9]+' | awk '{print $2}')

  if [[ -z "${total_ms:-}" ]]; then
    echo "iteration $i: failed to parse TotalTime" >&2
    echo "$output" >&2
    exit 1
  fi

  times+=("$total_ms")
  echo "iteration $i: ${total_ms} ms"
done

# Sort numerically and compute P50 / P95.
sorted=$(printf '%s\n' "${times[@]}" | sort -n)
p50=$(echo "$sorted" | awk -v n="$ITERATIONS" 'NR==int(n*0.50+0.999)')
p95=$(echo "$sorted" | awk -v n="$ITERATIONS" 'NR==int(n*0.95+0.999)')

echo "---"
echo "P50: ${p50} ms"
echo "P95: ${p95} ms"
echo "{\"metric\": \"cold_start_p95_ms\", \"value\": ${p95}}"

# Exit non-zero above the 2000 ms target so CI can gate on it.
[[ "$p95" -le 2000 ]]
