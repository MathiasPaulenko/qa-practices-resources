# Requires: Python 3.12, pytest 9.2, requests 2.32
"""Discrimination tests: the harness must give the probes something to detect.

Each test asserts both sides of the contract — the defended endpoint passes
the probe and the vulnerable one fails it — so a broken harness that stops
reflecting altogether cannot produce a green run.
"""
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import requests

COMPANION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COMPANION / "harness"))
sys.path.insert(0, str(COMPANION / "scripts"))

from xss_harness import HarnessHandler  # noqa: E402
from reflected_xss_probe import CANARY_PAYLOAD, probe_endpoint  # noqa: E402
from csp_verifier import evaluate_csp, get_csp  # noqa: E402

PORT = 8189
BASE = f"http://127.0.0.1:{PORT}"


@pytest.fixture(scope="module")
def harness():
    from http.server import ThreadingHTTPServer

    server = ThreadingHTTPServer(("127.0.0.1", PORT), HarnessHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    for _ in range(50):
        try:
            requests.get(f"{BASE}/no-reflect", timeout=1)
            break
        except requests.ConnectionError:
            time.sleep(0.1)
    yield BASE
    server.shutdown()


def test_probe_passes_on_encoded_endpoint(harness):
    assert probe_endpoint(f"{harness}/search-encoded").startswith("REFLECTED_ENCODED")


def test_probe_fails_on_raw_endpoint(harness):
    assert probe_endpoint(f"{harness}/search-raw").startswith("REFLECTED_UNENCODED")


def test_probe_detects_missing_reflection(harness):
    assert probe_endpoint(f"{harness}/no-reflect").startswith("NOT_REFLECTED")


def test_encoded_endpoint_escapes_canary_exactly(harness):
    import html

    body = requests.get(f"{harness}/search-encoded", params={"q": CANARY_PAYLOAD}, timeout=5).text
    assert html.escape(CANARY_PAYLOAD) in body
    assert CANARY_PAYLOAD not in body


def test_raw_endpoint_reflects_canary_verbatim(harness):
    body = requests.get(f"{harness}/search-raw", params={"q": CANARY_PAYLOAD}, timeout=5).text
    assert CANARY_PAYLOAD in body


def test_loose_csp_flags_unsafe_inline(harness):
    findings = evaluate_csp(get_csp(f"{harness}/loose-csp"))
    assert any("unsafe-inline" in finding for finding in findings)


def test_strict_csp_has_no_unsafe_inline_warning(harness):
    findings = evaluate_csp(get_csp(f"{harness}/strict-csp"))
    assert not any("unsafe-inline" in finding for finding in findings)
    assert any("script-src 'self'" in finding for finding in findings)


def test_no_csp_endpoint_has_no_header(harness):
    assert get_csp(f"{harness}/no-csp") is None


def test_attribute_lab_raw_reflects_inside_value_attribute(harness):
    body = requests.get(f"{harness}/attribute-lab", params={"mode": "raw", "q": '"xss"'}, timeout=5).text
    assert 'value=""xss""' in body


def test_attribute_lab_encoded_escapes_quotes(harness):
    body = requests.get(
        f"{harness}/attribute-lab", params={"mode": "encoded", "q": '"xss"'}, timeout=5
    ).text
    assert "&quot;xss&quot;" in body
    assert 'value=""xss""' not in body
