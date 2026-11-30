"""Expiry-focused JWT lab for the JWT Token Expiration Test Cases resource.

The app is intentionally small: one issuer, one protected profile endpoint,
single-use refresh tokens, replay detection, a short race window for concurrent
refreshes, and a five-second retirement grace for the previous access token.
It uses HS256 only to keep the local fixture easy to run; algorithm confusion
attacks are covered by the separate JWT authentication lab.
"""

import threading
import time
import uuid

import jwt
from flask import Flask, jsonify, request

app = Flask(__name__)

ACCESS_TTL = 900
REFRESH_TTL = 3600
CLOCK_SKEW_LEEWAY = 30
ROTATION_GRACE_SECONDS = 5
REUSE_RACE_WINDOW_SECONDS = 0.5
ISSUER = "jwt-expiration-lab"
AUDIENCE = "jwt-expiration-lab-api"
SECRET_KEY = "local-test-secret-not-for-production"

USERS = {"qa_user": {"password": "Str0ngP@ss!", "role": "user"}}
REFRESH_STORE = {}
CONSUMED_REFRESH = {}
REVOKED_JTIS = set()
RETIRED_ACCESS = {}
LOCK = threading.Lock()


def mint_access(username, exp_offset=ACCESS_TTL, nbf_offset=0, family=None):
    """Mint a signed access token with controllable time claims."""
    issued = int(time.time())
    family = family or uuid.uuid4().hex
    payload = {
        "sub": username,
        "role": USERS.get(username, {"role": "user"})["role"],
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": issued,
        "nbf": issued + nbf_offset,
        "exp": issued + exp_offset,
        "jti": uuid.uuid4().hex,
        "family": family,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def issue_tokens(username, family=None):
    """Issue an access token plus a refresh token in the same family."""
    family = family or uuid.uuid4().hex
    access = mint_access(username, family=family)
    refresh = f"rft_{uuid.uuid4().hex}"
    REFRESH_STORE[refresh] = {
        "username": username,
        "family": family,
        "expires_at": time.time() + REFRESH_TTL,
    }
    return access, refresh, family


def decode_access(token, ignore_exp=False):
    """Decode with the algorithm, issuer and audience pinned by the server."""
    options = {"verify_exp": not ignore_exp, "verify_nbf": not ignore_exp}
    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=["HS256"],
        issuer=ISSUER,
        audience=AUDIENCE,
        leeway=CLOCK_SKEW_LEEWAY,
        options=options,
    )


def error(code, status=401):
    return jsonify({"error": code}), status


def verified_claims():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None, error("missing_bearer_token")
    token = header.removeprefix("Bearer ")
    try:
        claims = decode_access(token)
    except jwt.ExpiredSignatureError:
        return None, error("token_expired")
    except jwt.ImmatureSignatureError:
        return None, error("token_not_yet_valid")
    except jwt.InvalidTokenError:
        return None, error("invalid_token")

    jti = claims.get("jti")
    if jti in REVOKED_JTIS:
        return None, error("token_revoked")
    retired_at = RETIRED_ACCESS.get(jti)
    if retired_at is not None and time.time() > retired_at + ROTATION_GRACE_SECONDS:
        return None, error("token_retired")
    return claims, None


def revoke_family(family):
    for token, record in list(REFRESH_STORE.items()):
        if record["family"] == family:
            REFRESH_STORE.pop(token)


def retire_access(token):
    """Retire the previous access token after refresh, keeping a short grace."""
    if not token:
        return
    try:
        claims = decode_access(token, ignore_exp=True)
    except jwt.InvalidTokenError:
        return
    RETIRED_ACCESS[claims["jti"]] = time.time()


@app.post("/oauth/token")
def token():
    body = request.get_json(silent=True) or {}
    user = USERS.get(body.get("username", ""))
    if not user or user["password"] != body.get("password"):
        return error("invalid_credentials")
    access, refresh, family = issue_tokens(body["username"])
    return jsonify(
        {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "Bearer",
            "expires_in": ACCESS_TTL,
            "family": family,
        }
    )


@app.post("/oauth/refresh")
def refresh():
    body = request.get_json(silent=True) or {}
    old = body.get("refresh_token", "")

    with LOCK:
        consumed = CONSUMED_REFRESH.get(old)
        if consumed:
            family, consumed_at = consumed
            if time.time() - consumed_at < REUSE_RACE_WINDOW_SECONDS:
                return error("refresh_in_progress")
            revoke_family(family)
            return error("refresh_token_reused")

        record = REFRESH_STORE.get(old)
        if not record:
            return error("invalid_refresh_token")
        if record["expires_at"] <= time.time():
            return error("refresh_token_expired")

        REFRESH_STORE.pop(old)
        CONSUMED_REFRESH[old] = (record["family"], time.time())
        access, new_refresh, family = issue_tokens(record["username"], record["family"])
        retire_access(body.get("access_token", ""))

    return jsonify(
        {
            "access_token": access,
            "refresh_token": new_refresh,
            "token_type": "Bearer",
            "expires_in": ACCESS_TTL,
            "family": family,
        }
    )


@app.post("/logout")
def logout():
    claims, failure = verified_claims()
    if failure:
        return failure
    with LOCK:
        REVOKED_JTIS.add(claims["jti"])
        revoke_family(claims["family"])
    return jsonify({"status": "logged_out"})


@app.get("/api/profile")
def profile():
    claims, failure = verified_claims()
    if failure:
        return failure
    return jsonify({"sub": claims["sub"], "role": claims["role"]})


@app.get("/api/slow-report")
def slow_report():
    claims, failure = verified_claims()
    if failure:
        return failure
    time.sleep(2.5)
    return jsonify({"sub": claims["sub"], "report": "complete"})


if __name__ == "__main__":
    app.run(debug=False, port=5000)
