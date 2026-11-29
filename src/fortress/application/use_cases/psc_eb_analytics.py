"""Application service for PSC-EB analytical context."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from fortress.infrastructure.repositories.psc_eb_analytics import (
    PscEbAnalyticsRepository,
)


class PscEbAnalyticsService:
    """Builds a structured and JSON-compatible analytical context."""

    def __init__(
        self,
        repository: PscEbAnalyticsRepository | None = None,
    ) -> None:
        self._repository = repository or PscEbAnalyticsRepository()

    @classmethod
    def _serialize(cls, value: Any) -> Any:
        """Convert database values into JSON-compatible values."""
        if isinstance(value, Decimal):
            return str(value)

        if isinstance(value, (datetime, date)):
            return value.isoformat()

        if isinstance(value, dict):
            return {key: cls._serialize(item) for key, item in value.items()}

        if isinstance(value, (list, tuple)):
            return [cls._serialize(item) for item in value]

        return value

    def build_context(
        self,
        state_limit: int = 5,
        organization_limit: int = 5,
    ) -> dict[str, Any]:
        """Build the analytical context available to an AI agent."""
        context = {
            "dataset": "PSC-EB",
            "description": (
                "Aggregated public data about military education "
                "and professional qualification records."
            ),
            "metric_definitions": {
                "record_count": "Number of source records in the aggregation.",
                "personnel_total": (
                    "Sum of the source personnel_count field. "
                    "It is not independently verified as unique individuals."
                ),
                "financial_total": (
                    "Sum of the published PSC-EB total_value field. "
                    "It is not audited expenditure or executed budget."
                ),
                "duplicate_records": (
                    "Records flagged as exact duplicates. They remain included in the aggregations."
                ),
                "zero_personnel_records": ("Records whose personnel_count equals zero."),
            },
            "data_quality_notes": [
                "Exact duplicate records were preserved in the dataset.",
                "Financial totals represent published source values.",
                "Personnel totals must not be interpreted as unique individuals.",
            ],
            "annual_analysis": self._repository.annual_analysis(),
            "top_states": self._repository.top_states(limit=state_limit),
            "top_organizations": self._repository.top_organizations(limit=organization_limit),
        }

        return self._serialize(context)
