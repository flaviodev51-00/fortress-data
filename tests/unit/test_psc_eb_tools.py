from fortress.ai.tools.psc_eb_tools import PscEbTools


class FakeAnalyticsService:
    def __init__(self):
        self.received_limits = None

    def build_context(self, state_limit=5, organization_limit=5):
        self.received_limits = (state_limit, organization_limit)

        return {
            "dataset": "PSC-EB",
            "annual_analysis": [
                {
                    "year": 2025,
                    "record_count": 1037,
                    "financial_total": "15377058.37",
                }
            ],
            "metric_definitions": {
                "financial_total": "Published source values; not audited expenditure."
            },
            "data_quality_notes": ["Exact duplicate records were preserved in the dataset."],
            "top_states": [],
            "top_organizations": [],
        }


def test_annual_tool_returns_expected_data():
    service = FakeAnalyticsService()
    tool = PscEbTools(analytics_service=service)

    result = tool.consultar_analise_anual()

    assert result["dataset"] == "PSC-EB"
    assert len(result["analysis"]) == 1
    assert result["analysis"][0]["year"] == 2025


def test_annual_tool_includes_metric_definitions():
    tool = PscEbTools(analytics_service=FakeAnalyticsService())

    result = tool.consultar_analise_anual()

    assert "financial_total" in result["metric_definitions"]


def test_annual_tool_preserves_quality_warnings():
    tool = PscEbTools(analytics_service=FakeAnalyticsService())

    result = tool.consultar_analise_anual()

    assert any("duplicate" in note.lower() for note in result["data_quality_notes"])


def test_annual_tool_requests_minimal_unneeded_aggregates():
    service = FakeAnalyticsService()
    tool = PscEbTools(analytics_service=service)

    tool.consultar_analise_anual()

    assert service.received_limits == (1, 1)


def test_states_tool_returns_state_analysis():
    service = FakeAnalyticsService()
    tool = PscEbTools(analytics_service=service)

    result = tool.consultar_estados(limite=3)

    assert result["dataset"] == "PSC-EB"
    assert result["analysis"] == []
    assert service.received_limits == (3, 1)


def test_organizations_tool_returns_organization_analysis():
    service = FakeAnalyticsService()
    tool = PscEbTools(analytics_service=service)

    result = tool.consultar_organizacoes(limite=7)

    assert result["dataset"] == "PSC-EB"
    assert result["analysis"] == []
    assert service.received_limits == (1, 7)
