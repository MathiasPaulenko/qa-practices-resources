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

Usage: python tools/capture_evidence.py [--write-canonical]

Without the flag the transcripts land in runs/<timestamp>/evidence and the script
prints a byte comparison against the canonical evidence; --write-canonical
overwrites evidence/ and is the maintenance path.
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
CANONICAL = ROOT / "evidence"
WRITE_CANONICAL = "--write-canonical" in sys.argv


def resolve_evidence_dir() -> Path:
    """Canonical evidence lives in evidence/; reproduction runs write to runs/<timestamp>/evidence.

    Overwriting the canonical transcripts is a maintenance operation and requires
    the explicit --write-canonical flag.
    """
    if WRITE_CANONICAL:
        return CANONICAL
    from datetime import datetime, timezone

    return ROOT / "runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") / "evidence"


EVIDENCE = resolve_evidence_dir()


def compare_with_canonical(names: list[str]) -> bool:
    """Print the reproduction-vs-canonical comparison for the files just written.

    Transcripts are normalized to be byte-stable, so byte identity is the expected
    outcome; any diff is evidence drift worth investigating. The manifest compares
    as JSON so environment provenance does not count as drift.
    """
    if WRITE_CANONICAL:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
        return True
    print(f"\nreproduction written under {EVIDENCE.relative_to(ROOT)} — canonical evidence untouched")
    print("comparison vs canonical evidence:")
    consistent = True
    for name in sorted(names):
        run_file = EVIDENCE / name
        canonical_file = CANONICAL / name
        if not canonical_file.exists():
            print(f"  {name}: no canonical counterpart")
            consistent = False
            continue
        if run_file.read_bytes() == canonical_file.read_bytes():
            print(f"  {name}: byte-identical to canonical")
            continue
        run_norm = run_file.read_bytes().decode("utf-8").replace(chr(13) + chr(10), chr(10))
        can_norm = canonical_file.read_bytes().decode("utf-8").replace(chr(13) + chr(10), chr(10))
        if run_norm == can_norm:
            print(f"  {name}: identical to canonical up to line endings")
            continue
        if name.endswith(".json"):
            import json as _json

            run_data = _json.loads(run_file.read_text(encoding="utf-8"))
            canonical_data = _json.loads(canonical_file.read_text(encoding="utf-8"))
            run_files = run_data.get("files", {})
            canonical_files = canonical_data.get("files", {})
            drifted = [n for n in canonical_files if run_files.get(n, {}).get("sha256") != canonical_files[n].get("sha256")]
            if not drifted:
                print(f"  {name}: transcript hashes match canonical (provenance differs only)")
            else:
                print(f"  {name}: hash drift in {', '.join(sorted(drifted))}")
                consistent = False
            continue
        run_lines = run_file.read_text(encoding="utf-8").splitlines()
        canonical_lines = canonical_file.read_text(encoding="utf-8").splitlines()
        first_diff = next((i + 1 for i, (a, b) in enumerate(zip(run_lines, canonical_lines)) if a != b), None)
        print(f"  {name}: DIFFERS from canonical (first difference at line {first_diff or 'length'})")
        consistent = False
    return consistent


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
    EVIDENCE.mkdir(parents=True, exist_ok=True)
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
    compare_with_canonical([*transcripts, "manifest.json"])


if __name__ == "__main__":
    main()
