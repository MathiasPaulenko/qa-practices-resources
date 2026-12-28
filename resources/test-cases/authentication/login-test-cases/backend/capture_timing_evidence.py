"""Capture raw timing and status measurements for the login contract charts.

Runs the embedded mock in secure and vulnerable modes and records per-attempt
data into evidence/backend-timing-data.json. The captured artifact is versioned
as evidence: the chart generator must reproduce the SVGs byte-identically from
this JSON, not re-measure.
"""

from __future__ import annotations

import json
import statistics
import threading
import time
from pathlib import Path

import httpx
from mock_auth_server import make_server

CANONICAL_PATH = Path(__file__).resolve().parents[1] / "evidence" / "backend-timing-data.json"
ENUMERATION_SAMPLES = 20
THROTTLE_ATTEMPTS = 15


def run_server(mode: str):
    server = make_server(mode=mode)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    return server, thread, f"http://{host}:{port}"


def stop_server(server, thread) -> None:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def timed_login(client: httpx.Client, username: str, password: str) -> tuple[int, float]:
    started = time.perf_counter()
    response = client.post("/login", json={"username": username, "password": password})
    elapsed_ms = (time.perf_counter() - started) * 1000
    return response.status_code, elapsed_ms


def measure_enumeration(mode: str) -> dict:
    server, thread, base_url = run_server(mode)
    try:
        with httpx.Client(base_url=base_url, timeout=5) as client:
            existing: list[float] = []
            unknown: list[float] = []
            for _ in range(ENUMERATION_SAMPLES):
                _, elapsed_existing = timed_login(client, "qa_user", "wrong-password")
                _, elapsed_unknown = timed_login(client, "missing_user", "wrong-password")
                existing.append(round(elapsed_existing, 2))
                unknown.append(round(elapsed_unknown, 2))
    finally:
        stop_server(server, thread)

    return {
        "samplesPerUser": ENUMERATION_SAMPLES,
        "existingUserMs": existing,
        "unknownUserMs": unknown,
        "medianExistingMs": round(statistics.median(existing), 2),
        "medianUnknownMs": round(statistics.median(unknown), 2),
    }


def measure_throttling(mode: str) -> dict:
    server, thread, base_url = run_server(mode)
    try:
        attempts = []
        with httpx.Client(base_url=base_url, timeout=5) as client:
            for attempt in range(1, THROTTLE_ATTEMPTS + 1):
                status, elapsed = timed_login(client, "qa_user", "wrong-password")
                attempts.append({"attempt": attempt, "status": status, "elapsedMs": round(elapsed, 2)})
            probe_status, probe_elapsed = timed_login(client, "qa_user", "SecurePass123!")
    finally:
        stop_server(server, thread)

    first_protected = next((a["attempt"] for a in attempts if a["status"] in {423, 429}), None)
    return {
        "attempts": attempts,
        "correctPasswordProbe": {"status": probe_status, "elapsedMs": round(probe_elapsed, 2)},
        "firstProtectedAttempt": first_protected,
    }


def main() -> None:
    payload = {
        "schemaVersion": 1,
        "artifactType": "backend-timing-measurements",
        "target": "embedded-mock",
        "note": "One-time captured measurements. Regenerate charts with generate_timing_charts.py; do not re-measure for byte verification.",
        "enumeration": {
            "secure": measure_enumeration("secure"),
            "vulnerable": measure_enumeration("vulnerable"),
        },
        "throttling": {
            "secure": measure_throttling("secure"),
            "vulnerable": measure_throttling("vulnerable"),
        },
    }
    import sys

    from evidence_output import compare_with_canonical, resolve_evidence_dir

    out_dir = resolve_evidence_dir("--write-canonical" in sys.argv)
    evidence_path = out_dir / "backend-timing-data.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    secure = payload["enumeration"]["secure"]
    vuln = payload["enumeration"]["vulnerable"]
    print(f"secure enumeration medians: existing {secure['medianExistingMs']} ms / unknown {secure['medianUnknownMs']} ms")
    print(f"vulnerable enumeration medians: existing {vuln['medianExistingMs']} ms / unknown {vuln['medianUnknownMs']} ms")
    print(f"secure throttling first protection at attempt {payload['throttling']['secure']['firstProtectedAttempt']}")
    print(f"secure correct-password probe after lockout: {payload['throttling']['secure']['correctPasswordProbe']['status']}")
    print(f"vulnerable correct-password probe after 15 failures: {payload['throttling']['vulnerable']['correctPasswordProbe']['status']}")
    compare_with_canonical(out_dir, ["backend-timing-data.json"])


if __name__ == "__main__":
    main()
