"""Executable expiration suite for the local JWT lab."""

import threading
import time

import jwt
import pytest

import app as lab


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def clean_state():
    with lab.LOCK:
        lab.REFRESH_STORE.clear()
        lab.CONSUMED_REFRESH.clear()
        lab.REVOKED_JTIS.clear()
        lab.RETIRED_ACCESS.clear()
    yield
    with lab.LOCK:
        lab.REFRESH_STORE.clear()
        lab.CONSUMED_REFRESH.clear()
        lab.REVOKED_JTIS.clear()
        lab.RETIRED_ACCESS.clear()


@pytest.fixture
def client():
    lab.app.config["TESTING"] = True
    with lab.app.test_client() as test_client:
        yield test_client


@pytest.fixture
def session(client):
    response = client.post(
        "/oauth/token", json={"username": "qa_user", "password": "Str0ngP@ss!"}
    )
    assert response.status_code == 200
    data = response.get_json()
    return data["access_token"], data["refresh_token"]


def test_tc_jwt_exp_001_valid_token_accepted(client, session):
    access, _ = session
    response = client.get("/api/profile", headers=bearer(access))
    assert response.status_code == 200
    assert response.get_json()["sub"] == "qa_user"


def test_tc_jwt_exp_002_exp_inside_leeway_is_accepted(client):
    token = lab.mint_access("qa_user", exp_offset=0)
    response = client.get("/api/profile", headers=bearer(token))
    assert response.status_code == 200
    assert response.get_json()["sub"] == "qa_user"


def test_tc_jwt_exp_003_expired_beyond_leeway_returns_machine_error(client):
    token = lab.mint_access("qa_user", exp_offset=-31)
    response = client.get("/api/profile", headers=bearer(token))
    assert response.status_code == 401
    assert response.get_json() == {"error": "token_expired"}


def test_tc_jwt_exp_004_future_nbf_beyond_leeway_is_rejected(client):
    token = lab.mint_access("qa_user", nbf_offset=45)
    response = client.get("/api/profile", headers=bearer(token))
    assert response.status_code == 401
    assert response.get_json()["error"] == "token_not_yet_valid"


def test_tc_jwt_exp_005_clock_skew_leeway_is_bounded(client):
    within = lab.mint_access("qa_user", exp_offset=-10)
    beyond = lab.mint_access("qa_user", exp_offset=-45)
    assert client.get("/api/profile", headers=bearer(within)).status_code == 200
    rejected = client.get("/api/profile", headers=bearer(beyond))
    assert rejected.status_code == 401
    assert rejected.get_json()["error"] == "token_expired"


def test_tc_jwt_exp_006_refresh_rotates_access_and_refresh_tokens(client, session):
    access, refresh = session
    response = client.post(
        "/oauth/refresh", json={"refresh_token": refresh, "access_token": access}
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["access_token"] != access
    assert data["refresh_token"] != refresh


def test_tc_jwt_exp_007_concurrent_refresh_has_one_winner(client, session):
    _, refresh = session
    results = []

    def worker():
        thread_client = lab.app.test_client()
        response = thread_client.post("/oauth/refresh", json={"refresh_token": refresh})
        results.append((response.status_code, response.get_json()))

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    statuses = sorted(status for status, _ in results)
    assert statuses == [200, 401]
    loser = next(body for status, body in results if status == 401)
    assert loser["error"] == "refresh_in_progress"


def test_tc_jwt_exp_008_delayed_replay_revokes_family(client, session):
    _, refresh = session
    first = client.post("/oauth/refresh", json={"refresh_token": refresh})
    assert first.status_code == 200
    new_refresh = first.get_json()["refresh_token"]
    family, consumed_at = lab.CONSUMED_REFRESH[refresh]
    lab.CONSUMED_REFRESH[refresh] = (family, consumed_at - 2)

    replay = client.post("/oauth/refresh", json={"refresh_token": refresh})
    assert replay.status_code == 401
    assert replay.get_json()["error"] == "refresh_token_reused"
    assert client.post(
        "/oauth/refresh", json={"refresh_token": new_refresh}
    ).status_code == 401


def test_tc_jwt_exp_009_expired_refresh_is_rejected(client, session):
    _, refresh = session
    lab.REFRESH_STORE[refresh]["expires_at"] = time.time() - 1
    response = client.post("/oauth/refresh", json={"refresh_token": refresh})
    assert response.status_code == 401
    assert response.get_json()["error"] == "refresh_token_expired"


def test_tc_jwt_exp_010_logout_revokes_unexpired_access_token(client, session):
    access, _ = session
    assert client.get("/api/profile", headers=bearer(access)).status_code == 200
    assert client.post("/logout", headers=bearer(access)).status_code == 200
    response = client.get("/api/profile", headers=bearer(access))
    assert response.status_code == 401
    assert response.get_json()["error"] == "token_revoked"


def test_tc_jwt_exp_011_unknown_refresh_issues_no_tokens(client):
    response = client.post("/oauth/refresh", json={"refresh_token": "rft_missing"})
    assert response.status_code == 401
    assert response.get_json()["error"] == "invalid_refresh_token"
    assert len(lab.REFRESH_STORE) == 0


def test_tc_jwt_exp_012_expired_error_does_not_leak_profile(client):
    token = lab.mint_access("qa_user", exp_offset=-60)
    response = client.get("/api/profile", headers=bearer(token))
    assert response.status_code == 401
    assert "qa_user" not in response.get_data(as_text=True)
    assert response.get_json()["error"] == "token_expired"


def test_tc_jwt_exp_013_rotated_access_has_short_grace_then_retires(client, session):
    access, refresh = session
    response = client.post(
        "/oauth/refresh", json={"refresh_token": refresh, "access_token": access}
    )
    assert response.status_code == 200
    claims = jwt.decode(
        access,
        lab.SECRET_KEY,
        algorithms=["HS256"],
        audience=lab.AUDIENCE,
        issuer=lab.ISSUER,
    )
    assert claims["jti"] in lab.RETIRED_ACCESS
    assert client.get("/api/profile", headers=bearer(access)).status_code == 200

    lab.RETIRED_ACCESS[claims["jti"]] = time.time() - lab.ROTATION_GRACE_SECONDS - 1
    retired = client.get("/api/profile", headers=bearer(access))
    assert retired.status_code == 401
    assert retired.get_json()["error"] == "token_retired"


def test_tc_jwt_exp_014_expiry_during_request_does_not_abort_in_flight(client, monkeypatch):
    monkeypatch.setattr(lab, "CLOCK_SKEW_LEEWAY", 0)
    token = lab.mint_access("qa_user", exp_offset=2)
    response = client.get("/api/slow-report", headers=bearer(token))
    assert response.status_code == 200
    assert response.get_json()["report"] == "complete"

    later = client.get("/api/profile", headers=bearer(token))
    assert later.status_code == 401
    assert later.get_json()["error"] == "token_expired"


def test_tc_jwt_exp_015_nbf_inside_leeway_is_accepted(client):
    token = lab.mint_access("qa_user", nbf_offset=10)
    response = client.get("/api/profile", headers=bearer(token))
    assert response.status_code == 200
    assert response.get_json()["sub"] == "qa_user"

def test_tc_jwt_exp_016_lost_refresh_response_retries_fail_closed(client, session):
    _, refresh = session
    first = client.post("/oauth/refresh", json={"refresh_token": refresh})
    assert first.status_code == 200

    # The client treats the successful response as lost and retries the same token.
    retry = client.post("/oauth/refresh", json={"refresh_token": refresh})
    assert retry.status_code == 401
    assert retry.get_json()["error"] == "refresh_in_progress"

