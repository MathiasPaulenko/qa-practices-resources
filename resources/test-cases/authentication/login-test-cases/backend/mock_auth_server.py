"""Small deterministic auth server used to exercise the backend contract tests."""

from __future__ import annotations

import json
import os
import threading
import time
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

USERS = {"qa_user": "SecurePass123!"}
THROTTLE_AFTER_FAILURES = 10


class AuthState:
    def __init__(self, mode: str) -> None:
        if mode not in {"secure", "vulnerable"}:
            raise ValueError("mode must be 'secure' or 'vulnerable'")
        self.mode = mode
        self.failed_attempts: dict[str, int] = defaultdict(int)
        self.sessions: set[str] = set()
        self.counter = 0
        self.lock = threading.Lock()

    def next_id(self, prefix: str) -> str:
        with self.lock:
            self.counter += 1
            return f"{prefix}-{self.counter}"

    def record_failure(self, username: str) -> None:
        with self.lock:
            self.failed_attempts[username] += 1

    def throttled(self, username: str) -> bool:
        if self.mode == "vulnerable":
            return False
        with self.lock:
            return self.failed_attempts[username] >= THROTTLE_AFTER_FAILURES

    def create_session(self) -> str:
        session_id = self.next_id("sess")
        self.add_session(session_id)
        return session_id

    def add_session(self, session_id: str) -> None:
        with self.lock:
            self.sessions.add(session_id)

    def session_valid(self, session_id: str | None) -> bool:
        if not session_id:
            return False
        with self.lock:
            return session_id in self.sessions


class AuthMockServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], mode: str) -> None:
        self.state = AuthState(mode)
        super().__init__(server_address, AuthRequestHandler)


class AuthRequestHandler(BaseHTTPRequestHandler):
    server: AuthMockServer

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/login":
            anonymous_id = self.server.state.next_id("anon")
            self.send_json(
                200,
                {"form": "login"},
                cookies=[f"session_id={anonymous_id}; HttpOnly; Path=/"],
            )
            return
        if path == "/protected":
            session_id = self.cookies().get("session_id")
            if self.server.state.session_valid(session_id):
                self.send_json(200, {"status": "protected"})
            else:
                self.send_json(401, {"error": "authentication_required"})
            return
        self.send_json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path != "/login":
            self.send_json(404, {"error": "not_found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            self.send_json(400, {"error": "invalid_json"})
            return

        username = str(payload.get("username", ""))
        password = str(payload.get("password", ""))
        return_to = str(payload.get("returnTo", ""))
        state = self.server.state

        if state.throttled(username):
            time.sleep(0.025)
            self.send_json(429, {"error": "throttled", "retry_after": 30})
            return

        external_return_to = is_external_target(return_to)
        if external_return_to and state.mode == "secure":
            time.sleep(0.025)
            self.send_json(400, {"error": "invalid_return_to"})
            return

        valid_credentials = USERS.get(username) == password
        time.sleep(authentication_delay(state.mode, username, valid_credentials))

        if valid_credentials:
            incoming_session_id = self.cookies().get("session_id")
            if state.mode == "vulnerable" and incoming_session_id:
                session_id = incoming_session_id
                state.add_session(session_id)
            else:
                session_id = state.create_session()
            redirect_to = safe_redirect_target(return_to)
            if state.mode == "vulnerable" and external_return_to:
                redirect_to = return_to
            self.send_json(
                200,
                {"status": "ok", "redirect_to": redirect_to},
                cookies=[f"session_id={session_id}; HttpOnly; Path=/"],
            )
            return

        state.record_failure(username)
        error = "invalid_credentials"
        if state.mode == "vulnerable" and username not in USERS:
            error = "user_not_found"
        self.send_json(401, {"error": error})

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
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for cookie in cookies or []:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)


def authentication_delay(mode: str, username: str, valid_credentials: bool) -> float:
    if mode == "secure":
        return 0.025
    if username not in USERS and not valid_credentials:
        return 0.001
    return 0.03


def is_external_target(value: str) -> bool:
    decoded = unquote(value).strip().lower()
    return decoded.startswith(("http://", "https://", "//"))


def safe_redirect_target(value: str) -> str:
    if value.startswith("/") and not value.startswith("//"):
        return value
    return "/dashboard"


def make_server(host: str = "127.0.0.1", port: int = 0, mode: str = "secure") -> AuthMockServer:
    return AuthMockServer((host, port), mode)


def main() -> None:
    mode = os.environ.get("AUTH_MOCK_MODE", "secure")
    port = int(os.environ.get("AUTH_MOCK_PORT", "8765"))
    server = make_server(port=port, mode=mode)
    print(f"auth mock listening on http://127.0.0.1:{port} in {mode} mode")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
