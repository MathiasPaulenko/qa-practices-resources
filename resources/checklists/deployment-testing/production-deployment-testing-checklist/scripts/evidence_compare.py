"""Reproduction-vs-canonical output discipline for the evidence writers of this companion.

Default reproduction runs write into runs/<timestamp>/evidence and print a
comparison against the versioned canonical evidence; overwriting evidence/ is a
maintenance operation gated behind the explicit --write-canonical flag.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "evidence"
WRITE_CANONICAL = "--write-canonical" in sys.argv

TEXT_SUFFIXES = (".svg", ".txt", ".csv", ".json")


def default_run_dir() -> Path:
    return ROOT / "runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") / "evidence"


def resolve_output_dir(write_canonical_flag: bool) -> Path:
    """Target directory for evidence outputs: canonical only when explicitly requested."""
    return CANONICAL if write_canonical_flag else default_run_dir()


def _normalized_text(path: Path) -> str:
    # git may materialize CRLF in the working tree, which is not evidence drift
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def compare_with_canonical(run_dir: Path, names: list[str]) -> bool:
    """Print the reproduction-vs-canonical comparison for the files just written.

    Measurement JSON compares summary percentiles (network variance is expected,
    large drift is not); deterministic renders compare byte-for-byte.
    """
    if run_dir == CANONICAL:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
        return True
    print(f"\nreproduction written under {run_dir.relative_to(ROOT)} — canonical evidence untouched")
    print("comparison vs canonical evidence:")
    consistent = True
    for name in sorted(names):
        run_file = run_dir / name
        canonical_file = CANONICAL / name
        if not run_file.exists():
            continue
        if not canonical_file.exists():
            print(f"  {name}: no canonical counterpart")
            consistent = False
            continue
        if run_file.read_bytes() == canonical_file.read_bytes():
            print(f"  {name}: byte-identical to canonical")
            continue
        if name.endswith(TEXT_SUFFIXES) and _normalized_text(run_file) == _normalized_text(canonical_file):
            print(f"  {name}: identical to canonical up to line endings")
            continue
        if name.endswith(".json"):
            import json

            run_data = json.loads(run_file.read_text(encoding="utf-8"))
            canonical_data = json.loads(canonical_file.read_text(encoding="utf-8"))
            for section in sorted(set(run_data) & set(canonical_data)):
                run_section, canonical_section = run_data[section], canonical_data[section]
                if isinstance(run_section, dict) and isinstance(canonical_section, dict):
                    for key in sorted(set(run_section) & set(canonical_section)):
                        if run_section[key] != canonical_section[key]:
                            print(f"  {name}: {section}.{key}: {canonical_section[key]} -> {run_section[key]}")
            continue
        if name.endswith(".csv"):
            print(f"  {name}: measurement data differs from canonical (expected — network variance is part of each snapshot)")
            continue
        print(f"  {name}: differs from canonical (inspect run output)")
        consistent = False
    return consistent
