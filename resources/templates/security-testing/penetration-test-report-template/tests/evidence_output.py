"""Reproduction-vs-canonical output discipline for the evidence writers of this companion.

Default reproduction runs write into runs/<timestamp>/evidence and print a
comparison against the versioned canonical evidence; overwriting evidence/ is a
maintenance operation gated behind the explicit --write-canonical flag (or the
same-named pytest option for test-suite writers).
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "evidence"


_RUN_STAMP: str | None = None


def run_stamp() -> str:
    # one stamp per process: several writers in the same run share one run directory
    global _RUN_STAMP
    if _RUN_STAMP is None:
        _RUN_STAMP = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    return _RUN_STAMP


def run_evidence_dir() -> Path:
    return ROOT / "runs" / run_stamp() / "evidence"


def resolve_evidence_dir(write_canonical: bool) -> Path:
    target = CANONICAL if write_canonical else run_evidence_dir()
    target.mkdir(parents=True, exist_ok=True)
    return target


def _normalized(path: Path) -> str:
    # git may materialize CRLF in the working tree, which is not evidence drift
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def compare_with_canonical(out_dir: Path, names: list[str]) -> bool:
    """Print the reproduction-vs-canonical comparison for the files just written."""
    if out_dir == CANONICAL:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
        return True
    print()
    print(f"reproduction written under {out_dir.relative_to(ROOT)} — canonical evidence untouched")
    print("comparison vs canonical evidence:")
    consistent = True
    for name in sorted(names):
        run_file = out_dir / name
        canonical_file = CANONICAL / name
        if not run_file.exists() or not canonical_file.exists():
            print(f"  {name}: {'missing in reproduction' if canonical_file.exists() else 'no canonical counterpart'}")
            consistent = False
            continue
        if run_file.read_bytes() == canonical_file.read_bytes():
            print(f"  {name}: byte-identical to canonical")
        elif _normalized(run_file) == _normalized(canonical_file):
            print(f"  {name}: identical to canonical up to line endings")
        elif name.endswith((".json", ".csv", ".txt")):
            print(f"  {name}: measurement data differs from canonical (timing varies per machine; compare medians, not bytes)")
        else:
            print(f"  {name}: differs from canonical (inspect run output)")
            consistent = False
    return consistent

def resolve_subdir(name: str, write_canonical: bool) -> Path:
    """Same discipline for non-evidence canonical outputs such as artifacts/ or outputs/."""
    target = ROOT / name if write_canonical else ROOT / "runs" / run_stamp() / name
    target.mkdir(parents=True, exist_ok=True)
    return target


def compare_in_dir(out_dir: Path, canonical_dir: Path, names) -> bool:
    """Compare artifacts against an arbitrary canonical directory."""
    if out_dir == canonical_dir:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")
        return True
    print()
    print(f"reproduction written under {out_dir.relative_to(ROOT)} — canonical evidence untouched")
    print("comparison vs canonical evidence:")
    consistent = True
    for name in sorted(names):
        run_file = out_dir / name
        canonical_file = canonical_dir / name
        if not run_file.exists() or not canonical_file.exists():
            print(f"  {name}: {'missing in reproduction' if canonical_file.exists() else 'no canonical counterpart'}")
            consistent = False
            continue
        if run_file.read_bytes() == canonical_file.read_bytes():
            print(f"  {name}: byte-identical to canonical")
        elif _normalized(run_file) == _normalized(canonical_file):
            print(f"  {name}: identical to canonical up to line endings")
        elif name.endswith((".json", ".csv", ".txt")):
            print(f"  {name}: measurement data differs from canonical (timing varies per machine; compare key fields, not bytes)")
        else:
            print(f"  {name}: differs from canonical (inspect run output)")
            consistent = False
    return consistent


ENVIRONMENT_KEYS = {"capturedat", "measuredat", "generatedat", "os", "nodeversion", "pythonversion", "playwrightversion", "chromiumversion", "sha256", "sizebytes", "durationseconds", "framecount", "avgframerate"}


def flatten_leaves(value, prefix="", out=None):
    if out is None:
        out = {}
    if isinstance(value, list):
        out[prefix + "#length"] = len(value)
        return out
    if isinstance(value, dict):
        for key, item in value.items():
            flatten_leaves(item, f"{prefix}.{key}" if prefix else key, out)
        return out
    out[prefix] = value
    return out


def compare_json_leaves(run_file: Path, canonical_file: Path, label: str) -> bool:
    """Compare two JSON artifacts leaf by leaf; environment/provenance keys are informational."""
    import json

    run = flatten_leaves(json.loads(run_file.read_text(encoding="utf-8")))
    canonical = flatten_leaves(json.loads(canonical_file.read_text(encoding="utf-8")))
    significant = []
    environmental = []
    matching = 0
    for key in sorted(set(run) | set(canonical)):
        leaf = key.split(".")[-1].replace("#length", "").lower()
        env = leaf in ENVIRONMENT_KEYS or "sha256" in leaf or "version" in leaf
        if key not in run or key not in canonical:
            (environmental if env else significant).append(f"{key}: only in {'reproduction' if key in run else 'canonical'}")
            continue
        if run[key] == canonical[key]:
            matching += 1
            continue
        detail = f"{canonical[key]!r} -> {run[key]!r}"
        (environmental if env else significant).append(f"{key}: {detail}")
    print(f"  {label}: {matching} invariant fields match")
    for line in significant:
        print(f"    differs: {line}")
    for line in environmental:
        print(f"    [environment] {line}")
    return not significant

