"""Capture the versioned measurements behind the reset evidence charts."""

from __future__ import annotations

import json
import statistics
import threading
import time
from pathlib import Path

import httpx
from mock_reset_server import make_server

EVIDENCE_DIR = Path(__file__).resolve().parents[1] / "evidence"
TIMING_PATH = EVIDENCE_DIR / "reset-timing-data.json"
HOST_PATH = EVIDENCE_DIR / "host-header-evidence.json"
SAMPLES = 20
VALID_EMAIL = "qa-tester@qapractices.test"
UNKNOWN_EMAIL = "unknown@qapractices.test"
HOSTILE_HOST = "attacker-controlled.invalid"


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


def timed_request(client: httpx.Client, email: str) -> tuple[int, float]:
    started = time.perf_counter()
    response = client.post(
        "/auth/reset-request",
        json={"email": email},
        headers={"X-Test-Bypass-RateLimit": "true"},
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    return response.status_code, elapsed_ms


def measure_enumeration(mode: str) -> dict:
    server, thread, base_url = run_server(mode)
    try:
        with httpx.Client(base_url=base_url, timeout=5) as client:
            registered: list[float] = []
            unknown: list[float] = []
            for _ in range(SAMPLES):
                _, elapsed_registered = timed_request(client, VALID_EMAIL)
                _, elapsed_unknown = timed_request(client, UNKNOWN_EMAIL)
                registered.append(round(elapsed_registered, 2))
                unknown.append(round(elapsed_unknown, 2))
    finally:
        stop_server(server, thread)

    return {
        "samplesPerGroup": SAMPLES,
        "registeredMs": registered,
        "unknownMs": unknown,
        "medianRegisteredMs": round(statistics.median(registered), 2),
        "medianUnknownMs": round(statistics.median(unknown), 2),
    }


def capture_host_header(mode: str) -> dict:
    server, thread, base_url = run_server(mode)
    try:
        with httpx.Client(base_url=base_url, timeout=5) as client:
            response = client.post(
                "/auth/reset-request",
                json={"email": VALID_EMAIL},
                headers={
                    "X-Test-Bypass-RateLimit": "true",
                    "Host": HOSTILE_HOST,
                    "X-Forwarded-Host": HOSTILE_HOST,
                },
            )
            message = None
            for _ in range(20):
                mailbox = client.get("/test/mailbox", params={"email": VALID_EMAIL}).json()["messages"]
                if mailbox:
                    message = mailbox[-1]
                    break
                time.sleep(0.025)
    finally:
        stop_server(server, thread)

    return {
        "request": {
            "method": "POST",
            "path": "/auth/reset-request",
            "host": HOSTILE_HOST,
            "xForwardedHost": HOSTILE_HOST,
            "email": VALID_EMAIL,
        },
        "responseStatus": response.status_code,
        "generatedLink": message.get("link") if message else None,
    }


def main() -> None:
    import sys

    from evidence_output import compare_with_canonical, resolve_evidence_dir

    out_dir = resolve_evidence_dir("--write-canonical" in sys.argv)
    out_dir.mkdir(parents=True, exist_ok=True)
    timing_path = out_dir / TIMING_PATH.name
    host_path = out_dir / HOST_PATH.name
    timing_payload = {
        "schemaVersion": 1,
        "artifactType": "password-reset-enumeration-timing",
        "target": "embedded-mock",
        "note": "One-time captured measurements. generate_reset_timing_chart.py rebuilds the SVG byte-identically from this file.",
        "enumeration": {
            "secure": measure_enumeration("secure"),
            "vulnerable": measure_enumeration("vulnerable"),
        },
    }
    timing_path.write_text(json.dumps(timing_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    host_payload = {
        "schemaVersion": 1,
        "artifactType": "password-reset-host-header-evidence",
        "target": "embedded-mock",
        "secure": capture_host_header("secure"),
        "vulnerable": capture_host_header("vulnerable"),
    }
    host_path.write_text(json.dumps(host_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    secure = timing_payload["enumeration"]["secure"]
    vulnerable = timing_payload["enumeration"]["vulnerable"]
    print(f"secure medians: registered {secure['medianRegisteredMs']} ms / unknown {secure['medianUnknownMs']} ms")
    print(f"vulnerable medians: registered {vulnerable['medianRegisteredMs']} ms / unknown {vulnerable['medianUnknownMs']} ms")
    print(f"secure hostile-host link: {host_payload['secure']['generatedLink']}")
    print(f"vulnerable hostile-host link: {host_payload['vulnerable']['generatedLink']}")
    compare_with_canonical(out_dir, ["reset-timing-data.json", "host-header-evidence.json"])


if __name__ == "__main__":
    main()
