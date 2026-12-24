"""Audit-trail checks for reset attempts and outcomes."""

from __future__ import annotations

import json

import httpx

from conftest import (
    NEW_PASSWORD,
    OLD_PASSWORD,
    VALID_EMAIL,
    audit_events,
    confirm_reset,
    issue_token,
    record_evidence,
    request_reset,
)


def test_audit_log_records_reset_lifecycle_without_raw_secrets(client: httpx.Client) -> None:
    request_reset(client, VALID_EMAIL)
    token = issue_token(client, VALID_EMAIL)
    rejected = confirm_reset(client, "0" * 64, NEW_PASSWORD)
    success = confirm_reset(client, token, NEW_PASSWORD, email=VALID_EMAIL)
    assert rejected.status_code == 400
    assert success.status_code == 200

    events = audit_events(client)
    names = [str(event["event"]) for event in events]
    for expected in (
        "reset_request",
        "reset_email_queued",
        "reset_confirm_rejected",
        "reset_confirm_success",
        "password_change_notice_queued",
    ):
        assert expected in names

    serialized = json.dumps(events, sort_keys=True)
    assert token not in serialized
    assert NEW_PASSWORD not in serialized
    assert OLD_PASSWORD not in serialized
    assert VALID_EMAIL not in serialized

    record_evidence(
        "test_audit_log_records_reset_lifecycle_without_raw_secrets",
        "request, rejection, success and notification events are auditable without raw tokens, passwords or email addresses",
        f"{len(events)} events; lifecycle complete; raw token/password/email absent",
    )


def test_invalid_token_rejection_is_logged_with_a_reason_but_no_raw_token(client: httpx.Client) -> None:
    raw_guess = "f" * 64
    response = confirm_reset(client, raw_guess, NEW_PASSWORD)

    assert response.status_code == 400
    rejections = [event for event in audit_events(client) if event["event"] == "reset_confirm_rejected"]
    assert rejections
    assert rejections[-1]["reason"] == "unknown"
    assert raw_guess not in json.dumps(rejections, sort_keys=True)

    record_evidence(
        "test_invalid_token_rejection_is_logged_with_a_reason_but_no_raw_token",
        "invalid token use is visible to defenders without storing the attacker-supplied secret material",
        f"status {response.status_code}; reason unknown; raw guess absent",
    )
