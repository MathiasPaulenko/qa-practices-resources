"""Great Expectations 1.x validation gate for the orders extract.

Runs the row-level contract against the seeded fixture and reports
which defects the gate catches. The checklist page cites this output;
the seeded defects MUST make the expectations fail — a green run here
means the fixture or the gate drifted.
"""
import sys
from pathlib import Path

import great_expectations as gx
import pandas as pd
from great_expectations import expectations as gxe

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "orders_source.csv"

RULES = [
    ("order_id unique", lambda: gxe.ExpectColumnValuesToBeUnique(column="order_id")),
    ("order_id positive integer", lambda: gxe.ExpectColumnValuesToMatchRegex(column="order_id", regex=r"^[1-9]\d*$")),
    ("total non-negative numeric", lambda: gxe.ExpectColumnValuesToMatchRegex(column="total", regex=r"^\d+(\.\d{1,2})?$")),
    ("customer_email well-formed", lambda: gxe.ExpectColumnValuesToMatchRegex(column="customer_email", regex=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")),
    ("currency in ISO set", lambda: gxe.ExpectColumnValuesToBeInSet(column="currency", value_set=["EUR", "USD", "GBP"])),
    ("order_date ISO format", lambda: gxe.ExpectColumnValuesToMatchRegex(column="order_date", regex=r"^\d{4}-\d{2}-\d{2}$")),
]


# The wiring below is cited byte-verbatim by the checklist page — if you
# restructure it, update the page in the same commit.
context = gx.get_context(mode="ephemeral")
data_source = context.data_sources.add_pandas("orders_src")
data_asset = data_source.add_dataframe_asset("orders")
batch_definition = data_asset.add_batch_definition_whole_dataframe("batch_def")


def run_validation(df=None):
    if df is None:
        # dtype=str + fillna('') mirrors what a raw extract looks like: everything
        # is text until the pipeline casts it, and nulls arrive as empty fields.
        df = pd.read_csv(FIXTURE, dtype=str).fillna("")
    batch = batch_definition.get_batch(batch_parameters={"dataframe": df})

    results = []
    for label, make_expectation in RULES:
        result = batch.validate(make_expectation())
        unexpected = result.result.get("unexpected_count", 0)
        samples = result.result.get("partial_unexpected_list") or []
        results.append(
            {
                "label": label,
                "success": result.success,
                "unexpected_count": unexpected,
                "samples": [str(s) for s in samples[:3]],
            }
        )
    return results


def format_report(results):
    lines = []
    lines.append("GX validation gate report (fixture with seeded defects)")
    lines.append("=======================================================")
    caught = 0
    for r in results:
        verdict = "PASS" if r["success"] else f"FAIL - {r['unexpected_count']} violating rows"
        lines.append(f"{r['label']}: {verdict}")
        if not r["success"]:
            caught += r["unexpected_count"]
            lines.append(f"  sample violating values: {r['samples']}")
    lines.append("")
    lines.append(f"gate outcome: {caught} violating rows caught across {len(results)} expectations")
    return "\n".join(lines)


def main():
    results = run_validation()
    print(format_report(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
