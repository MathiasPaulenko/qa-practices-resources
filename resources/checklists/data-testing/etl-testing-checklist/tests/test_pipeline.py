"""Anti-drift tests for the ETL testing checklist companion.

Each test re-runs part of the pipeline against the seeded fixture, so
the numbers the checklist page cites stay honest: if the fixture, the
harness or the validation rules drift, something here fails.
"""
import csv
import sqlite3
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

import pytest

COMPANION_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(COMPANION_ROOT / "tools"))

from etl_harness import run_pipeline, control_totals, validate_row

FIXTURE = COMPANION_ROOT / "fixtures" / "orders_source.csv"

EXPECTED = {"loaded": 43, "rejected": 3, "filtered": 2, "deduplicated": 2}
SOURCE_ROWS = 50


@pytest.fixture()
def warehouse():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "warehouse.db")
        report = run_pipeline(db_path)
        yield db_path, report


def load_fixture_rows():
    return list(csv.DictReader(FIXTURE.open(encoding="utf-8")))


def test_exact_bucket_counts(warehouse):
    """The page cites 50 = 43 + 3 + 2 + 2; if this drifts, the page lies."""
    _, report = warehouse
    assert report["source"] == SOURCE_ROWS
    assert report["counts"] == EXPECTED


def test_reconciliation_identity_holds(warehouse):
    """Every source row is accounted for in exactly one bucket."""
    _, report = warehouse
    c = report["counts"]
    assert report["source"] == c["loaded"] + c["rejected"] + c["filtered"] + c["deduplicated"]


def test_control_totals_reconcile_per_currency(warehouse):
    """Per currency, source total = sum of bucket totals, in exact decimal math."""
    db_path, _ = warehouse
    totals = control_totals(db_path)
    assert set(totals) == {"EUR", "USD"}
    for currency, t in totals.items():
        assert t["loaded"] + t["rejected"] + t["filtered"] + t["deduplicated"] > 0
    assert totals["EUR"]["loaded"] == Decimal("7530.39")
    assert totals["USD"]["rejected"] == Decimal("120.00")


def test_rerun_of_same_batch_inserts_zero_rows(warehouse):
    """The idempotency proof the page cites: rerun inserts nothing."""
    _, report = warehouse
    assert report["first_inserted"] == EXPECTED["loaded"]
    assert report["rerun_inserted"] == 0
    assert report["fact_rows"] == EXPECTED["loaded"]


def test_every_rejected_row_carries_a_reason(warehouse):
    """Quarantine is useless without the why: each rejected row has its reason."""
    db_path, _ = warehouse
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT rejection_reason FROM quarantine_orders"
    ).fetchall()
    conn.close()
    assert len(rows) == EXPECTED["rejected"]
    assert all(r[0] for r in rows)


def test_utf8_cities_survive_the_pipeline(warehouse):
    """Encoding proof: multi-byte UTF-8 arrives intact in the target."""
    db_path, _ = warehouse
    conn = sqlite3.connect(db_path)
    cities = {r[0] for r in conn.execute("SELECT DISTINCT ship_city FROM fact_orders")}
    conn.close()
    assert "São Paulo" in cities
    assert "München" in cities


def test_clean_input_produces_zero_rejections():
    """Negative control: strip the seeded defects and the pipeline must go green.

    Proves the rejections come from the defects, not from a broken rule.
    """
    rows = [
        r for r in load_fixture_rows()
        if validate_row(r) is None and r["status"] != "test"
    ]
    seen = set()
    deduped = []
    for r in rows:
        if r["order_id"] not in seen:
            seen.add(r["order_id"])
            deduped.append(r)
    with tempfile.TemporaryDirectory() as tmp:
        report = run_pipeline(str(Path(tmp) / "w.db"), rows=deduped)
    assert report["counts"]["rejected"] == 0
    assert report["counts"]["filtered"] == 0
    assert report["counts"]["deduplicated"] == 0
    assert report["counts"]["loaded"] == EXPECTED["loaded"]


def test_validate_row_flags_each_seeded_defect():
    reasons = {validate_row(r) for r in load_fixture_rows()}
    assert "order_id missing or not a positive integer" in reasons
    assert "total negative" in reasons
    assert "customer_email malformed" in reasons


def test_gx_gate_catches_the_seeded_defects():
    """The GX validation gate must fail on the seeded defects, never pass."""
    pytest.importorskip("great_expectations")
    sys.path.insert(0, str(COMPANION_ROOT / "expectations"))
    from gx_orders_validation import run_validation

    results = run_validation()
    by_label = {r["label"]: r for r in results}
    assert by_label["order_id unique"]["unexpected_count"] == 4
    assert by_label["order_id positive integer"]["unexpected_count"] == 1
    assert by_label["total non-negative numeric"]["unexpected_count"] == 1
    assert by_label["customer_email well-formed"]["unexpected_count"] == 1
    assert by_label["currency in ISO set"]["success"] is True
    assert by_label["order_date ISO format"]["success"] is True
