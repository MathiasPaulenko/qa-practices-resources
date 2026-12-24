"""Password policy and reuse checks during reset completion."""

from __future__ import annotations

import httpx

from conftest import (
    NEW_PASSWORD,
    OLD_PASSWORD,
    SECOND_PASSWORD,
    VALID_EMAIL,
    confirm_reset,
    issue_token,
    login,
    record_evidence,
)


def test_weak_password_is_rejected_without_consuming_the_token(client: httpx.Client) -> None:
    token = issue_token(client, VALID_EMAIL)
    weak = confirm_reset(client, token, "weak", email=VALID_EMAIL)
    corrected = confirm_reset(client, token, NEW_PASSWORD, email=VALID_EMAIL)

    assert weak.status_code == 400
    assert weak.json()["error"] == "password_policy"
    assert {"length", "uppercase", "number", "symbol"}.issubset(set(weak.json()["rules"]))
    assert corrected.status_code == 200

    record_evidence(
        "test_weak_password_is_rejected_without_consuming_the_token",
        "a policy failure is atomic: the password is unchanged and the token remains usable",
        f"weak attempt {weak.status_code} password_policy; corrected submit {corrected.status_code}",
    )


def test_current_and_recent_passwords_are_rejected(client: httpx.Client) -> None:
    first_token = issue_token(client, VALID_EMAIL)
    reused_current = confirm_reset(client, first_token, OLD_PASSWORD, email=VALID_EMAIL)

    assert reused_current.status_code == 400
    assert reused_current.json()["error"] == "password_reuse"

    first_reset = confirm_reset(client, first_token, NEW_PASSWORD, email=VALID_EMAIL)
    assert first_reset.status_code == 200
    assert login(client, VALID_EMAIL, NEW_PASSWORD).status_code == 200

    second_token = issue_token(client, VALID_EMAIL)
    reused_recent = confirm_reset(client, second_token, OLD_PASSWORD, email=VALID_EMAIL)
    rotated = confirm_reset(client, second_token, SECOND_PASSWORD, email=VALID_EMAIL)

    assert reused_recent.status_code == 400
    assert reused_recent.json()["error"] == "password_reuse"
    assert rotated.status_code == 200

    record_evidence(
        "test_current_and_recent_passwords_are_rejected",
        "the reset flow rejects the current password and passwords inside the recent-history window",
        "current password 400 password_reuse; previous password after rotation 400; fresh password 200",
    )
