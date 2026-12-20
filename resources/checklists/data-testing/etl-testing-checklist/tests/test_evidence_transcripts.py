"""Anti-drift tests for the archived evidence transcripts.

The transcripts are the reader-facing proof that the reconciliation math,
the idempotent load and the GX gate behave as the checklist page claims.
These tests guarantee they stay honest: files match the manifest hashes
byte for byte, the key claims are still visible in each transcript, and a
fresh live re-run of the harness reproduces the archived report exactly.
"""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
VERBATIM_MARKER = "----- verbatim output -----\n\n"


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


def test_harness_report_transcript_matches_a_live_rerun():
    """The archived harness report must equal a fresh run, byte for byte."""
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "warehouse.db")
        result = subprocess.run(
            [sys.executable, "tools/etl_harness.py", "--db", db],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
    assert result.returncode == 0
    live = result.stdout.replace("\r\n", "\n")
    archived = verbatim((EVIDENCE / "harness-report.txt").read_text(encoding="utf-8"))
    assert live.strip() == archived.strip()


def test_key_claims_visible_in_transcripts():
    harness = (EVIDENCE / "harness-report.txt").read_text(encoding="utf-8")
    assert "reconciliation: 50 = 43 loaded + 3 rejected + 2 filtered + 2 deduplicated [OK]" in harness
    assert "inserted 0 new rows" in harness

    gx_report = (EVIDENCE / "gx-validation-report.txt").read_text(encoding="utf-8")
    assert "gate outcome: 7 violating rows caught" in gx_report

    drill = (EVIDENCE / "drill-silent-drop-breaks-identity.txt").read_text(encoding="utf-8")
    assert "reconciliation identity: BROKEN" in drill
    assert "unaccounted rows: 2" in drill

    control = (EVIDENCE / "drill-gx-clean-fixture-green.txt").read_text(encoding="utf-8")
    assert "gate outcome: 0 violating rows caught" in control

    recon = (EVIDENCE / "reconciliation-sql-report.txt").read_text(encoding="utf-8")
    assert "50 | 50 | 1" in recon
    assert "43 | 43 | 1" in recon
