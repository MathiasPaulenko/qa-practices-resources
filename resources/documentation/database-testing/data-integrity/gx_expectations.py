"""Great Expectations 1.25 validation for the lab's target orders table."""

import os
import sys

import great_expectations as gx

DEFAULT_CONNECTION = "postgresql+psycopg2://postgres:postgres@localhost:5432/integrity_lab"


def validate_target_orders(connection_string: str):
    """Validate the target.orders projection and return the GX result."""
    context = gx.get_context(mode="ephemeral")
    datasource = context.data_sources.add_postgres(
        name="integrity_lab",
        connection_string=connection_string,
    )
    asset = datasource.add_query_asset(
        name="target_orders",
        query=(
            "SELECT order_id, customer_id, total_cents, ordered_at "
            "FROM target.orders"
        ),
    )
    batch = asset.add_batch_definition_whole_table("whole").get_batch()

    suite = gx.ExpectationSuite(name="target_orders_integrity")
    suite = context.suites.add(suite)
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToNotBeNull(column="order_id")
    )
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToBeUnique(column="order_id")
    )
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToNotBeNull(column="customer_id")
    )
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToNotBeNull(column="total_cents")
    )
    return batch.validate(suite)


def summarize_results(results) -> list[str]:
    lines = []
    for result in results.results:
        status = "PASS" if result.success else "FAIL"
        expectation_type = result.expectation_config.type
        column = result.expectation_config.kwargs.get("column", "-")
        lines.append(f"{status} {expectation_type} column={column}")
    stats = results.statistics
    lines.append(
        "suite "
        + ("PASS" if results.success else "FAIL")
        + f" {stats['successful_expectations']}/{stats['evaluated_expectations']} expectations"
    )
    return lines


def main() -> int:
    connection_string = os.environ.get("GX_CONNECTION_STRING", DEFAULT_CONNECTION)
    results = validate_target_orders(connection_string)
    for line in summarize_results(results):
        print(line)
    return 0 if results.success else 1


if __name__ == "__main__":
    sys.exit(main())
