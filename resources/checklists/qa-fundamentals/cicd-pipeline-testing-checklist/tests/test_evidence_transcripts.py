"""Anti-drift tests for the archived evidence transcripts.

The transcripts are the reader-facing proof that controls discriminate. These
tests guarantee they stay honest: files match the manifest hashes byte for
byte, validator drill transcripts match a fresh live re-run of the same
sabotage exactly, and green transcripts keep their pass markers.
"""

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
VERBATIM_MARKER = "----- verbatim output -----\n\n"


def _load_capture_module():
    spec = importlib.util.spec_from_file_location("capture_evidence", ROOT / "tools" / "capture_evidence.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


capture = _load_capture_module()


def verbatim(transcript: str) -> str:
    assert VERBATIM_MARKER in transcript, "transcript is missing the verbatim marker"
    return transcript.split(VERBATIM_MARKER, 1)[1]


def manifest() -> dict:
    return json.loads((EVIDENCE / "manifest.json").read_text(encoding="utf-8"))


def test_manifest_lists_every_transcript_and_nothing_extra():
    listed = set(manifest()["files"])
    on_disk = {p.name for p in EVIDENCE.glob("*.txt")}
    assert listed == on_disk


def test_transcripts_match_manifest_hashes():
    for name, entry in manifest()["files"].items():
        data = (EVIDENCE / name).read_bytes()
        assert len(data) == entry["bytes"], name
        assert hashlib.sha256(data).hexdigest() == entry["sha256"], name


def test_transcripts_are_lf_only():
    for path in EVIDENCE.glob("*.txt"):
        assert b"\r" not in path.read_bytes(), path.name


def test_validator_drills_reproduce_verbatim():
    for drill in capture.DRILLS:
        original = (ROOT / drill["workflow"]).read_text(encoding="utf-8")
        sabotaged = drill["mutate"](original)
        assert sabotaged != original, f"{drill['name']}: mutation no longer changes the workflow"
        with tempfile.TemporaryDirectory(prefix="cicd-drill-test-") as td:
            copy = Path(td) / Path(drill["workflow"]).name
            copy.write_text(sabotaged, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "tools/validate_pipeline_controls.py", str(copy), "--platform", drill["platform"]],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=60,
            )
        assert result.returncode == 1, f"{drill['name']}: sabotaged workflow unexpectedly passes"
        transcript = (EVIDENCE / drill["name"]).read_text(encoding="utf-8")
        assert verbatim(transcript) == capture.normalize(result.stdout), (
            f"{drill['name']}: archived transcript diverges from a fresh run — regenerate with "
            "python tools/capture_evidence.py"
        )


def test_green_transcripts_keep_pass_markers():
    github = (EVIDENCE / "validator-github-pass.txt").read_text(encoding="utf-8")
    gitlab = (EVIDENCE / "validator-gitlab-pass.txt").read_text(encoding="utf-8")
    suite = (EVIDENCE / "pytest-pass.txt").read_text(encoding="utf-8")
    assert "GitHub Actions workflow: 5/5 controls passed" in github
    assert "GitLab CI workflow: 5/5 controls passed" in gitlab
    assert "passed" in suite and " failed" not in suite


def test_smoke_drill_transcript_shows_exactly_one_failure():
    transcript = (EVIDENCE / "drill-smoke-unhealthy-service.txt").read_text(encoding="utf-8")
    assert "1 failed, 1 passed in <elapsed>s" in transcript
    assert "{'status': 'degraded'} == {'status': 'ok'}" in transcript
    assert "http://127.0.0.1:<port>" in transcript
