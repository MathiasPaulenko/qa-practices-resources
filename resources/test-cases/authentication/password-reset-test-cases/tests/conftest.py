"""Shared fixtures and evidence collection for the reset contract tests."""

from __future__ import annotations

import json
import os
import threading
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from mock_reset_server import make_server

RESULTS: list[dict[str, str]] = []

RESET_BASE_URL = os.environ.get("RESET_BASE_URL")
VALID_EMAIL = os.environ.get("RESET_VALID_EMAIL", "qa-tester@qapractices.test")
UNKNOWN_EMAIL = os.environ.get("RESET_UNKNOWN_EMAIL", "unknown@qapractices.test")
MFA_EMAIL = os.environ.get("RESET_MFA_EMAIL", "mfa-user@qapractices.test")
SSO_EMAIL = os.environ.get("RESET_SSO_EMAIL", "sso-user@qapractices.test")
MAILFAIL_EMAIL = os.environ.get("RESET_MAILFAIL_EMAIL", "mailfail@qapractices.test")
OLD_PASSWORD = os.environ.get("RESET_OLD_PASSWORD", "OldPass123!")
NEW_PASSWORD = os.environ.get("RESET_NEW_PASSWORD", "NewSecurePass456@")
SECOND_PASSWORD = os.environ.get("RESET_SECOND_PASSWORD", "SecondSecurePass789#")


def record_evidence(test_name: str, oracle: str, observed: str) -> None:
    RESULTS.append({"test": test_name, "oracle": oracle, "observed": observed, "result": "pass"})


@pytest.fixture()
def reset_base_url() -> Iterator[str]:
    if RESET_BASE_URL:
        yield RESET_BASE_URL.rstrip("/")
        return

    server = make_server(mode=os.environ.get("AUTH_MOCK_MODE", "secure"))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    try:
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture()
def client(reset_base_url: str) -> Iterator[httpx.Client]:
    with httpx.Client(base_url=reset_base_url, timeout=5) as instance:
        yield instance


def request_reset(
    client: httpx.Client,
    email: str,
    *,
    bypass_rate_limit: bool = True,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    request_headers = dict(headers or {})
    if bypass_rate_limit:
        request_headers["X-Test-Bypass-RateLimit"] = "true"
    return client.post("/auth/reset-request", json={"email": email}, headers=request_headers)


def confirm_reset(
    client: httpx.Client,
    token: str,
    password: str = NEW_PASSWORD,
    *,
    email: str | None = None,
    confirm_password: str | None = None,
) -> httpx.Response:
    payload: dict[str, str] = {"token": token, "newPassword": password}
    if email is not None:
        payload["email"] = email
    if confirm_password is not None:
        payload["confirmPassword"] = confirm_password
    return client.post("/auth/reset-confirm", json=payload)


def mailbox_messages(client: httpx.Client, email: str, kind: str | None = None) -> list[dict[str, object]]:
    response = client.get("/test/mailbox", params={"email": email})
    response.raise_for_status()
    messages = response.json()["messages"]
    if kind is None:
        return messages
    return [message for message in messages if message.get("kind") == kind]


def latest_reset_message(client: httpx.Client, email: str) -> dict[str, object]:
    messages = mailbox_messages(client, email, "password_reset")
    assert messages, f"no password_reset message captured for {email}"
    return messages[-1]


def issue_token(client: httpx.Client, email: str = VALID_EMAIL) -> str:
    response = request_reset(client, email)
    assert response.status_code == 200
    return str(latest_reset_message(client, email)["token"])


def audit_events(client: httpx.Client) -> list[dict[str, object]]:
    response = client.get("/test/audit")
    response.raise_for_status()
    return response.json()["events"]


def login(client: httpx.Client, email: str, password: str, mfa_code: str | None = None) -> httpx.Response:
    payload: dict[str, str] = {"email": email, "password": password}
    if mfa_code is not None:
        payload["mfaCode"] = mfa_code
    return client.post("/auth/login", json=payload)


def pytest_addoption(parser):  # noqa: ANN001, ANN201 - pytest hook signature
    parser.addoption("--write-canonical", action="store_true", default=False,
                     help="overwrite the versioned canonical evidence (maintenance operation)")


def pytest_sessionfinish(session, exitstatus):  # noqa: ANN001, ANN201 - pytest hook signature
    if RESET_BASE_URL and os.environ.get("WRITE_BACKEND_EVIDENCE") != "1":
        return

    from evidence_output import compare_with_canonical, resolve_evidence_dir

    mock_mode = os.environ.get("AUTH_MOCK_MODE", "secure")
    evidence_name = "backend-evidence-vulnerable.json" if mock_mode == "vulnerable" else "backend-evidence.json"
    out_dir = resolve_evidence_dir(session.config.getoption("--write-canonical"))
    evidence_path = out_dir / evidence_name
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schemaVersion": 1,
        "target": RESET_BASE_URL or "embedded-mock",
        "mockMode": mock_mode,
        "results": RESULTS,
    }
    evidence_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    compare_with_canonical(out_dir, [evidence_name])
