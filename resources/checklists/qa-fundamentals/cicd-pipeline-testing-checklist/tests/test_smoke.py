import json
import os
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


class SmokeFixtureHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        payloads = {
            "/health": {"status": "ok"},
            "/api/status": {"status": "ready", "version": "fixture"},
        }
        payload = payloads.get(self.path)
        if payload is None:
            self.send_response(404)
            self.end_headers()
            return
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


@pytest.fixture(scope="session")
def base_url():
    external = os.environ.get("SMOKE_BASE_URL")
    if external:
        yield external.rstrip("/")
        return

    server = ThreadingHTTPServer(("127.0.0.1", 0), SmokeFixtureHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def get_json(base_url: str, path: str) -> tuple[int, dict]:
    with urllib.request.urlopen(base_url + path, timeout=3) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def test_health_endpoint_returns_expected_payload(base_url):
    status, payload = get_json(base_url, "/health")

    assert status == 200
    assert payload == {"status": "ok"}


def test_status_endpoint_reports_fixture_version(base_url):
    status, payload = get_json(base_url, "/api/status")

    assert status == 200
    assert payload["status"] == "ready"
    assert payload["version"] == "fixture"
