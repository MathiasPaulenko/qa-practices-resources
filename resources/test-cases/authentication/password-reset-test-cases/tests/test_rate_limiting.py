"""Rate-limit checks for reset requests."""

from __future__ import annotations

import httpx

from conftest import VALID_EMAIL, record_evidence, request_reset


def test_reset_request_rate_limit_engages_on_the_sixth_attempt(client: httpx.Client) -> None:
    statuses = []
    for _ in range(6):
        response = request_reset(client, VALID_EMAIL, bypass_rate_limit=False)
        statuses.append(response.status_code)

    assert statuses[:5] == [200] * 5
    assert statuses[5] == 429
    assert "retry_after" in response.json() or "retryAfter" in response.json()

    record_evidence(
        "test_reset_request_rate_limit_engages_on_the_sixth_attempt",
        "the sixth reset request for the same account inside one minute is throttled",
        f"status sequence {statuses}",
    )
