#!/usr/bin/env bash
set -u

OUTPUT_FILE="${OUTPUT_FILE:-/artifacts/postgres-failover-probes.csv}"
DURATION_SECONDS="${DURATION_SECONDS:-40}"
INTERVAL_SECONDS="${INTERVAL_SECONDS:-0.25}"
PROBE_TIMEOUT_SECONDS="${PROBE_TIMEOUT_SECONDS:-4}"
PROBE_DSN="${PROBE_DSN:-host=failover-pg-primary,failover-pg-replica port=5432,5432 dbname=appdb user=probe password=probe-pass target_session_attrs=read-write connect_timeout=1}"

mkdir -p "$(dirname "$OUTPUT_FILE")"
echo "seq,attempt_ts_epoch,ts_epoch,ts_utc,status,latency_ms,server_host,server_port,probe_seq,write_lsn,error" > "$OUTPUT_FILE"

end=$((SECONDS + DURATION_SECONDS))
seq=0
while [ "$SECONDS" -lt "$end" ]; do
  seq=$((seq + 1))
  error_file="/tmp/write-probe-${seq}.err"
  attempt_ts_epoch="$EPOCHREALTIME"
  start_micro="${EPOCHREALTIME/./}"

  output=$(timeout "${PROBE_TIMEOUT_SECONDS}s" psql "$PROBE_DSN" -X -q -t -A -F '|' -v ON_ERROR_STOP=1 -c "WITH inserted AS (INSERT INTO failover_probe(seq) VALUES (${seq}) RETURNING seq) SELECT seq, pg_current_wal_insert_lsn()::text, host(inet_server_addr()), inet_server_port() FROM inserted;" 2>"$error_file")
  rc=$?
  end_micro="${EPOCHREALTIME/./}"
  ts_epoch="$EPOCHREALTIME"
  ts_utc="$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)"
  latency_ms=$(( (10#$end_micro - 10#$start_micro) / 1000 ))

  if [ "$rc" -eq 0 ] && [ -n "$output" ]; then
    IFS='|' read -r probe_seq write_lsn server_host server_port <<EOF
$output
EOF
    echo "${seq},${attempt_ts_epoch},${ts_epoch},${ts_utc},success,${latency_ms},${server_host},${server_port},${probe_seq},${write_lsn}," >> "$OUTPUT_FILE"
  else
    error=$(tr '\n' ' ' < "$error_file" | tr ',' ';' | tr '"' "'")
    if [ "$rc" -eq 124 ]; then
      error="probe timeout after ${PROBE_TIMEOUT_SECONDS}s"
    fi
    echo "${seq},${attempt_ts_epoch},${ts_epoch},${ts_utc},error,${latency_ms},,,,,${error}" >> "$OUTPUT_FILE"
  fi
  rm -f "$error_file"
  sleep "$INTERVAL_SECONDS"
done
