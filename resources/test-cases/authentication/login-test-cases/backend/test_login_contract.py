"""Executable backend contract checks for the login test-case matrix.

The defaults run against the embedded mock server. Point LOGIN_BASE_URL at a
staging environment and adjust the field/path variables when the app uses
other names.
"""

from __future__ import annotations

import os
import statistics
import threading
import time
from collections.abc import Iterator

import httpx
import pytest
from conftest import record_evidence
from mock_auth_server import make_server

LOGIN_BASE_URL = os.environ.get("LOGIN_BASE_URL")
LOGIN_PATH = os.environ.get("LOGIN_PATH", "/login")
PROTECTED_PATH = os.environ.get("PROTECTED_PATH", "/protected")
USERNAME_FIELD = os.environ.get("LOGIN_USERNAME_FIELD", "username")
PASSWORD_FIELD = os.environ.get("LOGIN_PASSWORD_FIELD", "password")
RETURN_TO_FIELD = os.environ.get("LOGIN_RETURN_TO_FIELD", "returnTo")
SESSION_COOKIE = os.environ.get("LOGIN_SESSION_COOKIE", "session_id")
VALID_USERNAME = os.environ.get("LOGIN_VALID_USERNAME", "qa_user")
VALID_PASSWORD = os.environ.get("LOGIN_VALID_PASSWORD", "SecurePass123!")
WRONG_PASSWORD = os.environ.get("LOGIN_WRONG_PASSWORD", "wrong-password")
UNKNOWN_USERNAME = os.environ.get("LOGIN_UNKNOWN_USERNAME", "missing_user")
TIMING_BUDGET_MS = float(os.environ.get("LOGIN_TIMING_BUDGET_MS", "25"))
TIMING_SAMPLES = int(os.environ.get("LOGIN_TIMING_SAMPLES", "8"))


@pytest.fixture()
def auth_base_url() -> Iterator[str]:
    if LOGIN_BASE_URL:
        yield LOGIN_BASE_URL.rstrip("/")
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


def login_payload(username: str, password: str, return_to: str | None = None) -> dict[str, str]:
    payload = {USERNAME_FIELD: username, PASSWORD_FIELD: password}
    if return_to is not None:
        payload[RETURN_TO_FIELD] = return_to
    return payload


def post_login(client: httpx.Client, username: str, password: str, return_to: str | None = None) -> httpx.Response:
    return client.post(LOGIN_PATH, json=login_payload(username, password, return_to))


def timed_login(client: httpx.Client, username: str, password: str) -> tuple[httpx.Response, float]:
    started = time.perf_counter()
    response = post_login(client, username, password)
    elapsed_ms = (time.perf_counter() - started) * 1000
    return response, elapsed_ms


def test_unknown_user_and_wrong_password_do_not_enumerate_accounts(auth_base_url: str) -> None:
    with httpx.Client(base_url=auth_base_url, timeout=5) as client:
        existing_user: list[tuple[httpx.Response, float]] = []
        unknown_user: list[tuple[httpx.Response, float]] = []
        for _ in range(TIMING_SAMPLES):
            existing_user.append(timed_login(client, VALID_USERNAME, WRONG_PASSWORD))
            unknown_user.append(timed_login(client, UNKNOWN_USERNAME, WRONG_PASSWORD))

    existing_statuses = {response.status_code for response, _ in existing_user}
    unknown_statuses = {response.status_code for response, _ in unknown_user}
    existing_bodies = {response.text for response, _ in existing_user}
    unknown_bodies = {response.text for response, _ in unknown_user}

    assert existing_statuses == unknown_statuses
    assert existing_bodies == unknown_bodies

    existing_median = statistics.median(elapsed for _, elapsed in existing_user)
    unknown_median = statistics.median(elapsed for _, elapsed in unknown_user)
    assert abs(existing_median - unknown_median) <= TIMING_BUDGET_MS

    record_evidence(
        "test_unknown_user_and_wrong_password_do_not_enumerate_accounts",
        "unknown user and wrong password expose the same external response",
        f"status/body identical; median timing delta within the {TIMING_BUDGET_MS:g} ms budget",
    )


def test_throttling_engages_before_the_nist_outer_limit(auth_base_url: str) -> None:
    first_protected_attempt: int | None = None

    with httpx.Client(base_url=auth_base_url, timeout=5) as client:
        for attempt in range(1, 26):
            response = post_login(client, VALID_USERNAME, WRONG_PASSWORD)
            body = response.text.lower()
            if response.status_code in {423, 429} or "throttl" in body or "locked" in body:
                first_protected_attempt = attempt
                break

        assert first_protected_attempt is not None
        assert first_protected_attempt <= 20

        correct_password_response = post_login(client, VALID_USERNAME, VALID_PASSWORD)
        assert correct_password_response.status_code in {423, 429}

    record_evidence(
        "test_throttling_engages_before_the_nist_outer_limit",
        "throttling starts well before 100 consecutive failures and also blocks the correct password",
        f"first protection at attempt {first_protected_attempt}; correct password blocked afterwards",
    )


def test_login_rotates_the_session_identifier_and_rejects_the_old_one(auth_base_url: str) -> None:
    with httpx.Client(base_url=auth_base_url, timeout=5) as client:
        client.get(LOGIN_PATH)
        old_session_id = client.cookies.get(SESSION_COOKIE)
        response = post_login(client, VALID_USERNAME, VALID_PASSWORD)
        new_session_id = client.cookies.get(SESSION_COOKIE)

        assert response.status_code == 200
        assert old_session_id
        assert new_session_id
        assert new_session_id != old_session_id

        old_session_client = httpx.Client(
            base_url=auth_base_url,
            timeout=5,
            cookies={SESSION_COOKIE: old_session_id},
        )
        try:
            old_session_response = old_session_client.get(PROTECTED_PATH)
        finally:
            old_session_client.close()

        new_session_response = client.get(PROTECTED_PATH)

    assert old_session_response.status_code in {401, 403}
    assert new_session_response.status_code == 200

    record_evidence(
        "test_login_rotates_the_session_identifier_and_rejects_the_old_one",
        "login rotates the session identifier and invalidates the pre-login artifact",
        "identifier changed after login; old artifact rejected; new artifact accepted",
    )


def test_external_return_to_is_not_honored_after_login(auth_base_url: str) -> None:
    evil_target = "https://evil.invalid"

    with httpx.Client(base_url=auth_base_url, timeout=5) as client:
        response = post_login(client, VALID_USERNAME, VALID_PASSWORD, return_to=evil_target)

    location = response.headers.get("location", "")
    try:
        body_json = response.json()
    except ValueError:
        body_json = {}
    body_target = str(body_json.get("redirect_to", "")) if isinstance(body_json, dict) else ""

    assert evil_target not in location
    assert evil_target not in body_target
    if response.status_code < 400:
        assert body_target.startswith("/") or location.startswith("/")

    record_evidence(
        "test_external_return_to_is_not_honored_after_login",
        "an external post-login target is rejected or replaced with a safe default",
        f"status {response.status_code}; no external target in redirect evidence",
    )
