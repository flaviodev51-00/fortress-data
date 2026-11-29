"""Command-line interface for FORTRESS AI."""

import argparse
import json
from typing import Any

from fortress.ai.agents.psc_eb_agent import PscEbAgent
from fortress.infrastructure.database.health import check_database_connection


def print_response(response: dict[str, Any]) -> None:
    """Display an agent response in a readable format."""
    status = response.get("status")

    if status == "success":
        print(f"\nFerramenta utilizada: {response['tool']}")
        print(json.dumps(response["data"], ensure_ascii=False, indent=2))
        return

    print(f"\nStatus: {status}")
    print(response.get("message", "Não foi possível processar a pergunta."))


def main() -> None:
    """Run FORTRESS AI in interactive or single-question mode."""
    parser = argparse.ArgumentParser(
        description="FORTRESS AI — Inteligência analítica baseada em dados públicos."
    )
    parser.add_argument(
        "-p",
        "--pergunta",
        help="Executa uma pergunta e encerra.",
    )
    args = parser.parse_args()

    if not check_database_connection():
        raise SystemExit("Não foi possível conectar ao PostgreSQL.")

    agent = PscEbAgent()

    if args.pergunta:
        print_response(agent.ask(args.pergunta))
        return

    print("=" * 60)
    print("FORTRESS AI")
    print("Inteligência analítica disponível.")
    print("Digite 'sair' para encerrar.")
    print("=" * 60)

    while True:
        try:
            question = input("\nVocê: ").strip()

            if question.lower() in {"sair", "exit", "quit"}:
                print("FORTRESS AI encerrado.")
                break

            if not question:
                continue

            print_response(agent.ask(question))

        except KeyboardInterrupt, EOFError:
            print("\nFORTRESS AI encerrado.")
            break


if __name__ == "__main__":
    main()
