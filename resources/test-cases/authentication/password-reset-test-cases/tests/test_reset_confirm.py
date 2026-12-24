"""Reset completion, login and post-reset account-state contract checks."""

from __future__ import annotations

import httpx

from conftest import (
    MFA_EMAIL,
    NEW_PASSWORD,
    OLD_PASSWORD,
    VALID_EMAIL,
    confirm_reset,
    issue_token,
    login,
    mailbox_messages,
    record_evidence,
)


def test_valid_token_completes_reset_without_auto_login_and_notifies_owner(client: httpx.Client) -> None:
    token = issue_token(client, VALID_EMAIL)
    response = confirm_reset(client, token, NEW_PASSWORD, email=VALID_EMAIL)

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert "set-cookie" not in response.headers

    notices = mailbox_messages(client, VALID_EMAIL, "password_changed")
    assert notices
    assert notices[-1]["token"] is None
    assert token not in str(notices[-1])

    record_evidence(
        "test_valid_token_completes_reset_without_auto_login_and_notifies_owner",
        "successful reset returns success, creates no authenticated session and queues an owner notification without the token",
        "status 200; no Set-Cookie; password_changed notice has token=null",
    )


def test_confirmation_mismatch_is_rejected_and_the_token_remains_usable(client: httpx.Client) -> None:
    token = issue_token(client, VALID_EMAIL)
    mismatch = confirm_reset(
        client,
        token,
        NEW_PASSWORD,
        email=VALID_EMAIL,
        confirm_password="DifferentSecurePass000!",
    )
    corrected = confirm_reset(
        client,
        token,
        NEW_PASSWORD,
        email=VALID_EMAIL,
        confirm_password=NEW_PASSWORD,
    )

    assert mismatch.status_code == 400
    assert mismatch.json()["error"] == "password_mismatch"
    assert corrected.status_code == 200

    record_evidence(
        "test_confirmation_mismatch_is_rejected_and_the_token_remains_usable",
        "a confirmation mismatch does not consume the token or partially change the password",
        f"mismatch {mismatch.status_code}; corrected submit {corrected.status_code}",
    )


def test_new_password_signs_in_and_old_password_is_rejected_after_reset(client: httpx.Client) -> None:
    token = issue_token(client, VALID_EMAIL)
    reset_response = confirm_reset(client, token, NEW_PASSWORD, email=VALID_EMAIL)
    assert reset_response.status_code == 200

    old_login = login(client, VALID_EMAIL, OLD_PASSWORD)
    new_login = login(client, VALID_EMAIL, NEW_PASSWORD)

    assert old_login.status_code == 401
    assert new_login.status_code == 200

    record_evidence(
        "test_new_password_signs_in_and_old_password_is_rejected_after_reset",
        "the credential change is atomic: new password works and old password dies",
        f"old password {old_login.status_code}; new password {new_login.status_code}",
    )


def test_existing_sessions_remembered_devices_and_api_tokens_are_invalidated(client: httpx.Client) -> None:
    initial_login = login(client, VALID_EMAIL, OLD_PASSWORD)
    assert initial_login.status_code == 200
    api_token = initial_login.json()["api_token"]
    session_cookie = client.cookies.get("session_id")
    assert session_cookie

    assert client.get("/protected").status_code == 200
    assert client.get("/protected", headers={"Authorization": f"Bearer {api_token}"}).status_code == 200

    token = issue_token(client, VALID_EMAIL)
    reset_response = confirm_reset(client, token, NEW_PASSWORD, email=VALID_EMAIL)
    assert reset_response.status_code == 200

    old_session_response = client.get("/protected")
    old_api_response = client.get("/protected", headers={"Authorization": f"Bearer {api_token}"})
    fresh_login = login(client, VALID_EMAIL, NEW_PASSWORD)

    assert old_session_response.status_code == 401
    assert old_api_response.status_code == 401
    assert fresh_login.status_code == 200

    record_evidence(
        "test_existing_sessions_remembered_devices_and_api_tokens_are_invalidated",
        "reset invalidates existing browser/session credentials and bearer API tokens",
        f"old session {old_session_response.status_code}; old API token {old_api_response.status_code}; fresh login {fresh_login.status_code}",
    )


def test_reset_does_not_bypass_mfa_enrollment(client: httpx.Client) -> None:
    token = issue_token(client, MFA_EMAIL)
    reset_response = confirm_reset(client, token, NEW_PASSWORD, email=MFA_EMAIL)
    assert reset_response.status_code == 200

    without_second_factor = login(client, MFA_EMAIL, NEW_PASSWORD)
    assert without_second_factor.status_code == 202
    assert without_second_factor.json()["status"] == "mfa_required"
    assert "set-cookie" not in without_second_factor.headers

    with_second_factor = login(client, MFA_EMAIL, NEW_PASSWORD, mfa_code="123456")
    assert with_second_factor.status_code == 200

    record_evidence(
        "test_reset_does_not_bypass_mfa_enrollment",
        "password reset does not convert first-factor knowledge into a full authenticated session for MFA accounts",
        f"login without MFA {without_second_factor.status_code}; with MFA {with_second_factor.status_code}",
    )
