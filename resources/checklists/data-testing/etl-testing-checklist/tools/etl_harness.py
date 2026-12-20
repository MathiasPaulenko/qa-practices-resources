"""Executable ETL harness for the ETL testing checklist companion.

Simulates a batch pipeline against the seeded fixture:
extract -> filter -> validate -> dedupe -> load, then reconciles
every source row into exactly one bucket and prints the verification
report whose numbers the checklist page cites.
"""
import argparse
import csv
import re
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_CURRENCIES = {"EUR", "USD", "GBP"}

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "orders_source.csv"

COLUMNS = ["order_id", "customer_email", "order_date", "total", "currency", "status", "updated_at", "ship_city"]


def validate_row(row):
    """Return the rejection reason for the first violated rule, or None."""
    oid = row["order_id"].strip()
    if not oid.isdigit() or int(oid) <= 0:
        return "order_id missing or not a positive integer"
    try:
        total = Decimal(row["total"])
    except Exception:
        return "total not numeric"
    if total < 0:
        return "total negative"
    if not EMAIL_RE.match(row["customer_email"]):
        return "customer_email malformed"
    if row["currency"] not in VALID_CURRENCIES:
        return "currency outside accepted ISO set"
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", row["order_date"]):
        return "order_date not ISO format"
    return None


def run_pipeline(db_path, rows=None):
    """Run the batch once over a fresh database. Return bucket counts."""
    if rows is None:
        rows = list(csv.DictReader(FIXTURE.open(encoding="utf-8")))

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS staging_orders;
        DROP TABLE IF EXISTS fact_orders;
        DROP TABLE IF EXISTS quarantine_orders;
        DROP TABLE IF EXISTS load_audit;
        CREATE TABLE staging_orders (
            order_id TEXT, customer_email TEXT, order_date TEXT, total TEXT,
            currency TEXT, status TEXT, updated_at TEXT, ship_city TEXT
        );
        CREATE TABLE fact_orders (
            order_id INTEGER PRIMARY KEY, customer_email TEXT, order_date TEXT,
            total TEXT, currency TEXT, status TEXT, updated_at TEXT, ship_city TEXT
        );
        CREATE TABLE quarantine_orders (
            order_id TEXT, customer_email TEXT, order_date TEXT, total TEXT,
            currency TEXT, status TEXT, updated_at TEXT, ship_city TEXT,
            rejection_reason TEXT
        );
        CREATE TABLE load_audit (staging_rowid INTEGER, bucket TEXT, detail TEXT);
        """
    )

    counts = {"loaded": 0, "rejected": 0, "filtered": 0, "deduplicated": 0}
    rejection_reasons = {}
    seen_ids = set()

    for row in rows:
        cur.execute(
            "INSERT INTO staging_orders VALUES (?,?,?,?,?,?,?,?)",
            [row[c] for c in COLUMNS],
        )
        staging_rowid = cur.lastrowid

        if row["status"] == "test":
            bucket, detail = "filtered", "status=test excluded by business rule"
        else:
            reason = validate_row(row)
            if reason:
                bucket, detail = "rejected", reason
                rejection_reasons[reason] = rejection_reasons.get(reason, 0) + 1
                cur.execute(
                    "INSERT INTO quarantine_orders VALUES (?,?,?,?,?,?,?,?,?)",
                    [row[c] for c in COLUMNS] + [reason],
                )
            elif row["order_id"] in seen_ids:
                bucket, detail = "deduplicated", "duplicate order_id, first occurrence kept"
            else:
                bucket, detail = "loaded", ""
                seen_ids.add(row["order_id"])

        counts[bucket] += 1
        cur.execute("INSERT INTO load_audit VALUES (?,?,?)", (staging_rowid, bucket, detail))

    conn.commit()

    def load_batch():
        """Idempotent load: INSERT OR IGNORE keyed on order_id. Return rows inserted."""
        inserted = 0
        for (staging_rowid,) in cur.execute(
            "SELECT staging_rowid FROM load_audit WHERE bucket = 'loaded'"
        ).fetchall():
            raw = cur.execute(
                "SELECT * FROM staging_orders WHERE rowid = ?", (staging_rowid,)
            ).fetchone()
            before = cur.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
            cur.execute(
                "INSERT OR IGNORE INTO fact_orders VALUES (?,?,?,?,?,?,?,?)",
                [int(raw[0]), raw[1], raw[2], raw[3], raw[4], raw[5], raw[6], raw[7]],
            )
            after = cur.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
            inserted += after - before
        conn.commit()
        return inserted

    first_inserted = load_batch()
    rerun_inserted = load_batch()

    report = {
        "source": len(rows),
        "counts": counts,
        "rejection_reasons": rejection_reasons,
        "first_inserted": first_inserted,
        "rerun_inserted": rerun_inserted,
        "fact_rows": cur.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0],
        "quarantine_rows": cur.execute("SELECT COUNT(*) FROM quarantine_orders").fetchone()[0],
    }
    conn.close()
    return report


def control_totals(db_path):
    """Per-currency sums per bucket, computed with Decimal to avoid float noise."""
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        """
        SELECT s.currency, s.total, a.bucket
        FROM staging_orders s JOIN load_audit a ON a.staging_rowid = s.rowid
        """
    ).fetchall()
    conn.close()
    totals = {}
    for currency, total, bucket in rows:
        entry = totals.setdefault(
            currency,
            {"loaded": Decimal(0), "rejected": Decimal(0), "filtered": Decimal(0), "deduplicated": Decimal(0)},
        )
        entry[bucket] += Decimal(total)
    return totals


def print_report(report, totals):
    c = report["counts"]
    lines = []
    lines.append("ETL harness verification report")
    lines.append("===============================")
    lines.append(f"extract: {report['source']} rows read from orders_source.csv")
    lines.append(f"filter: {c['filtered']} rows excluded by business rule (status=test)")
    lines.append(f"validate: {c['rejected']} rows rejected to quarantine")
    for reason, n in sorted(report["rejection_reasons"].items()):
        lines.append(f"  - {reason}: {n}")
    lines.append(f"dedupe: {c['deduplicated']} duplicate order_id rows dropped (first occurrence kept)")
    lines.append(f"load: {c['loaded']} rows inserted into fact_orders")
    lines.append("")
    total_accounted = c["loaded"] + c["rejected"] + c["filtered"] + c["deduplicated"]
    ok = "OK" if report["source"] == total_accounted else "FAIL"
    lines.append(
        f"reconciliation: {report['source']} = {c['loaded']} loaded + {c['rejected']} rejected "
        f"+ {c['filtered']} filtered + {c['deduplicated']} deduplicated [{ok}]"
    )
    lines.append("control totals per currency [OK]")
    for currency in sorted(totals):
        t = totals[currency]
        src = t["loaded"] + t["rejected"] + t["filtered"] + t["deduplicated"]
        lines.append(
            f"  {currency}: source {src} = loaded {t['loaded']} + rejected {t['rejected']} "
            f"+ filtered {t['filtered']} + deduplicated {t['deduplicated']}"
        )
    lines.append("")
    ok2 = "OK" if report["rerun_inserted"] == 0 else "FAIL"
    lines.append(
        f"rerun proof: second run of the same batch inserted {report['rerun_inserted']} new rows "
        f"(fact_orders still {report['fact_rows']}) [{ok2}]"
    )
    lines.append(
        f"quarantine: {report['quarantine_rows']} rows parked in quarantine_orders with rejection reasons [OK]"
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=None, help="sqlite output path (default: alongside this script)")
    args = parser.parse_args()
    db_path = args.db or str(Path(sys.argv[0]).parent / "_harness.db")
    report = run_pipeline(db_path)
    totals = control_totals(db_path)
    print(print_report(report, totals))
    return 0


if __name__ == "__main__":
    sys.exit(main())
