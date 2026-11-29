"""Reconcile PostgreSQL Gold aggregations against Silver source records."""

from typing import Any

DIMENSIONS = {
    "annual": ("year", "gold.psc_eb_annual_analysis", "year"),
    "state": ("state", "gold.psc_eb_state_analysis", "state"),
    "organization": (
        "military_organization",
        "gold.psc_eb_organization_analysis",
        "military_organization",
    ),
}


def build_check_sql(
    silver_dimension: str,
    gold_table: str,
    gold_dimension: str,
) -> str:
    """Build a bidirectional comparison between Silver and Gold groups."""

    columns = """
        dimension_key,
        record_count,
        personnel_total,
        financial_total,
        duplicate_records,
        zero_personnel_records
    """

    return f"""
        WITH expected AS (
            SELECT
                {silver_dimension} AS dimension_key,
                COUNT(*) AS record_count,
                COALESCE(SUM(personnel_count), 0) AS personnel_total,
                COALESCE(SUM(total_value), 0) AS financial_total,
                COUNT(*) FILTER (
                    WHERE is_exact_duplicate
                ) AS duplicate_records,
                COUNT(*) FILTER (
                    WHERE personnel_count = 0
                ) AS zero_personnel_records
            FROM silver.psc_eb_records
            GROUP BY {silver_dimension}
        ),
        actual AS (
            SELECT
                {gold_dimension} AS dimension_key,
                record_count,
                personnel_total,
                financial_total,
                duplicate_records,
                zero_personnel_records
            FROM {gold_table}
        ),
        differences AS (
            (
                SELECT {columns} FROM expected
                EXCEPT
                SELECT {columns} FROM actual
            )
            UNION ALL
            (
                SELECT {columns} FROM actual
                EXCEPT
                SELECT {columns} FROM expected
            )
        )
        SELECT COUNT(*) FROM differences
    """


CHECKS = {name: build_check_sql(*configuration) for name, configuration in DIMENSIONS.items()}


def reconcile_postgres(connection: Any) -> dict:
    """Compare every Gold aggregation with its Silver source grouping."""

    source_records = connection.execute("SELECT COUNT(*) FROM silver.psc_eb_records").fetchone()[0]

    if source_records == 0:
        raise ValueError("Silver PostgreSQL table is empty.")

    checks = {}

    for name, query in CHECKS.items():
        mismatches = connection.execute(query).fetchone()[0]
        checks[name] = {
            "status": "PASS" if mismatches == 0 else "FAIL",
            "mismatches": mismatches,
        }

    passed = sum(result["status"] == "PASS" for result in checks.values())

    return {
        "dataset": "PSC-EB",
        "status": "PASS" if passed == len(checks) else "FAIL",
        "source_records": source_records,
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
    }
