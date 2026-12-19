"""Evidence collection for the login backend contract tests."""

from __future__ import annotations

import json
import os
from pathlib import Path

RESULTS: list[dict[str, str]] = []


def record_evidence(test_name: str, oracle: str, observed: str) -> None:
    RESULTS.append({"test": test_name, "oracle": oracle, "observed": observed, "result": "pass"})


def pytest_sessionfinish(session, exitstatus):  # noqa: ANN001, ANN201 - pytest hook signature
    if os.environ.get("LOGIN_BASE_URL") and os.environ.get("WRITE_BACKEND_EVIDENCE") != "1":
        return

    evidence_path = Path(__file__).resolve().parents[1] / "evidence" / "backend-evidence.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schemaVersion": 1,
        "target": os.environ.get("LOGIN_BASE_URL", "embedded-mock"),
        "mockMode": os.environ.get("AUTH_MOCK_MODE", "secure"),
        "results": RESULTS,
    }
    evidence_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
