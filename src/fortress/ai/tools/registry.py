"""Registry of approved tools available to FORTRESS AI agents."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from fortress.ai.tools.psc_eb_tools import PscEbTools


@dataclass(frozen=True)
class ToolDefinition:
    """Describe an approved AI tool."""

    name: str
    description: str
    function: Callable[..., dict[str, Any]]


class PscEbToolRegistry:
    """Expose a controlled catalog of PSC-EB analytical tools."""

    def __init__(self, tools: PscEbTools | None = None) -> None:
        self._tools = tools or PscEbTools()

        self._definitions = {
            "consultar_analise_anual": ToolDefinition(
                name="consultar_analise_anual",
                description="Consulta indicadores agregados por ano do dataset PSC-EB.",
                function=self._tools.consultar_analise_anual,
            ),
            "consultar_estados": ToolDefinition(
                name="consultar_estados",
                description="Consulta estados classificados por valor financeiro publicado.",
                function=self._tools.consultar_estados,
            ),
            "consultar_organizacoes": ToolDefinition(
                name="consultar_organizacoes",
                description="Consulta organizações classificadas por valor financeiro publicado.",
                function=self._tools.consultar_organizacoes,
            ),
        }

    def list_tools(self) -> list[dict[str, str]]:
        """Return tool metadata without exposing implementation details."""
        return [
            {
                "name": definition.name,
                "description": definition.description,
            }
            for definition in self._definitions.values()
        ]

    def execute(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute only a registered tool."""
        definition = self._definitions.get(name)

        if definition is None:
            raise ValueError(f"Tool is not registered: {name}")

        return definition.function(**(arguments or {}))
