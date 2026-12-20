"""Negative drill: rows dropped without an audit record break the reconciliation identity.

Applies a sabotage to an in-memory copy of tools/etl_harness.py — the original
is never touched. The mutated pipeline skips the audit insert for deduplicated
rows, which is the classic silent data loss: the load still produces 43 fact
rows and everything looks fine, but two source rows vanish from the accounting
and the reconciliation identity breaks. That break is what you alert on in
production — and the proof that the reconciliation math actually catches loss.
"""
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MUTATION_NEEDLE = 'cur.execute("INSERT INTO load_audit VALUES (?,?,?)", (staging_rowid, bucket, detail))'


def mutated_harness_source() -> str:
    original = (Path(__file__).resolve().parent / "etl_harness.py").read_text(encoding="utf-8")
    mutated = original.replace(
        MUTATION_NEEDLE,
        f'if bucket != "deduplicated":\n            {MUTATION_NEEDLE}',
    )
    if mutated == original:
        raise SystemExit("sabotage for the silent-drop drill did not apply; the mutation is stale")
    return mutated


def run_drill() -> None:
    # the exec'd copy pretends to live at the original path so its fixture lookup resolves
    ns = {"__name__": "mutated_harness", "__file__": str(Path(__file__).resolve().parent / "etl_harness.py")}
    exec(mutated_harness_source(), ns)
    with tempfile.TemporaryDirectory() as td:
        db = str(Path(td) / "w.db")
        report = ns["run_pipeline"](db)
        conn = sqlite3.connect(db)
        src = conn.execute("SELECT COUNT(*) FROM staging_orders").fetchone()[0]
        acc = conn.execute("SELECT COUNT(*) FROM load_audit").fetchone()[0]
        conn.close()

    print("sabotaged pipeline run: deduplicated rows dropped without audit record")
    print(f"staging rows: {src}")
    print(f"accounted rows: {acc}")
    print(f"unaccounted rows: {src - acc}")
    print(f"reconciliation identity: {'BROKEN' if src != acc else 'holds'}")
    print(f"fact_orders rows: {report['fact_rows']} (the load itself looks fine)")


if __name__ == "__main__":
    run_drill()
