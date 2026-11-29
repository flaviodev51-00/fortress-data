import pytest

from fortress.quality.postgres_reconciliation import (
    CHECKS,
    reconcile_postgres,
)


class FakeResult:
    def __init__(self, value):
        self.value = value

    def fetchone(self):
        return (self.value,)


class FakeConnection:
    def __init__(self, source_records=6479, mismatches=None):
        self.source_records = source_records
        self.mismatches = mismatches or {}
        self.executed_queries = []

    def execute(self, query):
        self.executed_queries.append(query)

        if "SELECT COUNT(*) FROM silver.psc_eb_records" in query:
            return FakeResult(self.source_records)

        for name, sql in CHECKS.items():
            if sql == query:
                return FakeResult(self.mismatches.get(name, 0))

        raise AssertionError("Unexpected SQL query")


def test_postgres_reconciliation_passes_all_checks():
    connection = FakeConnection()

    result = reconcile_postgres(connection)

    assert result["status"] == "PASS"
    assert result["source_records"] == 6479
    assert result["checks_passed"] == 3
    assert result["checks_total"] == 3
    assert len(connection.executed_queries) == 4


@pytest.mark.parametrize(
    "dimension",
    ["annual", "state", "organization"],
)
def test_postgres_reconciliation_detects_group_mismatch(dimension):
    connection = FakeConnection(
        mismatches={dimension: 2},
    )

    result = reconcile_postgres(connection)

    assert result["status"] == "FAIL"
    assert result["checks"][dimension]["status"] == "FAIL"
    assert result["checks"][dimension]["mismatches"] == 2
    assert result["checks_passed"] == 2


def test_postgres_reconciliation_rejects_empty_silver():
    connection = FakeConnection(source_records=0)

    with pytest.raises(
        ValueError,
        match="Silver PostgreSQL table is empty",
    ):
        reconcile_postgres(connection)
