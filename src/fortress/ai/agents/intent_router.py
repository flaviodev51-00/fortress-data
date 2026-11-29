"""Deterministic intent router for FORTRESS AI."""

import unicodedata


class IntentRouter:
    """Map user questions to approved analytical tools."""

    INTENTS = {
        "consultar_analise_anual": (
            "analise anual",
            "indicadores anuais",
            "evolucao anual",
            "por ano",
        ),
        "consultar_estados": (
            "estados",
            "unidades federativas",
            "uf",
            "ranking estadual",
        ),
        "consultar_organizacoes": (
            "organizacoes",
            "organizações",
            "orgao",
            "órgão",
            "entidades",
        ),
    }

    @staticmethod
    def _normalize(text: str) -> str:
        """Normalize text for accent-insensitive matching."""
        normalized = unicodedata.normalize("NFKD", text.lower())

        return "".join(
            character for character in normalized if not unicodedata.combining(character)
        )

    def route(self, question: str) -> str | None:
        """Return an approved tool name or None if no intent matches."""
        if not isinstance(question, str) or not question.strip():
            return None

        normalized_question = self._normalize(question)

        for tool_name, keywords in self.INTENTS.items():
            for keyword in keywords:
                if self._normalize(keyword) in normalized_question:
                    return tool_name

        return None
