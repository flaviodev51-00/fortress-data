"""Tests for the PSC-EB tool registry."""

import pytest

from fortress.ai.tools.registry import PscEbToolRegistry


class FakePscEbTools:
    """Provide predictable responses for registry tests."""

    def __init__(self) -> None:
        self.calls = []

    def consultar_analise_anual(self) -> dict:
        self.calls.append(("anual", {}))
        return {"analysis": "annual"}

    def consultar_estados(self, limite: int = 5) -> dict:
        self.calls.append(("estados", {"limite": limite}))
        return {"analysis": "states", "limit": limite}

    def consultar_organizacoes(self, limite: int = 5) -> dict:
        self.calls.append(("organizacoes", {"limite": limite}))
        return {"analysis": "organizations", "limit": limite}


def test_registry_registers_three_tools() -> None:
    registry = PscEbToolRegistry(FakePscEbTools())

    tools = registry.list_tools()

    assert len(tools) == 3


def test_registry_lists_tool_names_and_descriptions() -> None:
    registry = PscEbToolRegistry(FakePscEbTools())

    tools = registry.list_tools()
    names = {tool["name"] for tool in tools}

    assert names == {
        "consultar_analise_anual",
        "consultar_estados",
        "consultar_organizacoes",
    }

    assert all(tool["description"] for tool in tools)


def test_registry_executes_annual_analysis() -> None:
    registry = PscEbToolRegistry(FakePscEbTools())

    result = registry.execute("consultar_analise_anual")

    assert result == {"analysis": "annual"}


def test_registry_executes_state_analysis_with_arguments() -> None:
    fake_tools = FakePscEbTools()
    registry = PscEbToolRegistry(fake_tools)

    result = registry.execute(
        "consultar_estados",
        {"limite": 3},
    )

    assert result == {"analysis": "states", "limit": 3}
    assert fake_tools.calls[-1] == ("estados", {"limite": 3})


def test_registry_executes_organization_analysis_with_arguments() -> None:
    fake_tools = FakePscEbTools()
    registry = PscEbToolRegistry(fake_tools)

    result = registry.execute(
        "consultar_organizacoes",
        {"limite": 7},
    )

    assert result == {"analysis": "organizations", "limit": 7}
    assert fake_tools.calls[-1] == ("organizacoes", {"limite": 7})


def test_registry_rejects_unknown_tool() -> None:
    registry = PscEbToolRegistry(FakePscEbTools())

    with pytest.raises(ValueError, match="Tool is not registered"):
        registry.execute("executar_codigo_livre")
