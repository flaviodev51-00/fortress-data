from decimal import Decimal
from pathlib import Path

from fortress.data.ingestion.psc_eb import (
    load_psc_eb,
    parse_brazilian_decimal,
)

DATASET = Path("datasets/bronze/ministerio_defesa/exercito_psc_2017_2025.csv")


def test_parse_brazilian_decimal() -> None:
    assert parse_brazilian_decimal("10.419,20") == Decimal("10419.20")


def test_load_all_source_records() -> None:
    records = load_psc_eb(DATASET)
    assert len(records) == 6479


def test_financial_values_use_decimal() -> None:
    records = load_psc_eb(DATASET)
    assert all(isinstance(row["total_value"], Decimal) for row in records)


def test_preserve_non_numeric_workload() -> None:
    records = load_psc_eb(DATASET)

    unusual = [row for row in records if row["workload_raw"] in {"-", "18 meses", "24 meses"}]

    assert len(unusual) == 10
    assert all(row["workload_hours"] is None for row in unusual)


def test_preserve_original_workload_value() -> None:
    records = load_psc_eb(DATASET)

    months = [row for row in records if row["workload_raw"] == "18 meses"]

    assert len(months) == 1
    assert months[0]["workload_raw"] == "18 meses"
