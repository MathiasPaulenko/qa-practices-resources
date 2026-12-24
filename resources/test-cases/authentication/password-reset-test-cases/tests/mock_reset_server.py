"""Deterministic password-reset fixture used by the backend contract tests."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import threading
import time
from collections import defaultdict
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

TOKEN_TTL_SECONDS = 15 * 60
REQUEST_LIMIT_PER_EMAIL = 5
GUESS_LIMIT_PER_IP = 10
CANONICAL_ORIGIN = "https://auth.qapractices.test"

INITIAL_USERS = {
    "qa-tester@qapractices.test": {
        "password": "OldPass123!",
        "mfa": False,
        "sso": False,
        "mail_fails": False,
        "version": 1,
    },
    "mfa-user@qapractices.test": {
        "password": "OldPass123!",
        "mfa": True,
        "sso": False,
        "mail_fails": False,
        "version": 1,
    },
    "sso-user@qapractices.test": {
        "password": None,
        "mfa": False,
        "sso": True,
        "mail_fails": False,
        "version": 1,
    },
    "mailfail@qapractices.test": {
        "password": "OldPass123!",
        "mfa": False,
        "sso": False,
        "mail_fails": True,
        "version": 1,
    },
}

GENERIC_RESET_MESSAGE = "If an account exists, a reset link has been sent."


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def valid_email(value: str) -> bool:
    return bool(value and "@" in value and "." in value.rsplit("@", 1)[-1] and " " not in value)


def password_policy_errors(password: str) -> list[str]:
    errors = []
    if len(password) < 12:
        errors.append("length")
    if not any(char.isupper() for char in password):
        errors.append("uppercase")
    if not any(char.islower() for char in password):
        errors.append("lowercase")
    if not any(char.isdigit() for char in password):
        errors.append("number")
    if not any(not char.isalnum() for char in password):
        errors.append("symbol")
    return errors


class ResetState:
    def __init__(self, mode: str) -> None:
        if mode not in {"secure", "vulnerable"}:
            raise ValueError("mode must be 'secure' or 'vulnerable'")
        self.mode = mode
        self.lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        with self.lock:
            self.users = deepcopy(INITIAL_USERS)
            self.password_history = {
                email: [str(user["password"])] if user["password"] else []
                for email, user in self.users.items()
            }
            self.tokens: list[dict[str, object]] = []
            self.mailbox: list[dict[str, object]] = []
            self.audit: list[dict[str, object]] = []
            self.sessions: dict[str, dict[str, object]] = {}
            self.api_tokens: dict[str, dict[str, object]] = {}
            self.request_attempts: dict[str, list[float]] = defaultdict(list)
            self.guess_attempts: dict[str, int] = defaultdict(int)
            self.counter = 0

    def next_id(self, prefix: str) -> str:
        with self.lock:
            self.counter += 1
            return f"{prefix}-{self.counter}-{secrets.token_hex(4)}"

    def add_audit(self, event: str, email: str | None = None, **extra: object) -> None:
        entry: dict[str, object] = {
            "event": event,
            "emailHash": hashlib.sha256(email.encode("utf-8")).hexdigest()[:16] if email else None,
            "at": time.time(),
        }
        entry.update(extra)
        with self.lock:
            self.audit.append(entry)

    def request_throttled(self, email: str, ip: str) -> bool:
        if self.mode == "vulnerable":
            return False
        now = time.time()
        with self.lock:
            for key in (f"email:{email}", f"ip:{ip}"):
                self.request_attempts[key] = [at for at in self.request_attempts[key] if now - at < 60]
            email_count = len(self.request_attempts[f"email:{email}"])
            ip_count = len(self.request_attempts[f"ip:{ip}"])
            if email_count >= REQUEST_LIMIT_PER_EMAIL or ip_count >= 20:
                return True
            self.request_attempts[f"email:{email}"].append(now)
            self.request_attempts[f"ip:{ip}"].append(now)
            return False

    def guesses_throttled(self, ip: str) -> bool:
        if self.mode == "vulnerable":
            return False
        with self.lock:
            return self.guess_attempts[f"ip:{ip}"] >= GUESS_LIMIT_PER_IP

    def record_bad_guess(self, ip: str) -> None:
        with self.lock:
            self.guess_attempts[f"ip:{ip}"] += 1

    def create_token(self, email: str) -> tuple[str, dict[str, object]]:
        raw_token = secrets.token_hex(32)
        now = time.time()
        record: dict[str, object] = {
            "tokenHash": hash_token(raw_token),
            "email": email,
            "issuedAt": now,
            "expiresAt": now + TOKEN_TTL_SECONDS,
            "consumed": False,
            "attempt": len(self.tokens) + 1,
        }
        with self.lock:
            self.tokens.append(record)
        return raw_token, record

    def find_token(self, raw_token: str) -> tuple[dict[str, object] | None, str]:
        token_hash = hash_token(raw_token)
        with self.lock:
            matches = [token for token in self.tokens if token["tokenHash"] == token_hash]
            if not matches:
                return None, "unknown"
            token = matches[0]
            email = str(token["email"])
            user_tokens = [item for item in self.tokens if item["email"] == email]
            newest_attempt = max(int(item["attempt"]) for item in user_tokens)
            if int(token["attempt"]) != newest_attempt:
                return token, "superseded"
            if bool(token["consumed"]):
                return token, "consumed"
            if float(token["expiresAt"]) <= time.time():
                return token, "expired"
            return token, "valid"

    def consume_token(self, token: dict[str, object]) -> None:
        with self.lock:
            token["consumed"] = True

    def change_password(self, email: str, password: str) -> None:
        with self.lock:
            user = self.users[email]
            user["password"] = password
            user["version"] = int(user["version"]) + 1
            history = self.password_history.setdefault(email, [])
            history.append(password)
            del history[:-5]
            if self.mode == "secure":
                self.sessions = {
                    key: value for key, value in self.sessions.items() if value["email"] != email
                }
                self.api_tokens = {
                    key: value for key, value in self.api_tokens.items() if value["email"] != email
                }

    def password_reused(self, email: str, password: str) -> bool:
        with self.lock:
            return password in self.password_history.get(email, [])

    def create_session(self, email: str) -> tuple[str, str]:
        session_id = self.next_id("sess")
        api_token = self.next_id("api")
        version = int(self.users[email]["version"])
        with self.lock:
            self.sessions[session_id] = {"email": email, "version": version}
            self.api_tokens[api_token] = {"email": email, "version": version}
        return session_id, api_token

    def credential_valid(self, session_id: str | None = None, api_token: str | None = None) -> bool:
        with self.lock:
            if session_id and session_id in self.sessions:
                row = self.sessions[session_id]
                if self.mode == "vulnerable":
                    return True
                return int(self.users[str(row["email"])] ["version"]) == int(row["version"])
            if api_token and api_token in self.api_tokens:
                row = self.api_tokens[api_token]
                if self.mode == "vulnerable":
                    return True
                return int(self.users[str(row["email"])] ["version"]) == int(row["version"])
            return False


class ResetMockServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], mode: str) -> None:
        self.state = ResetState(mode)
        super().__init__(server_address, ResetRequestHandler)


class ResetRequestHandler(BaseHTTPRequestHandler):
    server: ResetMockServer
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/test/mailbox":
            email = parse_qs(parsed.query).get("email", [""])[0].strip().lower()
            rows = [row for row in self.server.state.mailbox if row["email"] == email] if email else self.server.state.mailbox
            self.send_json(200, {"messages": rows})
            return
        if parsed.path == "/test/audit":
            self.send_json(200, {"events": self.server.state.audit})
            return
        if parsed.path == "/protected":
            session_id = self.cookies().get("session_id")
            authorization = self.headers.get("Authorization", "")
            api_token = authorization.removeprefix("Bearer ") if authorization.startswith("Bearer ") else None
            if self.server.state.credential_valid(session_id=session_id, api_token=api_token):
                self.send_json(200, {"status": "protected"})
            else:
                self.send_json(401, {"error": "authentication_required"})
            return
        if parsed.path == "/reset":
            body = b"""<!doctype html><html><head><title>Reset password</title></head><body><form method=\"post\"><input name=\"password\" type=\"password\" autocomplete=\"new-password\"><img src=\"https://cdn.attacker.invalid/pixel.png\" alt=\"\"></form></body></html>"""
            headers = {"Content-Type": "text/html; charset=utf-8"}
            if self.server.state.mode == "secure":
                headers["Referrer-Policy"] = "no-referrer"
            self.send_bytes(200, body, headers)
            return
        self.send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/test/reset":
            self.server.state.reset()
            self.send_json(200, {"status": "reset"})
            return
        if parsed.path == "/auth/reset-request":
            self.handle_reset_request()
            return
        if parsed.path == "/auth/reset-confirm":
            self.handle_reset_confirm()
            return
        if parsed.path == "/auth/login":
            self.handle_login()
            return
        self.send_json(404, {"error": "not_found"})

    def handle_reset_request(self) -> None:
        payload = self.read_json()
        if payload is None:
            return
        state = self.server.state
        email = str(payload.get("email", "")).strip().lower()
        return_to = str(payload.get("returnTo", ""))
        if not valid_email(email):
            self.send_json(400, {"error": "invalid_email"})
            return

        ip = self.client_address[0]
        bypass = self.headers.get("X-Test-Bypass-RateLimit") == "true"
        if not bypass and state.request_throttled(email, ip):
            state.add_audit("reset_request_rate_limited", email, ip=ip)
            self.send_json(429, {"error": "rate_limited", "retry_after": 60})
            return

        user = state.users.get(email)
        if state.mode == "secure":
            time.sleep(0.025)
        else:
            time.sleep(0.04 if user else 0.001)

        state.add_audit("reset_request", email, ip=ip, accountExists=bool(user))
        if state.mode == "vulnerable" and not user:
            self.send_json(404, {"error": "user_not_found"})
            return

        if user:
            if user["sso"]:
                state.add_audit("reset_request_sso_redirect", email, policy="sso_only")
            elif user["mail_fails"]:
                state.add_audit("reset_email_failed", email, retryScheduled=True, provider="mockmail")
            else:
                raw_token, token = state.create_token(email)
                if state.mode == "secure":
                    origin = CANONICAL_ORIGIN
                    expiry_text = "This link expires in 15 minutes."
                else:
                    origin = self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or CANONICAL_ORIGIN
                    if not origin.startswith("http"):
                        origin = "https://" + origin
                    expiry_text = "Use this link soon."
                link = f"{origin}/reset?token={raw_token}"
                if state.mode == "vulnerable" and return_to:
                    link += "&next=" + quote(return_to, safe="")
                message = {
                    "email": email,
                    "kind": "password_reset",
                    "subject": "Reset your password",
                    "body": (
                        f"Use this link to reset your password: {link}"
                        + chr(10)
                        + expiry_text
                    ),
                    "link": link,
                    "token": raw_token,
                    "expiresAt": token["expiresAt"],
                    "expiresInSeconds": TOKEN_TTL_SECONDS,
                }
                state.mailbox.append(message)
                state.add_audit("reset_email_queued", email, tokenHash=str(token["tokenHash"])[:12])

        if state.mode == "vulnerable":
            self.send_json(200, {"message": f"Reset link sent to {email}"})
        else:
            self.send_json(200, {"message": GENERIC_RESET_MESSAGE})

    def handle_reset_confirm(self) -> None:
        payload = self.read_json()
        if payload is None:
            return
        state = self.server.state
        ip = self.client_address[0]
        if state.guesses_throttled(ip):
            self.send_json(429, {"error": "too_many_token_attempts", "retry_after": 60})
            return

        raw_token = str(payload.get("token", ""))
        claimed_email = str(payload.get("email", "")).strip().lower()
        new_password = str(payload.get("newPassword", ""))
        confirm_password = payload.get("confirmPassword")
        token, token_status = state.find_token(raw_token)

        if token is None and state.mode == "vulnerable" and claimed_email in state.users:
            token = {
                "email": claimed_email,
                "tokenHash": "unbound-vulnerable-token",
                "attempt": 0,
                "consumed": False,
                "expiresAt": time.time() + 60,
            }
            token_status = "valid"

        invalid = token is None or token_status != "valid"
        if invalid:
            state.record_bad_guess(ip)
            state.add_audit("reset_confirm_rejected", None, reason=token_status, tokenHash=hash_token(raw_token)[:12])
            self.send_json(400, {"error": "invalid_token"})
            return

        assert token is not None
        email = str(token["email"])
        if claimed_email and claimed_email != email and state.mode == "secure":
            state.record_bad_guess(ip)
            state.add_audit("reset_confirm_rejected", email, reason="account_binding", tokenHash=hash_token(raw_token)[:12])
            self.send_json(400, {"error": "invalid_token"})
            return

        if confirm_password is not None and confirm_password != new_password:
            self.send_json(400, {"error": "password_mismatch"})
            return
        if state.password_reused(email, new_password):
            self.send_json(400, {"error": "password_reuse"})
            return
        policy_errors = password_policy_errors(new_password)
        if policy_errors:
            self.send_json(400, {"error": "password_policy", "rules": policy_errors})
            return

        if state.mode == "secure":
            state.consume_token(token)
        state.change_password(email, new_password)
        audit_extra: dict[str, object] = {"tokenHash": hash_token(raw_token)[:12]}
        if state.mode == "vulnerable":
            audit_extra["debugToken"] = raw_token
            audit_extra["rawEmail"] = email
        state.add_audit("reset_confirm_success", email, **audit_extra)
        state.mailbox.append({
            "email": email,
            "kind": "password_changed",
            "subject": "Your password was changed",
            "body": "Your password was changed. If this was not you, contact support immediately.",
            "link": None,
            "token": None,
        })
        state.add_audit("password_change_notice_queued", email)
        cookies = []
        if state.mode == "vulnerable":
            session_id, _api_token = state.create_session(email)
            cookies.append(f"session_id={session_id}; HttpOnly; Path=/")
        self.send_json(200, {"status": "success"}, cookies=cookies)

    def handle_login(self) -> None:
        payload = self.read_json()
        if payload is None:
            return
        state = self.server.state
        email = str(payload.get("email", "")).strip().lower()
        password = str(payload.get("password", ""))
        mfa_code = str(payload.get("mfaCode", ""))
        user = state.users.get(email)
        if not user or not user["password"] or user["password"] != password:
            self.send_json(401, {"error": "invalid_credentials"})
            return
        if user["mfa"] and mfa_code != "123456":
            self.send_json(202, {"status": "mfa_required"})
            return
        session_id, api_token = state.create_session(email)
        self.send_json(
            200,
            {"status": "ok", "api_token": api_token},
            cookies=[f"session_id={session_id}; HttpOnly; Path=/"],
        )

    def read_json(self) -> dict[str, object] | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, dict):
                raise ValueError("JSON body must be an object")
            return payload
        except (ValueError, json.JSONDecodeError):
            self.send_json(400, {"error": "invalid_json"})
            return None

    def cookies(self) -> dict[str, str]:
        header = self.headers.get("Cookie", "")
        result: dict[str, str] = {}
        for part in header.split(";"):
            if "=" in part:
                key, value = part.strip().split("=", 1)
                result[key] = value
        return result

    def send_json(self, status: int, payload: dict[str, object], cookies: list[str] | None = None) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        self.send_bytes(status, body, headers, cookies)

    def send_bytes(
        self,
        status: int,
        body: bytes,
        headers: dict[str, str] | None = None,
        cookies: list[str] | None = None,
    ) -> None:
        self.send_response(status)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for cookie in cookies or []:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)


def make_server(host: str = "127.0.0.1", port: int = 0, mode: str = "secure") -> ResetMockServer:
    return ResetMockServer((host, port), mode)


def main() -> None:
    mode = os.environ.get("AUTH_MOCK_MODE", "secure")
    port = int(os.environ.get("RESET_MOCK_PORT", "8766"))
    server = make_server(port=port, mode=mode)
    print(f"password reset mock listening on http://127.0.0.1:{port} in {mode} mode")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
