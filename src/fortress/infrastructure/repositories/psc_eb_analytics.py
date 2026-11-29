"""Read-only analytical queries for the PSC-EB Gold layer."""

from collections.abc import Callable
from typing import Any

from psycopg import Connection
from psycopg.rows import dict_row

from fortress.infrastructure.database.connection import get_connection


class PscEbAnalyticsRepository:
    """Provides controlled read-only access to PSC-EB Gold aggregates."""

    def __init__(
        self,
        connection_factory: Callable[[], Connection] = get_connection,
    ) -> None:
        self._connection_factory = connection_factory

    @staticmethod
    def _validate_limit(limit: int) -> None:
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("Limit must be an integer.")

        if not 1 <= limit <= 50:
            raise ValueError("Limit must be between 1 and 50.")

    def _fetch_all(
        self,
        query: str,
        params: tuple[Any, ...] = (),
    ) -> list[dict[str, Any]]:
        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query, params)
                return cursor.fetchall()

    def annual_analysis(self) -> list[dict[str, Any]]:
        """Return annual PSC-EB aggregates."""
        return self._fetch_all(
            """
            SELECT
                year,
                record_count,
                personnel_total,
                financial_total,
                duplicate_records,
                zero_personnel_records,
                generated_at
            FROM gold.psc_eb_annual_analysis
            ORDER BY year
            """
        )

    def top_states(self, limit: int = 10) -> list[dict[str, Any]]:
        """Return states ranked by financial total."""
        self._validate_limit(limit)

        return self._fetch_all(
            """
            SELECT
                state,
                record_count,
                personnel_total,
                financial_total,
                duplicate_records,
                zero_personnel_records,
                generated_at
            FROM gold.psc_eb_state_analysis
            ORDER BY financial_total DESC, state ASC
            LIMIT %s
            """,
            (limit,),
        )

    def top_organizations(self, limit: int = 10) -> list[dict[str, Any]]:
        """Return military organizations ranked by financial total."""
        self._validate_limit(limit)

        return self._fetch_all(
            """
            SELECT
                military_organization,
                record_count,
                personnel_total,
                financial_total,
                duplicate_records,
                zero_personnel_records,
                generated_at
            FROM gold.psc_eb_organization_analysis
            ORDER BY financial_total DESC, military_organization ASC
            LIMIT %s
            """,
            (limit,),
        )
