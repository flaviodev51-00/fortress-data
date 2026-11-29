"""Tests for the controlled PSC-EB agent."""

from typing import Any

from fortress.ai.agents.psc_eb_agent import PscEbAgent


class FakeRouter:
    """Return a predefined intent."""

    def __init__(self, intent: str | None) -> None:
        self.intent = intent

    def route(self, question: str) -> str | None:
        return self.intent


class FakeRegistry:
    """Simulate the approved tool registry."""

    def __init__(
        self,
        result: dict[str, Any] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.result = result or {"analysis": "test"}
        self.error = error
        self.executed_tool = None

    def execute(self, name: str) -> dict[str, Any]:
        self.executed_tool = name

        if self.error:
            raise self.error

        return self.result


def test_agent_executes_recognized_intent() -> None:
    registry = FakeRegistry()
    agent = PscEbAgent(
        router=FakeRouter("consultar_estados"),
        registry=registry,
    )

    result = agent.ask("Quais estados lideram?")

    assert result["status"] == "success"
    assert result["tool"] == "consultar_estados"
    assert registry.executed_tool == "consultar_estados"


def test_agent_returns_not_understood_for_unknown_intent() -> None:
    registry = FakeRegistry()
    agent = PscEbAgent(
        router=FakeRouter(None),
        registry=registry,
    )

    result = agent.ask("Olá, tudo bem?")

    assert result["status"] == "not_understood"
    assert result["data"] is None
    assert registry.executed_tool is None


def test_agent_returns_controlled_error() -> None:
    registry = FakeRegistry(error=RuntimeError("Database unavailable"))
    agent = PscEbAgent(
        router=FakeRouter("consultar_analise_anual"),
        registry=registry,
    )

    result = agent.ask("Mostre a análise anual")

    assert result["status"] == "error"
    assert result["data"] is None
    assert "Database unavailable" not in result["message"]


def test_agent_preserves_tool_result() -> None:
    expected_data = {
        "analysis": [{"year": 2025, "total": "1000.00"}],
        "source": "PSC-EB",
    }
    registry = FakeRegistry(result=expected_data)
    agent = PscEbAgent(
        router=FakeRouter("consultar_analise_anual"),
        registry=registry,
    )

    result = agent.ask("Mostre a análise anual")

    assert result["data"] == expected_data
