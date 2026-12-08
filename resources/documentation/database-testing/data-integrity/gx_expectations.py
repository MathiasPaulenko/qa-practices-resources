"""Validate the orders table with Great Expectations 1.x (tested on 1.25.0).

Uses the fluent datasource API — context.data_sources plus a batch
definition. The old 0.x style ``context.get_batch(batch_kwargs=...)`` was
removed in GX 1.0 and will not run.

Set the connection string via GX_CONNECTION_STRING, e.g.::

    export GX_CONNECTION_STRING="postgresql+psycopg2://user:password@localhost:5432/warehouse"
    python gx_expectations.py
"""

import os
import sys

import great_expectations as gx

CONNECTION_STRING = os.environ.get(
    "GX_CONNECTION_STRING",
    "postgresql+psycopg2://user:password@localhost:5432/warehouse",
)


def main() -> int:
    context = gx.get_context(mode="ephemeral")
    datasource = context.data_sources.add_sql(
        name="warehouse",
        connection_string=CONNECTION_STRING,
    )
    asset = datasource.add_table_asset(name="orders", table_name="orders")
    batch = asset.add_batch_definition_whole_table("orders_full").get_batch()

    results = batch.validate(
        expect=[
            gx.expectations.ExpectColumnValuesToNotBeNull(column="order_id"),
            gx.expectations.ExpectColumnValuesToBeUnique(column="order_id"),
            gx.expectations.ExpectColumnPairValuesToBeEqual(
                column_A="total", column_B="calculated_total"
            ),
        ]
    )

    for result in results.results:
        status = "PASS" if result.success else "FAIL"
        print(f"{status} {result.expectation_config.type}")

    return 0 if results.success else 1


if __name__ == "__main__":
    sys.exit(main())
