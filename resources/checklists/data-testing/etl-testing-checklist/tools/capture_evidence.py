#!/usr/bin/env python3
"""Regenerate the archived evidence transcripts in evidence/.

Each transcript is the verbatim stdout of a real run: green runs of the test
suite, the harness verification report, the reconciliation SQL pack and the
Great Expectations gate, plus negative drills where the pipeline or the
fixture is sabotaged in a temporary copy. The script aborts without writing
anything if a drill does not produce the expected outcome — evidence that
exists only when the phenomenon actually manifested.

Volatile data is normalized so the files stay byte-stable between identical
runs: pytest elapsed time becomes `in <elapsed>s` and newlines are LF. GX
progress bars go to stderr and are excluded; stdout is the report only.
Nothing else is touched. Provenance of the capturing environment is recorded
in evidence/manifest.json.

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

PYTEST_ENV_NOTE = (
    "pytest runs with PYTEST_DISABLE_PLUGIN_AUTOLOAD=1: the companion suite needs zero "
    "plugins, so evidence must not depend on whatever a reader happens to have installed globally."
)


def normalize(text: str) -> str:
    """Strip machine-volatile data so identical runs produce identical bytes."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = ELAPSED_RE.sub("in <elapsed>s", text)
    # Warning traces reference installed modules by absolute path, which leaks
    # the local venv location into the transcripts and breaks byte-stability on
    # any other machine. Normalize both slash variants of the interpreter prefix.
    for variant in {sys.prefix, sys.prefix.replace("\\", "/")}:
        if variant:
            text = text.replace(variant, "<venv>")
    return text


def run(command: list[str], env: dict[str, str] | None = None, include_stderr: bool = True) -> tuple[int, str]:
    merged_env = dict(os.environ)
    merged_env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    merged_env["PYTHONIOENCODING"] = "utf-8"
    if env:
        merged_env.update(env)
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=merged_env,
        timeout=300,
    )
    output = result.stdout
    if include_stderr and result.stderr.strip():
        output += ("\n" if output.endswith("\n") else "\n\n") + result.stderr
    return result.returncode, normalize(output)


def header(title: str, lines: list[str]) -> str:
    body = "\n".join([title, *lines, "", "----- verbatim output -----", ""])
    return body + "\n"


def write_transcript(name: str, content: str) -> Path:
    path = EVIDENCE / name
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


def capture_green(transcripts: dict[str, str]) -> None:
    code, out = run([sys.executable, "-m", "pytest", "tests/test_pipeline.py", "tests/test_reconciliation_sql.py", "-q"])
    if code != 0 or "passed" not in out:
        raise SystemExit(f"green pytest run did not pass cleanly; aborting without writing\n{out}")
    transcripts["pytest-pass.txt"] = header(
        "Green run: companion behavioral test suite",
        [
            "Command: python -m pytest tests/test_pipeline.py tests/test_reconciliation_sql.py -q",
            "Expected: exit 0 with every test passing.",
            "Note: pytest elapsed time becomes `in <elapsed>s` and local venv paths become `<venv>`; everything else is verbatim.",
            PYTEST_ENV_NOTE,
        ],
    ) + out

    with tempfile.TemporaryDirectory(prefix="etl-evidence-") as td:
        db = str(Path(td) / "warehouse.db")
        code, out = run([sys.executable, "tools/etl_harness.py", "--db", db])
    if code != 0 or "[OK]" not in out or "FAIL" in out:
        raise SystemExit(f"harness run was not fully green; aborting without writing\n{out}")
    transcripts["harness-report.txt"] = header(
        "Green run: the pipeline harness verification report",
        [
            "Command: python tools/etl_harness.py --db <tempfile>",
            "Expected: every check marked [OK] — the reconciliation identity, the control totals,",
            "the rerun idempotency proof and the quarantine census.",
            "These are the exact numbers the checklist page cites.",
        ],
    ) + out

    code, out = run([sys.executable, "tools/verify_reconciliation.py"])
    if code != 0 or "fully_accounted" not in out:
        raise SystemExit(f"reconciliation pack did not execute cleanly; aborting without writing\n{out}")
    transcripts["reconciliation-sql-report.txt"] = header(
        "Green run: the reconciliation SQL pack against a fresh warehouse",
        [
            "Command: python tools/verify_reconciliation.py",
            "Expected: source_rows equals accounted_rows, fact matches audit,",
            "and every rejected row shows its rejection reason.",
        ],
    ) + out


def capture_gx_report(transcripts: dict[str, str]) -> None:
    # stderr carries tqdm progress bars, which are machine-dependent noise;
    # the report itself is stdout only.
    code, out = run([sys.executable, "expectations/gx_orders_validation.py"], include_stderr=False)
    if code != 0 or "gate outcome: 7 violating rows caught" not in out:
        raise SystemExit(f"GX gate did not catch the expected defects; aborting without writing\n{out}")
    transcripts["gx-validation-report.txt"] = header(
        "Red-by-design run: the Great Expectations gate over the seeded fixture",
        [
            "Command: python expectations/gx_orders_validation.py",
            "Expected: four expectations FAIL on the seeded defects, two pass.",
            "The gate catching defects is the correct behavior — a fully green run here",
            "would mean the fixture or the rules drifted. stderr (progress bars) is excluded.",
        ],
    ) + out


def capture_silent_drop_drill(transcripts: dict[str, str]) -> None:
    """Sabotage: deduplicated rows are dropped without an audit record.

    This is the classic silent data loss: the pipeline still loads 43 rows,
    but two source rows vanish from the accounting. The reconciliation
    identity must break — that break is the evidence the math works.
    """
    code, out = run([sys.executable, "tools/drill_silent_drop.py"])
    if code != 0 or "reconciliation identity: BROKEN" not in out or "unaccounted rows: 2" not in out:
        raise SystemExit(f"silent-drop drill did not break the identity as expected; aborting\n{out}")
    transcripts["drill-silent-drop-breaks-identity.txt"] = header(
        "Negative drill: rows dropped without audit record break the reconciliation identity",
        [
            "Sabotage applied to an in-memory copy of tools/etl_harness.py; the original is never touched.",
            "The mutated pipeline skips the audit insert for deduplicated rows — silent data loss.",
            "Expected: the load still produces 43 fact rows (everything looks fine) but the",
            "accounting identity breaks with exactly 2 unaccounted rows. That break is what",
            "you alert on in production.",
        ],
    ) + out


def capture_gx_clean_control(transcripts: dict[str, str]) -> None:
    """Negative control: strip the seeded defects and the gate must go green.

    Proves the red run is caused by the defects, not by broken expectations.
    """
    script = (
        "import sys\n"
        "sys.path.insert(0, 'expectations')\n"
        "sys.path.insert(0, 'tools')\n"
        "import pandas as pd\n"
        "from gx_orders_validation import run_validation, format_report, FIXTURE\n"
        "from etl_harness import validate_row\n"
        "df = pd.read_csv(FIXTURE, dtype=str).fillna('')\n"
        "clean = df[\n"
        "    df.apply(lambda r: validate_row(r.to_dict()) is None, axis=1)\n"
        "    & (df['status'] != 'test')\n"
        "].drop_duplicates(subset='order_id', keep='first')\n"
        "results = run_validation(df=clean)\n"
        "print(format_report(results))\n"
    )
    code, out = run([sys.executable, "-c", script], include_stderr=False)
    if code != 0 or "gate outcome: 0 violating rows caught" not in out:
        raise SystemExit(f"GX clean control did not go fully green; aborting without writing\n{out}")
    transcripts["drill-gx-clean-fixture-green.txt"] = header(
        "Negative control: the same GX gate over the fixture with defects stripped",
        [
            "The defective, test-only and duplicate rows are removed in memory; the original",
            "fixture is never touched. The six expectations are identical.",
            "Expected: every expectation passes — proof that the red run in gx-validation-report.txt",
            "is caused by the seeded defects and not by broken rules. stderr (progress bars) is excluded.",
        ],
    ) + out


def build_manifest(transcripts: dict[str, str]) -> str:
    files = {}
    for name in sorted(transcripts):
        data = (EVIDENCE / name).read_bytes()
        files[name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    manifest = {
        "methodology": (
            "Transcripts are verbatim stdout of real runs captured by tools/capture_evidence.py. "
            "pytest elapsed time and local venv paths are normalized, newlines are LF, and pytest runs with plugin autoload "
            "disabled; GX progress bars (stderr) are excluded from GX transcripts. Nothing else is edited. "
            "The capture aborts without writing when a drill does not produce the expected outcome."
        ),
        "provenance": {
            "python": platform.python_version(),
            "os": platform.system(),
        },
        "files": files,
    }
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    transcripts: dict[str, str] = {}
    capture_green(transcripts)
    capture_gx_report(transcripts)
    capture_silent_drop_drill(transcripts)
    capture_gx_clean_control(transcripts)

    written = [write_transcript(name, content) for name, content in sorted(transcripts.items())]
    manifest = build_manifest(transcripts)
    (EVIDENCE / "manifest.json").write_text(manifest, encoding="utf-8", newline="\n")
    for path in written:
        print(f"wrote {path.relative_to(ROOT)}")
    print(f"wrote {(EVIDENCE / 'manifest.json').relative_to(ROOT)}")
    compare_with_canonical([*transcripts, "manifest.json"])


if __name__ == "__main__":
    main()
