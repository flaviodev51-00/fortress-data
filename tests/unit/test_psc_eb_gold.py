from decimal import Decimal

from fortress.data.pipelines.psc_eb_gold import aggregate


def test_aggregate_sums_financial_values() -> None:
    records = [
        {
            "year": "2024",
            "personnel_count": "10",
            "total_value": "1000.00",
            "is_exact_duplicate": "False",
        },
        {
            "year": "2024",
            "personnel_count": "20",
            "total_value": "3000.00",
            "is_exact_duplicate": "False",
        },
    ]

    result = aggregate(records, "year")

    assert len(result) == 1
    assert result[0]["record_count"] == 2
    assert Decimal(result[0]["financial_total"]) == Decimal("4000.00")
    assert result[0]["personnel_total"] == 30


def test_aggregate_calculates_cost_per_participant() -> None:
    records = [
        {
            "state": "PE",
            "personnel_count": "10",
            "total_value": "1500.00",
            "is_exact_duplicate": "False",
        }
    ]

    result = aggregate(records, "state")

    assert result[0]["cost_per_participant"] == "150.00"


def test_aggregate_preserves_duplicate_flags() -> None:
    records = [
        {
            "year": "2024",
            "personnel_count": "10",
            "total_value": "1000.00",
            "is_exact_duplicate": "True",
        },
        {
            "year": "2024",
            "personnel_count": "10",
            "total_value": "1000.00",
            "is_exact_duplicate": "True",
        },
    ]

    result = aggregate(records, "year")

    assert result[0]["record_count"] == 2
    assert result[0]["duplicate_records"] == 2


def test_aggregate_handles_zero_participants() -> None:
    records = [
        {
            "state": "PE",
            "personnel_count": "0",
            "total_value": "500.00",
            "is_exact_duplicate": "False",
        }
    ]

    result = aggregate(records, "state")

    assert result[0]["cost_per_participant"] == ""
    assert result[0]["zero_personnel_records"] == 1


def test_aggregate_sorts_by_financial_total() -> None:
    records = [
        {
            "state": "PE",
            "personnel_count": "10",
            "total_value": "100.00",
            "is_exact_duplicate": "False",
        },
        {
            "state": "SP",
            "personnel_count": "20",
            "total_value": "500.00",
            "is_exact_duplicate": "False",
        },
    ]

    result = aggregate(records, "state")

    assert result[0]["state"] == "SP"
    assert result[1]["state"] == "PE"
