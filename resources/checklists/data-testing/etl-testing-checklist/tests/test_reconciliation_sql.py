"""Discrimination tests for the reconciliation SQL pack.

The pipeline tests prove the harness buckets rows correctly; these tests
prove the SQL pack itself catches silent data loss. The key invariant:
bucket counts come from the audit trail, so a pipeline that drops rows
without auditing them fails here even when the load output looks fine.
"""
import sqlite3
import sys
import tempfile
from pathlib import Path

import pytest

COMPANION_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(COMPANION_ROOT / "tools"))

from etl_harness import run_pipeline
from verify_reconciliation import split_queries

SQL_FILE = COMPANION_ROOT / "sql" / "reconciliation.sql"


@pytest.fixture()
def reconciled():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "warehouse.db")
        run_pipeline(db_path)
        conn = sqlite3.connect(db_path)
        queries = {title: q for title, q in split_queries(SQL_FILE.read_text(encoding="utf-8"))}
        yield conn, queries
        conn.close()


def _run(conn, queries, prefix):
    title = next(t for t in queries if t.startswith(prefix))
    cur = conn.execute(queries[title])
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def test_bucket_census_from_audit_trail(reconciled):
    """The census reads load_audit, so unaudited drops shrink it."""
    conn, queries = reconciled
    rows = _run(conn, queries, "1.")
    census = {r["bucket"]: r["rows"] for r in rows}
    assert census == {"loaded": 43, "rejected": 3, "filtered": 2, "deduplicated": 2}


def test_accounting_identity_fully_accounted(reconciled):
    conn, queries = reconciled
    rows = _run(conn, queries, "2.")
    assert rows[0]["source_rows"] == 50
    assert rows[0]["accounted_rows"] == 50
    assert rows[0]["fully_accounted"] == 1


def test_fact_matches_audit_crosscheck(reconciled):
    conn, queries = reconciled
    rows = _run(conn, queries, "4.")
    assert rows[0]["fact_rows"] == 43
    assert rows[0]["fact_matches_audit"] == 1


def test_control_totals_cover_every_staged_row(reconciled):
    """Per currency, bucket totals must add back to the source total — the
    property that breaks when rows vanish from the audit trail."""
    conn, queries = reconciled
    rows = _run(conn, queries, "3.")
    for r in rows:
        assert round(r["loaded_total"] + r["rejected_total"] + r["filtered_total"] + r["deduplicated_total"], 2) == round(r["source_total"], 2)


def test_quarantine_reasons_visible(reconciled):
    conn, queries = reconciled
    rows = _run(conn, queries, "5.")
    reasons = {r["rejection_reason"]: r["rows"] for r in rows}
    assert len(reasons) == 3
    assert all(n == 1 for n in reasons.values())
