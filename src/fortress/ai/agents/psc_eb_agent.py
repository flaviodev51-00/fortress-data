"""Controlled PSC-EB analytical agent."""

from typing import Any

from fortress.ai.agents.intent_router import IntentRouter
from fortress.ai.tools.registry import PscEbToolRegistry


class PscEbAgent:
    """Coordinate intent routing and approved analytical tool execution."""

    def __init__(
        self,
        router: IntentRouter | None = None,
        registry: PscEbToolRegistry | None = None,
    ) -> None:
        self._router = router or IntentRouter()
        self._registry = registry or PscEbToolRegistry()

    def ask(self, question: str) -> dict[str, Any]:
        """Route a question and execute only an approved tool."""
        tool_name = self._router.route(question)

        if tool_name is None:
            return {
                "status": "not_understood",
                "message": (
                    "Não consegui identificar sua intenção. "
                    "Tente perguntar sobre análise anual, estados ou organizações."
                ),
                "data": None,
            }

        try:
            result = self._registry.execute(tool_name)
        except Exception:
            return {
                "status": "error",
                "message": "Não foi possível concluir a consulta analítica.",
                "data": None,
            }

        return {
            "status": "success",
            "tool": tool_name,
            "data": result,
        }
