"""Controlled analytical tools for the FORTRESS AI agent."""

from typing import Any

from fortress.application.use_cases.psc_eb_analytics import (
    PscEbAnalyticsService,
)


class PscEbTools:
    """Expose approved PSC-EB analytical operations to AI agents."""

    def __init__(
        self,
        analytics_service: PscEbAnalyticsService | None = None,
    ) -> None:
        self._analytics_service = analytics_service or PscEbAnalyticsService()

    def consultar_analise_anual(self) -> dict[str, Any]:
        """Return annual PSC-EB analytical indicators."""
        context = self._analytics_service.build_context(
            state_limit=1,
            organization_limit=1,
        )

        return {
            "dataset": context["dataset"],
            "analysis": context["annual_analysis"],
            "metric_definitions": context["metric_definitions"],
            "data_quality_notes": context["data_quality_notes"],
        }

    def consultar_estados(self, limite: int = 5) -> dict[str, Any]:
        """Return the highest-ranked states by published financial value."""
        context = self._analytics_service.build_context(
            state_limit=limite,
            organization_limit=1,
        )

        return {
            "dataset": context["dataset"],
            "analysis": context["top_states"],
            "metric_definitions": context["metric_definitions"],
            "data_quality_notes": context["data_quality_notes"],
        }

    def consultar_organizacoes(self, limite: int = 5) -> dict[str, Any]:
        """Return the highest-ranked organizations by published financial value."""
        context = self._analytics_service.build_context(
            state_limit=1,
            organization_limit=limite,
        )

        return {
            "dataset": context["dataset"],
            "analysis": context["top_organizations"],
            "metric_definitions": context["metric_definitions"],
            "data_quality_notes": context["data_quality_notes"],
        }
