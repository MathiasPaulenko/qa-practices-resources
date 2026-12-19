"""Regression tests for the executable deployment verification scripts."""

import json
import os
import shutil
import subprocess
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SMOKE_SCRIPT = ROOT / "scripts" / "post-deploy-smoke-test.py"
ENV_SCRIPT = Path("scripts/check-env-vars.sh")
BASH = shutil.which("bash")


@contextmanager
def health_stub(*, status=200, payload=None, raw_body=None):
    body = raw_body if raw_body is not None else json.dumps(payload).encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_GET(self):
            if not self.path.startswith("/health"):
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def run_smoke(base_url):
    return subprocess.run(
        [
            sys.executable,
            str(SMOKE_SCRIPT),
            base_url,
            "2.4.1",
            "--environment",
            "production",
        ],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def run_env_gate(var_names, values):
    env = os.environ.copy()
    for name in var_names:
        env.pop(name, None)
    env.update(values)
    return subprocess.run(
        [BASH or "bash", str(ENV_SCRIPT), *var_names],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def test_smoke_passes_when_health_reports_deployed_version():
    with health_stub(payload={"version": "2.4.1", "environment": "production"}) as base_url:
        result = run_smoke(base_url)

    assert result.returncode == 0
    assert "PASS:" in result.stdout
    assert "version 2.4.1" in result.stdout
    assert "environment production" in result.stdout


def test_smoke_fails_when_old_version_still_serves():
    with health_stub(payload={"version": "2.4.0", "environment": "production"}) as base_url:
        result = run_smoke(base_url)

    assert result.returncode == 1
    assert "reported version '2.4.0', expected '2.4.1'" in result.stdout
    assert "the old artifact may still be serving" in result.stdout


def test_smoke_fails_when_health_returns_http_500():
    with health_stub(status=500, payload={"error": "broken deploy"}) as base_url:
        result = run_smoke(base_url)

    assert result.returncode == 1
    assert "answered HTTP 500" in result.stdout


def test_smoke_fails_when_health_returns_invalid_json():
    with health_stub(raw_body=b'{"version": "2.4.1",') as base_url:
        result = run_smoke(base_url)

    assert result.returncode == 1
    assert "did not return valid JSON" in result.stdout


@pytest.mark.skipif(BASH is None, reason="check-env-vars.sh requires bash")
def test_env_vars_gate_passes_when_required_variables_are_set():
    variables = ("QAP_REGRESSION_DATABASE_URL", "QAP_REGRESSION_JWT_SECRET")
    result = run_env_gate(
        variables,
        {
            "QAP_REGRESSION_DATABASE_URL": "postgres://example.invalid/qa",
            "QAP_REGRESSION_JWT_SECRET": "regression-secret",
        },
    )

    assert result.returncode == 0
    assert "All required environment variables are set." in result.stdout


@pytest.mark.skipif(BASH is None, reason="check-env-vars.sh requires bash")
def test_env_vars_gate_fails_when_required_variable_is_missing():
    variables = ("QAP_REGRESSION_DATABASE_URL", "QAP_REGRESSION_JWT_SECRET")
    result = run_env_gate(
        variables,
        {"QAP_REGRESSION_DATABASE_URL": "postgres://example.invalid/qa"},
    )

    assert result.returncode == 1
    assert "MISSING: QAP_REGRESSION_JWT_SECRET" in result.stdout
    assert "do not deploy" in result.stderr
