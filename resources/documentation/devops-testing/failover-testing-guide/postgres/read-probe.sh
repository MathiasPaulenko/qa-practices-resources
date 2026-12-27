#!/usr/bin/env bash
set -u

OUTPUT_FILE="${OUTPUT_FILE:-/artifacts/postgres-read-probes.csv}"
DURATION_SECONDS="${DURATION_SECONDS:-40}"
INTERVAL_SECONDS="${INTERVAL_SECONDS:-0.30}"
PROBE_DSN="${PROBE_DSN:-host=failover-pg-replica dbname=appdb user=probe password=probe-pass connect_timeout=1}"

mkdir -p "$(dirname "$OUTPUT_FILE")"
echo "seq,attempt_ts_epoch,ts_epoch,ts_utc,status,latency_ms,in_recovery,max_visible_seq,stale,error" > "$OUTPUT_FILE"

end=$((SECONDS + DURATION_SECONDS))
seq=0
while [ "$SECONDS" -lt "$end" ]; do
  seq=$((seq + 1))
  error_file="/tmp/read-probe-${seq}.err"
  attempt_ts_epoch="$EPOCHREALTIME"
  start_micro="${EPOCHREALTIME/./}"

  output=$(psql "$PROBE_DSN" -X -q -t -A -F '|' -v ON_ERROR_STOP=1 -c "SELECT pg_is_in_recovery(), COALESCE((SELECT max(seq) FROM failover_probe), 0);" 2>"$error_file")
  rc=$?
  end_micro="${EPOCHREALTIME/./}"
  ts_epoch="$EPOCHREALTIME"
  ts_utc="$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)"
  latency_ms=$(( (10#$end_micro - 10#$start_micro) / 1000 ))

  if [ "$rc" -eq 0 ] && [ -n "$output" ]; then
    IFS='|' read -r in_recovery max_visible <<EOF
$output
EOF
    echo "${seq},${attempt_ts_epoch},${ts_epoch},${ts_utc},success,${latency_ms},${in_recovery},${max_visible},," >> "$OUTPUT_FILE"
  else
    error=$(tr '\n' ' ' < "$error_file" | tr ',' ';' | tr '"' "'")
    echo "${seq},${attempt_ts_epoch},${ts_epoch},${ts_utc},error,${latency_ms},,,,${error}" >> "$OUTPUT_FILE"
  fi
  rm -f "$error_file"
  sleep "$INTERVAL_SECONDS"
done
