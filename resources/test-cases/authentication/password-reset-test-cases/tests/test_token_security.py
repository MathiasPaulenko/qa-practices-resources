"""Token lifecycle, binding, replay and guessing-resistance checks."""

from __future__ import annotations

import httpx

from conftest import (
    MFA_EMAIL,
    NEW_PASSWORD,
    SECOND_PASSWORD,
    VALID_EMAIL,
    confirm_reset,
    issue_token,
    record_evidence,
)


def test_valid_token_is_single_use_and_replay_is_rejected(client: httpx.Client) -> None:
    token = issue_token(client, VALID_EMAIL)
    first = confirm_reset(client, token, NEW_PASSWORD)
    replay = confirm_reset(client, token, SECOND_PASSWORD)

    assert first.status_code == 200
    assert replay.status_code == 400
    assert replay.json()["error"] == "invalid_token"

    record_evidence(
        "test_valid_token_is_single_use_and_replay_is_rejected",
        "a valid reset token is consumed on success and cannot be replayed",
        f"first use {first.status_code}; replay {replay.status_code} invalid_token",
    )


def test_newer_reset_request_supersedes_the_older_token(client: httpx.Client) -> None:
    older = issue_token(client, VALID_EMAIL)
    newer = issue_token(client, VALID_EMAIL)

    assert older != newer
    older_response = confirm_reset(client, older, NEW_PASSWORD)
    newer_response = confirm_reset(client, newer, NEW_PASSWORD)

    assert older_response.status_code == 400
    assert newer_response.status_code == 200

    record_evidence(
        "test_newer_reset_request_supersedes_the_older_token",
        "only the newest mailbox token remains valid after a repeated request",
        f"older {older_response.status_code}; newest {newer_response.status_code}; tokens differ",
    )


def test_tampered_or_cross_account_tokens_are_rejected_uniformly(client: httpx.Client) -> None:
    token = issue_token(client, VALID_EMAIL)
    tampered = token[:-1] + ("0" if token[-1] != "0" else "1")

    tampered_response = confirm_reset(client, tampered, NEW_PASSWORD, email=VALID_EMAIL)
    cross_account_response = confirm_reset(client, token, NEW_PASSWORD, email=MFA_EMAIL)
    correct_response = confirm_reset(client, token, NEW_PASSWORD, email=VALID_EMAIL)

    assert tampered_response.status_code == 400
    assert cross_account_response.status_code == 400
    assert tampered_response.json() == cross_account_response.json() == {"error": "invalid_token"}
    assert correct_response.status_code == 200

    record_evidence(
        "test_tampered_or_cross_account_tokens_are_rejected_uniformly",
        "tampered and cross-account token use is rejected with the same oracle",
        "tampered 400; cross-account 400; correct token/account 200",
    )


def test_token_guessing_is_throttled_before_online_bruteforce_is_useful(client: httpx.Client) -> None:
    statuses = []
    for index in range(11):
        response = confirm_reset(client, f"guess-{index:064x}", NEW_PASSWORD)
        statuses.append(response.status_code)

    assert statuses[:10] == [400] * 10
    assert statuses[10] == 429

    record_evidence(
        "test_token_guessing_is_throttled_before_online_bruteforce_is_useful",
        "repeated invalid token guesses produce 429 before a brute-force script can continue",
        f"first ten guesses 400; eleventh {statuses[10]}",
    )


def test_reset_page_has_a_referrer_policy_that_protects_the_token(client: httpx.Client) -> None:
    token = issue_token(client, VALID_EMAIL)
    response = client.get("/reset", params={"token": token})

    assert response.status_code == 200
    assert response.headers.get("referrer-policy") in {"no-referrer", "same-origin", "strict-origin"}

    record_evidence(
        "test_reset_page_has_a_referrer_policy_that_protects_the_token",
        "the reset page sends a Referrer-Policy that prevents full-token leakage to third-party subresources",
        f"Referrer-Policy {response.headers.get('referrer-policy')}",
    )


def test_reset_link_is_not_bound_to_the_requesting_browser_session(reset_base_url: str) -> None:
    with httpx.Client(base_url=reset_base_url, timeout=5) as requesting_client:
        token = issue_token(requesting_client, VALID_EMAIL)

    with httpx.Client(base_url=reset_base_url, timeout=5) as opening_client:
        response = confirm_reset(opening_client, token, NEW_PASSWORD, email=VALID_EMAIL)

    assert response.status_code == 200

    record_evidence(
        "test_reset_link_is_not_bound_to_the_requesting_browser_session",
        "the token can be opened from another device or browser session",
        f"cross-client confirm status {response.status_code}",
    )


def test_tokens_are_opaque_high_entropy_and_unique(client: httpx.Client) -> None:
    first = issue_token(client, VALID_EMAIL)
    second = issue_token(client, VALID_EMAIL)

    assert first != second
    for token in (first, second):
        assert len(token) == 64
        int(token, 16)

    record_evidence(
        "test_tokens_are_opaque_high_entropy_and_unique",
        "tokens are unique opaque 256-bit hex values rather than sequential ids",
        "two consecutive tokens differ; both are 64 hex characters",
    )
