"""Evidence collection for the login backend contract tests."""

from __future__ import annotations

import json
import os
from pathlib import Path

RESULTS: list[dict[str, str]] = []


def record_evidence(test_name: str, oracle: str, observed: str) -> None:
    RESULTS.append({"test": test_name, "oracle": oracle, "observed": observed, "result": "pass"})


def pytest_addoption(parser):  # noqa: ANN001, ANN201 - pytest hook signature
    parser.addoption("--write-canonical", action="store_true", default=False,
                     help="overwrite the versioned canonical evidence (maintenance operation)")


def pytest_sessionfinish(session, exitstatus):  # noqa: ANN001, ANN201 - pytest hook signature
    if os.environ.get("LOGIN_BASE_URL") and os.environ.get("WRITE_BACKEND_EVIDENCE") != "1":
        return

    from evidence_output import compare_with_canonical, resolve_evidence_dir

    out_dir = resolve_evidence_dir(session.config.getoption("--write-canonical"))
    evidence_path = out_dir / "backend-evidence.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schemaVersion": 1,
        "target": os.environ.get("LOGIN_BASE_URL", "embedded-mock"),
        "mockMode": os.environ.get("AUTH_MOCK_MODE", "secure"),
        "results": RESULTS,
    }
    evidence_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    compare_with_canonical(out_dir, ["backend-evidence.json"])
