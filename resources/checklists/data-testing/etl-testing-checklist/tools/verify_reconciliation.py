"""Run the pipeline, then execute every query in sql/reconciliation.sql
against the resulting warehouse and print the results deterministically.
"""
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from etl_harness import run_pipeline

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "reconciliation.sql"


def split_queries(sql_text):
    """Split the pack into (comment_title, query) pairs."""
    blocks = []
    current_comment = None
    current_lines = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") and stripped[2:].strip() and stripped[2:].strip()[0].isdigit():
            if current_lines:
                blocks.append((current_comment, "\n".join(current_lines).strip()))
                current_lines = []
            current_comment = stripped[2:].strip()
        elif stripped and not stripped.startswith("--"):
            current_lines.append(line)
    if current_lines:
        blocks.append((current_comment, "\n".join(current_lines).strip()))
    return [(c, q.rstrip().rstrip(";")) for c, q in blocks if q.strip()]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "warehouse.db")
        run_pipeline(db_path)

        conn = sqlite3.connect(db_path)
        sql_text = SQL_FILE.read_text(encoding="utf-8")
        print("reconciliation.sql execution report")
        print("===================================")
        for title, query in split_queries(sql_text):
            print(f"\n[{title}]")
            cur = conn.execute(query)
            cols = [d[0] for d in cur.description]
            print(" | ".join(cols))
            for row in cur.fetchall():
                print(" | ".join(str(v) for v in row))
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
