#!/usr/bin/env python3
"""Regenerate the archived evidence transcripts in evidence/.

Each transcript is the verbatim stdout of a real run: green runs of the test
suite and the validator, and red runs of negative drills where a control is
sabotaged in a temporary copy. The script aborts without writing anything if a
drill does not produce the expected failure — evidence that exists only when
the phenomenon actually manifested.

Volatile data is normalized so the files stay byte-stable between identical
runs: pytest elapsed time becomes `in <elapsed>s` and newlines are LF. Nothing
else is touched. Provenance of the capturing environment is recorded in
evidence/manifest.json.

Usage: python tools/capture_evidence.py
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"

ELAPSED_RE = re.compile(r"in \d+\.\d+s")
PORT_RE = re.compile(r"http://127\.0\.0\.1:\d+")

PYTEST_ENV_NOTE = (
    "pytest runs with PYTEST_DISABLE_PLUGIN_AUTOLOAD=1: the companion suite needs zero "
    "plugins, so evidence must not depend on whatever a reader happens to have installed globally."
)


def normalize(text: str) -> str:
    """Strip machine-volatile data so identical runs produce identical bytes."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = ELAPSED_RE.sub("in <elapsed>s", text)
    return PORT_RE.sub("http://127.0.0.1:<port>", text)


def run(command: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
    merged_env = dict(os.environ)
    merged_env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    if env:
        merged_env.update(env)
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=merged_env,
        timeout=120,
    )
    output = result.stdout
    if result.stderr.strip():
        output += ("\n" if output.endswith("\n") else "\n\n") + result.stderr
    return result.returncode, normalize(output)


def header(title: str, lines: list[str]) -> str:
    body = "\n".join([title, *lines, "", "----- verbatim output -----", ""])
    return body + "\n"


def write_transcript(name: str, content: str) -> Path:
    path = EVIDENCE / name
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


class BrokenHealthHandler(BaseHTTPRequestHandler):
    """Fixture sabotage: /health reports degraded, /api/status stays healthy."""

    def do_GET(self):
        payloads = {
            "/health": {"status": "degraded"},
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


def _github_token_writable(text: str) -> str:
    return text.replace("contents: read", "contents: write")


def _github_no_concurrency(text: str) -> str:
    return re.sub(r"    concurrency:\n      group: [^\n]+\n      cancel-in-progress: false\n", "", text)


def _gitlab_no_resource_group(text: str) -> str:
    return text.replace("  resource_group: companion-staging-deploy\n", "")


def _gitlab_no_dependencies(text: str) -> str:
    return text.replace("  dependencies:\n    - package\n", "")


DRILLS = [
    {
        "name": "drill-github-token-writable.txt",
        "platform": "github",
        "workflow": "workflows/test-and-deploy.yml",
        "description": "deployment token with write scope in GitHub Actions",
        "mutate": _github_token_writable,
        "expected_fail": "token-read-only",
    },
    {
        "name": "drill-github-concurrency-missing.txt",
        "platform": "github",
        "workflow": "workflows/test-and-deploy.yml",
        "description": "deployment concurrency control removed in GitHub Actions",
        "mutate": _github_no_concurrency,
        "expected_fail": "deployment-concurrency",
    },
    {
        "name": "drill-gitlab-resource-group-missing.txt",
        "platform": "gitlab",
        "workflow": "workflows/gitlab-ci.yml",
        "description": "resource_group serialization removed in GitLab CI",
        "mutate": _gitlab_no_resource_group,
        "expected_fail": "serialized-deployment-resource-group",
    },
    {
        "name": "drill-gitlab-artifact-dependency-missing.txt",
        "platform": "gitlab",
        "workflow": "workflows/gitlab-ci.yml",
        "description": "artifact dependency chain removed in GitLab CI",
        "mutate": _gitlab_no_dependencies,
        "expected_fail": "artifact-promoted-not-rebuilt",
    },
]


def capture_green(transcripts: dict[str, str]) -> None:
    code, out = run([sys.executable, "-m", "pytest", "tests", "-q"])
    if code != 0 or "passed" not in out:
        raise SystemExit(f"green pytest run did not pass cleanly; aborting without writing\n{out}")
    transcripts["pytest-pass.txt"] = header(
        "Green run: full companion test suite",
        [
            "Command: python -m pytest tests -q",
            "Expected: exit 0 with every test passing.",
            "Note: pytest elapsed time is normalized to `in <elapsed>s`; everything else is verbatim.",
            PYTEST_ENV_NOTE,
        ],
    ) + out

    for platform_name, workflow in (("github", "workflows/test-and-deploy.yml"), ("gitlab", "workflows/gitlab-ci.yml")):
        code, out = run([sys.executable, "tools/validate_pipeline_controls.py", workflow, "--platform", platform_name])
        if code != 0 or "5/5 controls passed" not in out:
            raise SystemExit(f"green {platform_name} validation did not pass 5/5; aborting without writing\n{out}")
        transcripts[f"validator-{platform_name}-pass.txt"] = header(
            f"Green run: validator against the {platform_name} reference workflow",
            [
                f"Command: python tools/validate_pipeline_controls.py {workflow} --platform {platform_name}",
                "Expected: exit 0 with 5/5 controls passed.",
            ],
        ) + out


def capture_validator_drill(
    transcripts: dict[str, str],
    name: str,
    platform_name: str,
    workflow: str,
    sabotage_description: str,
    mutate,
    expected_fail: str,
) -> None:
    original = (ROOT / workflow).read_text(encoding="utf-8")
    sabotaged = mutate(original)
    if sabotaged == original:
        raise SystemExit(f"sabotage for {name} did not change the workflow; the mutation is stale")
    with tempfile.TemporaryDirectory(prefix="cicd-drill-") as td:
        copy = Path(td) / Path(workflow).name
        copy.write_text(sabotaged, encoding="utf-8")
        code, out = run([sys.executable, "tools/validate_pipeline_controls.py", str(copy), "--platform", platform_name])
    if code == 0 or f"FAIL {expected_fail}" not in out:
        raise SystemExit(
            f"drill {name} did not fail on {expected_fail}; aborting without writing\n{out}"
        )
    transcripts[name] = header(
        f"Negative drill: {sabotage_description}",
        [
            f"Sabotage applied to a temporary copy of {workflow}; the original is never touched.",
            f"Command: python tools/validate_pipeline_controls.py <temporary-copy> --platform {platform_name}",
            f"Expected: exit 1 with FAIL {expected_fail} while every other control still passes.",
        ],
    ) + out


def capture_smoke_drill(transcripts: dict[str, str]) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), BrokenHealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        env = dict(os.environ)
        env["SMOKE_BASE_URL"] = f"http://127.0.0.1:{server.server_port}"
        code, out = run([sys.executable, "-m", "pytest", "tests/test_smoke.py", "-q"], env=env)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    if code == 0 or "1 failed, 1 passed" not in out or "test_health_endpoint" not in out:
        raise SystemExit(f"smoke drill did not fail the health test exactly; aborting without writing\n{out}")
    transcripts["drill-smoke-unhealthy-service.txt"] = header(
        "Negative drill: smoke tests against an unhealthy service",
        [
            "The fixture is sabotaged so /health reports degraded while /api/status stays healthy.",
            "Command: SMOKE_BASE_URL=<sabotaged-fixture> python -m pytest tests/test_smoke.py -q",
            "Expected: exit 1 with exactly `1 failed, 1 passed` — the health check fails, the status check passes.",
            "Note: pytest elapsed time and the loopback port are normalized (`in <elapsed>s`, `http://127.0.0.1:<port>`); everything else is verbatim.",
            PYTEST_ENV_NOTE,
        ],
    ) + out


def build_manifest(transcripts: dict[str, str]) -> str:
    import pytest  # noqa: PLC0415 - provenance only

    import yaml  # noqa: PLC0415 - provenance only

    files = {}
    for name in sorted(transcripts):
        data = (EVIDENCE / name).read_bytes()
        files[name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    manifest = {
        "methodology": (
            "Transcripts are verbatim stdout of real runs captured by tools/capture_evidence.py. "
            "pytest elapsed time and loopback ports are normalized, newlines are LF, and pytest runs with "
            "plugin autoload disabled; nothing else is edited. "
            "The capture aborts without writing when a drill does not produce the expected failure."
        ),
        "provenance": {
            "python": platform.python_version(),
            "pytest": pytest.__version__,
            "pyyaml": yaml.__version__,
            "os": platform.system(),
        },
        "files": files,
    }
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    EVIDENCE.mkdir(exist_ok=True)
    transcripts: dict[str, str] = {}
    capture_green(transcripts)
    for drill in DRILLS:
        capture_validator_drill(
            transcripts,
            drill["name"],
            drill["platform"],
            drill["workflow"],
            drill["description"],
            drill["mutate"],
            drill["expected_fail"],
        )
    capture_smoke_drill(transcripts)

    written = [write_transcript(name, content) for name, content in sorted(transcripts.items())]
    manifest = build_manifest(transcripts)
    (EVIDENCE / "manifest.json").write_text(manifest, encoding="utf-8", newline="\n")
    for path in written:
        print(f"wrote {path.relative_to(ROOT)}")
    print(f"wrote {(EVIDENCE / 'manifest.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
