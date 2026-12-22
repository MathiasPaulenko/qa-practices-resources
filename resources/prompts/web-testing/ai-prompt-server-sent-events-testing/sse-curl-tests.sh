#!/usr/bin/env bash
# Manual SSE verification scenarios with curl.
# Requires curl 8.x with --no-buffer. Usage: ./sse-curl-tests.sh https://your-app.example/events
BASE="${1:?usage: sse-curl-tests.sh <events-url>}"

echo "== SSE-001: headers and stream open (Ctrl+C to stop) =="
curl -sS --no-buffer -N -D - -o /dev/null -H "Accept: text/event-stream" --max-time 10 "$BASE" \
  | grep -iE 'content-type|cache-control|x-accel-buffering'

echo "== SSE-006: proxy buffering check — events should arrive ~1s apart =="
curl -sS --no-buffer -N -H "Accept: text/event-stream" --max-time 15 "$BASE" \
  | while IFS= read -r line; do [ -n "$line" ] && printf '%s %s\n' "$(date +%H:%M:%S.%3N)" "$line"; done

echo "== SSE-003: resume with Last-Event-ID =="
LAST_ID=47
curl -sS --no-buffer -N -H "Accept: text/event-stream" -H "Last-Event-ID: $LAST_ID" --max-time 10 "$BASE" \
  | head -5

echo "== Heartbeat: expect a ': ping' comment line within the heartbeat interval =="
curl -sS --no-buffer -N -H "Accept: text/event-stream" --max-time 35 "$BASE" | grep -m1 '^:'
