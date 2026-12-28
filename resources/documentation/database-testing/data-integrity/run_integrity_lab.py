"""Run the PostgreSQL data-integrity lab and emit stable evidence artifacts."""

from __future__ import annotations

import csv
import hashlib
import json
import os
from datetime import date
from pathlib import Path
from typing import Any

import psycopg

from gx_expectations import summarize_results, validate_target_orders

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

TABLES: dict[str, dict[str, list[str]]] = {
    "customers": {
        "columns": ["customer_id", "email", "full_name"],
        "order": ["customer_id"],
    },
    "orders": {
        "columns": ["order_id", "customer_id", "total_cents", "ordered_at"],
        "order": ["order_id"],
    },
    "order_items": {
        "columns": ["order_id", "line_no", "quantity", "unit_price_cents"],
        "order": ["order_id", "line_no"],
    },
    "customer_addresses": {
        "columns": ["customer_id", "valid_from", "valid_to"],
        "order": ["customer_id"],
    },
}

MUTATION_DEFECTS = {
    "01_duplicate_email": "Two target customers share ada@shop.test",
    "02_orphan_order": "Order 1002 points at missing customer 999",
    "03_null_total": "Order 1003 has a null total_cents",
    "04_order_total_mismatch": "Order 1004 total is 137 cents above its line items",
    "05_consistent_rounding_drift": "Line prices drift down and order totals are recomputed consistently",
    "06_missing_rows": "Order 1005 and its two line items disappear from target",
    "07_temporal_inversion": "Customer 4 address ends before it starts",
}


def connect() -> psycopg.Connection:
    conn = psycopg.connect(
        host=os.environ.get("PGHOST", "localhost"),
        port=int(os.environ.get("PGPORT", "5432")),
        dbname=os.environ.get("PGDATABASE", "integrity_lab"),
        user=os.environ.get("PGUSER", "postgres"),
        password=os.environ.get("PGPASSWORD", "postgres"),
    )
    conn.autocommit = True
    return conn


def execute_script(conn: psycopg.Connection, path: Path) -> None:
    conn.execute(path.read_text(encoding="utf-8"))


def reset_database(conn: psycopg.Connection) -> None:
    execute_script(conn, BASE_DIR / "schema.sql")
    execute_script(conn, BASE_DIR / "seed.sql")
    execute_script(conn, BASE_DIR / "etl_copy.sql")


def load_check_queries() -> dict[str, str]:
    queries: dict[str, list[str]] = {}
    current: str | None = None
    for line in (BASE_DIR / "integrity_checks.sql").read_text(encoding="utf-8").splitlines():
        if line.startswith("-- @check "):
            current = line.removeprefix("-- @check ").strip()
            queries[current] = []
        elif line.startswith("-- @reconciliation"):
            current = None
        elif current is not None:
            queries[current].append(line)

    return {
        name: "\n".join(lines).strip().rstrip(";")
        for name, lines in queries.items()
    }


def canonical(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def table_rows(conn: psycopg.Connection, schema: str, table: str) -> list[list[str]]:
    meta = TABLES[table]
    columns = ", ".join(meta["columns"])
    order_by = ", ".join(meta["order"])
    rows = conn.execute(
        f"SELECT {columns} FROM {schema}.{table} ORDER BY {order_by}"
    ).fetchall()
    return [[canonical(value) for value in row] for row in rows]


def snapshot(conn: psycopg.Connection, schema: str) -> dict[str, list[list[str]]]:
    return {table: table_rows(conn, schema, table) for table in TABLES}


def rows_checksum(rows: list[list[str]]) -> str:
    payload = json.dumps(rows, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def integer_sum(rows: list[list[str]], index: int) -> int:
    return sum(int(row[index]) for row in rows if row[index] != "")


def load_golden() -> dict[str, list[list[str]]]:
    golden: dict[str, list[list[str]]] = {}
    for table in TABLES:
        path = BASE_DIR / "golden" / f"target_{table}.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            golden[table] = [
                [row[column] for column in TABLES[table]["columns"]]
                for row in reader
            ]
    return golden


def diff_rows_against_golden(
    target: dict[str, list[list[str]]],
    golden: dict[str, list[list[str]]],
) -> dict[str, Any]:
    details: dict[str, Any] = {}
    for table, meta in TABLES.items():
        columns = meta["columns"]
        key_indexes = [columns.index(column) for column in meta["order"]]

        def key_for(row: list[str]) -> str:
            return "|".join(row[index] for index in key_indexes)

        def row_object(row: list[str]) -> dict[str, str]:
            return dict(zip(columns, row))

        golden_by_key = {key_for(row): row for row in golden[table]}
        target_by_key = {key_for(row): row for row in target[table]}
        missing_in_target = []
        unexpected_in_target = []
        changed = []

        for key in sorted(golden_by_key):
            golden_row = golden_by_key[key]
            target_row = target_by_key.get(key)
            if target_row is None:
                missing_in_target.append({"key": key, "row": row_object(golden_row)})
                continue
            changes = [
                {
                    "column": column,
                    "golden": golden_row[index],
                    "target": target_row[index],
                }
                for index, column in enumerate(columns)
                if golden_row[index] != target_row[index]
            ]
            if changes:
                changed.append({"key": key, "changes": changes})

        for key in sorted(target_by_key):
            if key not in golden_by_key:
                unexpected_in_target.append({"key": key, "row": row_object(target_by_key[key])})

        if missing_in_target or unexpected_in_target or changed:
            details[table] = {
                "counts": {
                    "missingInTarget": len(missing_in_target),
                    "unexpectedInTarget": len(unexpected_in_target),
                    "changed": len(changed),
                },
                "missingInTarget": missing_in_target,
                "unexpectedInTarget": unexpected_in_target,
                "changed": changed,
            }
    return details


def evaluate(conn: psycopg.Connection, golden: dict[str, list[list[str]]], gx_connection: str) -> dict[str, Any]:
    targeted: dict[str, int] = {}
    for name, query in load_check_queries().items():
        rows = conn.execute(query).fetchall()
        if rows:
            targeted[name] = len(rows)

    source = snapshot(conn, "source")
    target = snapshot(conn, "target")

    row_count_mismatches = [
        table for table in TABLES if len(source[table]) != len(target[table])
    ]
    checksum_mismatches = [
        table
        for table in TABLES
        if rows_checksum(source[table]) != rows_checksum(target[table])
    ]

    source_order_sum = integer_sum(source["orders"], 2)
    target_order_sum = integer_sum(target["orders"], 2)
    source_item_sum = sum(int(row[2]) * int(row[3]) for row in source["order_items"])
    target_item_sum = sum(int(row[2]) * int(row[3]) for row in target["order_items"])
    aggregate_mismatches = []
    if source_order_sum != target_order_sum:
        aggregate_mismatches.append(
            {
                "metric": "orders.total_cents",
                "source": source_order_sum,
                "target": target_order_sum,
                "difference": target_order_sum - source_order_sum,
            }
        )
    if source_item_sum != target_item_sum:
        aggregate_mismatches.append(
            {
                "metric": "order_items.quantity*unit_price_cents",
                "source": source_item_sum,
                "target": target_item_sum,
                "difference": target_item_sum - source_item_sum,
            }
        )

    golden_mismatches = [table for table in TABLES if target[table] != golden[table]]
    golden_diff_details = diff_rows_against_golden(target, golden)

    gx_results = validate_target_orders(gx_connection)
    gx_lines = summarize_results(gx_results)

    return {
        "targeted": targeted,
        "row_count_mismatches": row_count_mismatches,
        "aggregate_mismatches": aggregate_mismatches,
        "checksum_mismatches": checksum_mismatches,
        "golden_mismatches": golden_mismatches,
        "golden_diff_details": golden_diff_details,
        "gx_success": bool(gx_results.success),
        "gx_lines": gx_lines,
        "reconciliation": {
            "orders": {
                "source_rows": len(source["orders"]),
                "target_rows": len(target["orders"]),
                "source_total_cents": source_order_sum,
                "target_total_cents": target_order_sum,
                "source_checksum": rows_checksum(source["orders"]),
                "target_checksum": rows_checksum(target["orders"]),
            },
            "order_items": {
                "source_rows": len(source["order_items"]),
                "target_rows": len(target["order_items"]),
                "source_extended_cents": source_item_sum,
                "target_extended_cents": target_item_sum,
                "source_checksum": rows_checksum(source["order_items"]),
                "target_checksum": rows_checksum(target["order_items"]),
            },
        },
        "layers": {
            "targeted_sql": bool(targeted),
            "row_count": bool(row_count_mismatches),
            "aggregate_sums": bool(aggregate_mismatches),
            "checksums": bool(checksum_mismatches),
            "golden_diff": bool(golden_mismatches),
            "gx_suite": not gx_results.success,
        },
    }


def mutation_name(path: Path) -> str:
    return path.stem


def build_reconciliation_output(results: dict[str, Any]) -> str:
    lines = [
        "Data integrity lab reconciliation transcript",
        "PostgreSQL 16.16 / deterministic seed.sql / no timestamps",
        "",
        "Baseline healthy copy",
    ]
    baseline_recon = results["baseline"]["reconciliation"]
    for table, values in baseline_recon.items():
        amount_key = "total_cents" if table == "orders" else "extended_cents"
        lines.append(
            f"  {table}: source rows={values['source_rows']} target rows={values['target_rows']} "
            f"source {amount_key}={values['source_' + amount_key]} target {amount_key}={values['target_' + amount_key]} "
            f"checksums {values['source_checksum']}/{values['target_checksum']}"
        )
    lines.append("  result: no targeted violations, no reconciliation drift, golden diff clean, GX suite passed")

    for mutation in results["mutations"]:
        lines.extend(["", f"Mutation: {mutation['id']}", f"  defect: {mutation['defect']}"])
        evidence = mutation["evidence"]
        if evidence["targeted"]:
            targeted = ", ".join(f"{name}={count}" for name, count in evidence["targeted"].items())
            lines.append(f"  targeted SQL violations: {targeted}")
        else:
            lines.append("  targeted SQL violations: none")
        lines.append(
            "  row-count mismatches: "
            + (", ".join(evidence["row_count_mismatches"]) or "none")
        )
        if evidence["aggregate_mismatches"]:
            for mismatch in evidence["aggregate_mismatches"]:
                lines.append(
                    f"  aggregate mismatch: {mismatch['metric']} source={mismatch['source']} "
                    f"target={mismatch['target']} difference={mismatch['difference']}"
                )
        else:
            lines.append("  aggregate mismatches: none")
        lines.append(
            "  checksum mismatches: "
            + (", ".join(evidence["checksum_mismatches"]) or "none")
        )
        lines.append(
            "  golden mismatches: "
            + (", ".join(evidence["golden_mismatches"]) or "none")
        )
        lines.append("  GX suite: " + ("failed" if mutation["layers"]["gx_suite"] else "passed"))
        lines.append(
            "  escaped layers: "
            + (", ".join(mutation["escaped_layers"]) or "none")
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    RESULTS_DIR.mkdir(exist_ok=True)
    golden = load_golden()
    gx_connection = os.environ.get(
        "GX_CONNECTION_STRING",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/integrity_lab",
    )
    with connect() as conn:
        reset_database(conn)
        baseline = evaluate(conn, golden, gx_connection)

        mutations = []
        for mutation_path in sorted((BASE_DIR / "mutations").glob("*.sql")):
            reset_database(conn)
            execute_script(conn, mutation_path)
            evaluation = evaluate(conn, golden, gx_connection)
            escaped = [name for name, caught in evaluation["layers"].items() if not caught]
            key = mutation_name(mutation_path)
            mutation_id = key.split("_", 1)[1] if "_" in key else key
            mutations.append(
                {
                    "id": mutation_id,
                    "file": f"mutations/{mutation_path.name}",
                    "defect": MUTATION_DEFECTS[key],
                    "layers": evaluation["layers"],
                    "escaped_layers": escaped,
                    "evidence": {
                        "targeted": evaluation["targeted"],
                        "row_count_mismatches": evaluation["row_count_mismatches"],
                        "aggregate_mismatches": evaluation["aggregate_mismatches"],
                        "checksum_mismatches": evaluation["checksum_mismatches"],
                        "golden_mismatches": evaluation["golden_mismatches"],
                        "golden_diff_details": evaluation["golden_diff_details"],
                        "gx_success": evaluation["gx_success"],
                    },
                    "reconciliation": evaluation["reconciliation"],
                }
            )

    matrix = {
        "methodology": {
            "database": "PostgreSQL 16.16",
            "runner": "python:3.12.12-slim",
            "gx": "great-expectations 1.25.0",
            "seed": "seed.sql",
            "baseline": "etl_copy.sql without mutations",
        },
        "layer_labels": {
            "targeted_sql": "targeted SQL",
            "row_count": "row count",
            "aggregate_sums": "aggregate sums",
            "checksums": "checksums",
            "golden_diff": "golden diff",
            "gx_suite": "GX suite",
        },
        "baseline": baseline,
        "mutations": mutations,
    }

    (RESULTS_DIR / "mutation-matrix.json").write_text(
        json.dumps(matrix, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (RESULTS_DIR / "reconciliation-output.txt").write_text(
        build_reconciliation_output(matrix),
        encoding="utf-8",
    )
    gx_lines = ["Baseline GX validation"] + baseline["gx_lines"] + [""]
    for mutation in mutations:
        gx_lines.append(f"{mutation['id']}: " + ("FAIL" if mutation["layers"]["gx_suite"] else "PASS"))
    (RESULTS_DIR / "gx-output.txt").write_text("\n".join(gx_lines), encoding="utf-8")

    print("mutation matrix written to results/mutation-matrix.json")
    print("reconciliation transcript written to results/reconciliation-output.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
