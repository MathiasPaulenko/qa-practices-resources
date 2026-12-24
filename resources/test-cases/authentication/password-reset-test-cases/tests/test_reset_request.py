"""Reset request, enumeration, delivery and host-header contract checks."""

from __future__ import annotations

import statistics
import time

import httpx

from conftest import (
    MAILFAIL_EMAIL,
    SSO_EMAIL,
    UNKNOWN_EMAIL,
    VALID_EMAIL,
    audit_events,
    issue_token,
    latest_reset_message,
    mailbox_messages,
    record_evidence,
    request_reset,
)

TIMING_SAMPLES = 20
TIMING_BUDGET_MS = 25.0


def timed_request(client: httpx.Client, email: str) -> tuple[httpx.Response, float]:
    started = time.perf_counter()
    response = request_reset(client, email)
    elapsed_ms = (time.perf_counter() - started) * 1000
    return response, elapsed_ms


def test_registered_and_unknown_email_do_not_enumerate_by_body_status_or_timing(client: httpx.Client) -> None:
    registered: list[tuple[httpx.Response, float]] = []
    unknown: list[tuple[httpx.Response, float]] = []
    for _ in range(TIMING_SAMPLES):
        registered.append(timed_request(client, VALID_EMAIL))
        unknown.append(timed_request(client, UNKNOWN_EMAIL))

    assert {response.status_code for response, _ in registered} == {response.status_code for response, _ in unknown}
    assert {response.text for response, _ in registered} == {response.text for response, _ in unknown}

    registered_median = statistics.median(elapsed for _, elapsed in registered)
    unknown_median = statistics.median(elapsed for _, elapsed in unknown)
    delta = abs(registered_median - unknown_median)
    assert delta <= TIMING_BUDGET_MS

    record_evidence(
        "test_registered_and_unknown_email_do_not_enumerate_by_body_status_or_timing",
        "registered and unknown reset requests expose the same status/body and bounded timing",
        f"{TIMING_SAMPLES} paired samples; median delta {delta:.2f} ms within the {TIMING_BUDGET_MS:g} ms budget",
    )


def test_invalid_email_format_is_rejected_before_a_token_is_created(client: httpx.Client) -> None:
    response = request_reset(client, "not-an-email")

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_email"
    assert mailbox_messages(client, "not-an-email") == []

    record_evidence(
        "test_invalid_email_format_is_rejected_before_a_token_is_created",
        "malformed email input is rejected with HTTP 400 before token creation",
        f"status {response.status_code}, error invalid_email, no mailbox row",
    )


def test_hostile_host_headers_cannot_poison_the_reset_link(client: httpx.Client) -> None:
    hostile = "attacker-controlled.invalid"
    response = request_reset(
        client,
        VALID_EMAIL,
        headers={"Host": hostile, "X-Forwarded-Host": hostile},
    )
    assert response.status_code == 200

    message = latest_reset_message(client, VALID_EMAIL)
    link = str(message["link"])
    assert hostile not in link
    assert link.startswith("https://auth.qapractices.test/reset?token=")

    record_evidence(
        "test_hostile_host_headers_cannot_poison_the_reset_link",
        "Host and X-Forwarded-Host cannot influence the reset-link origin",
        f"hostile host {hostile}; generated link uses the canonical auth origin",
    )


def test_reset_email_states_expiry_and_does_not_include_the_password(client: httpx.Client) -> None:
    token = issue_token(client, VALID_EMAIL)
    message = latest_reset_message(client, VALID_EMAIL)
    body = str(message["body"])

    assert token in str(message["link"])
    assert "15 minutes" in body
    assert message["expiresInSeconds"] == 900
    assert "OldPass123!" not in body
    assert message["subject"] == "Reset your password"

    record_evidence(
        "test_reset_email_states_expiry_and_does_not_include_the_password",
        "the reset email carries a canonical expiring link and never echoes the password",
        "link canonical; body states 15 minutes; password absent",
    )


def test_external_return_to_is_not_reflected_into_the_reset_link(client: httpx.Client) -> None:
    evil_target = "https://evil.invalid/account-takeover"
    response = client.post(
        "/auth/reset-request",
        json={"email": VALID_EMAIL, "returnTo": evil_target},
        headers={"X-Test-Bypass-RateLimit": "true"},
    )
    assert response.status_code == 200

    link = str(latest_reset_message(client, VALID_EMAIL)["link"])
    assert evil_target not in link
    assert "next=" not in link
    assert link.startswith("https://auth.qapractices.test/reset?token=")

    record_evidence(
        "test_external_return_to_is_not_reflected_into_the_reset_link",
        "an attacker-controlled returnTo/next parameter is not reflected into the reset link",
        "canonical link has no next parameter and no external target",
    )


def test_email_provider_failure_keeps_the_response_generic_and_schedules_retry(client: httpx.Client) -> None:
    response = request_reset(client, MAILFAIL_EMAIL)

    assert response.status_code == 200
    assert response.json()["message"] == "If an account exists, a reset link has been sent."
    assert mailbox_messages(client, MAILFAIL_EMAIL, "password_reset") == []
    failure_events = [event for event in audit_events(client) if event["event"] == "reset_email_failed"]
    assert failure_events
    assert failure_events[-1]["retryScheduled"] is True

    record_evidence(
        "test_email_provider_failure_keeps_the_response_generic_and_schedules_retry",
        "provider failure does not change the user-facing response and is retryable/audited",
        "generic HTTP 200; no reset email queued; retryScheduled=true in audit",
    )


def test_sso_only_account_does_not_create_a_local_password_reset_token(client: httpx.Client) -> None:
    response = request_reset(client, SSO_EMAIL)

    assert response.status_code == 200
    assert mailbox_messages(client, SSO_EMAIL, "password_reset") == []
    sso_events = [event for event in audit_events(client) if event["event"] == "reset_request_sso_redirect"]
    assert sso_events
    assert sso_events[-1]["policy"] == "sso_only"

    record_evidence(
        "test_sso_only_account_does_not_create_a_local_password_reset_token",
        "an SSO-only account is routed by policy instead of creating a parallel local password",
        "generic HTTP 200; no reset token/email; sso_only policy event present",
    )
