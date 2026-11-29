import pytest

from fortress.infrastructure.repositories.psc_eb_analytics import (
    PscEbAnalyticsRepository,
)


class FakeCursor:
    def __init__(self):
        self.query = None
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, query, params=()):
        self.query = query
        self.params = params

    def fetchall(self):
        return [{"record_count": 100}]


class FakeConnection:
    def __init__(self):
        self.fake_cursor = FakeCursor()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def cursor(self, row_factory=None):
        return self.fake_cursor


def build_repository():
    connection = FakeConnection()

    repository = PscEbAnalyticsRepository(connection_factory=lambda: connection)

    return repository, connection


def test_annual_analysis_queries_gold_table():
    repository, connection = build_repository()

    result = repository.annual_analysis()

    assert result == [{"record_count": 100}]
    assert "FROM gold.psc_eb_annual_analysis" in connection.fake_cursor.query
    assert "ORDER BY year" in connection.fake_cursor.query


def test_top_states_uses_parameterized_limit():
    repository, connection = build_repository()

    result = repository.top_states(limit=5)

    assert result == [{"record_count": 100}]
    assert "FROM gold.psc_eb_state_analysis" in connection.fake_cursor.query
    assert connection.fake_cursor.params == (5,)
    assert "LIMIT %s" in connection.fake_cursor.query


def test_top_organizations_uses_parameterized_limit():
    repository, connection = build_repository()

    result = repository.top_organizations(limit=5)

    assert result == [{"record_count": 100}]
    assert "FROM gold.psc_eb_organization_analysis" in connection.fake_cursor.query
    assert connection.fake_cursor.params == (5,)
    assert "LIMIT %s" in connection.fake_cursor.query


@pytest.mark.parametrize(
    "limit",
    [0, 51, -1, 1.5, "5", True, None],
)
def test_top_queries_reject_invalid_limits(limit):
    repository, _ = build_repository()

    with pytest.raises(ValueError):
        repository.top_states(limit=limit)


def test_top_organizations_rejects_invalid_limit():
    repository, _ = build_repository()

    with pytest.raises(ValueError):
        repository.top_organizations(limit=100)
