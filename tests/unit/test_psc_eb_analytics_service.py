from datetime import UTC, datetime
from decimal import Decimal

from fortress.application.use_cases.psc_eb_analytics import (
    PscEbAnalyticsService,
)


class FakeAnalyticsRepository:
    def annual_analysis(self):
        return [
            {
                "year": 2025,
                "financial_total": Decimal("15377058.37"),
                "generated_at": datetime(2026, 11, 28, tzinfo=UTC),
            }
        ]

    def top_states(self, limit=5):
        return [{"state": "PE", "financial_total": Decimal("1000.50")}]

    def top_organizations(self, limit=5):
        return [{"military_organization": "TESTE"}]


def test_build_context_contains_expected_sections():
    service = PscEbAnalyticsService(repository=FakeAnalyticsRepository())

    context = service.build_context()

    assert context["dataset"] == "PSC-EB"
    assert len(context["annual_analysis"]) == 1
    assert len(context["top_states"]) == 1
    assert len(context["top_organizations"]) == 1


def test_build_context_serializes_decimal_and_datetime():
    service = PscEbAnalyticsService(repository=FakeAnalyticsRepository())

    context = service.build_context()

    annual = context["annual_analysis"][0]

    assert annual["financial_total"] == "15377058.37"
    assert annual["generated_at"] == "2026-11-28T00:00:00+00:00"


def test_build_context_preserves_metric_warnings():
    service = PscEbAnalyticsService(repository=FakeAnalyticsRepository())

    context = service.build_context()

    assert any("duplicate" in note.lower() for note in context["data_quality_notes"])
    assert "not audited expenditure" in (context["metric_definitions"]["financial_total"])


def test_build_context_passes_requested_limits():
    class LimitCheckingRepository(FakeAnalyticsRepository):
        def top_states(self, limit=5):
            assert limit == 3
            return []

        def top_organizations(self, limit=5):
            assert limit == 7
            return []

    service = PscEbAnalyticsService(repository=LimitCheckingRepository())

    context = service.build_context(
        state_limit=3,
        organization_limit=7,
    )

    assert context["top_states"] == []
    assert context["top_organizations"] == []
