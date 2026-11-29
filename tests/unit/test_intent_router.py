"""Tests for the deterministic intent router."""

import pytest

from fortress.ai.agents.intent_router import IntentRouter


@pytest.fixture
def router() -> IntentRouter:
    return IntentRouter()


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Quero consultar a análise anual", "consultar_analise_anual"),
        ("Quais são os indicadores anuais?", "consultar_analise_anual"),
        ("Mostre a evolução anual", "consultar_analise_anual"),
        ("Quais estados lideram o ranking?", "consultar_estados"),
        ("Consulte as unidades federativas", "consultar_estados"),
        ("Quais organizações possuem maior valor?", "consultar_organizacoes"),
        ("Mostre as organizacoes", "consultar_organizacoes"),
    ],
)
def test_router_identifies_intents(
    router: IntentRouter,
    question: str,
    expected: str,
) -> None:
    assert router.route(question) == expected


@pytest.mark.parametrize(
    "question",
    [
        "",
        "   ",
        "Olá, tudo bem?",
        "Quero consultar informações meteorológicas",
    ],
)
def test_router_returns_none_for_unknown_intents(
    router: IntentRouter,
    question: str,
) -> None:
    assert router.route(question) is None


@pytest.mark.parametrize("question", [None, 123, [], {}])
def test_router_rejects_invalid_input(
    router: IntentRouter,
    question: object,
) -> None:
    assert router.route(question) is None
