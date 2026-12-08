#!/usr/bin/env python3
"""Send a W3C traceparent probe and query Jaeger 2.23 for the same trace."""

import json
import os
import urllib.error
import urllib.request

TRACE_ID = os.environ.get("TRACE_ID", "4bf92f3577b34da6a3ce929d0e0e4736")
SPAN_ID = os.environ.get("SPAN_ID", "00f067aa0ba902b7")
TARGET_URL = os.environ.get("TARGET_URL", "https://staging.qapractices.com/api/health")
JAEGER_API = os.environ.get("JAEGER_API", "http://localhost:16686")

headers = {"traceparent": f"00-{TRACE_ID}-{SPAN_ID}-01"}
request = urllib.request.Request(TARGET_URL, headers=headers)
try:
    with urllib.request.urlopen(request, timeout=10) as response:
        print(f"probe status: {response.status}")
except urllib.error.URLError as exc:
    raise SystemExit(f"probe request failed: {exc}") from exc

trace_url = f"{JAEGER_API}/api/traces/{TRACE_ID}"
try:
    with urllib.request.urlopen(trace_url, timeout=10) as response:
        payload = json.load(response)
except urllib.error.URLError as exc:
    raise SystemExit(f"jaeger query failed: {exc}") from exc

spans = payload.get("data", [{}])[0].get("spans", [])
print(f"spans returned for {TRACE_ID}: {len(spans)}")
if not spans:
    raise SystemExit("trace context did not reach the tracing backend")

services = sorted({span.get("process", {}).get("serviceName", "unknown") for span in spans})
print("services in trace: " + ", ".join(services))
