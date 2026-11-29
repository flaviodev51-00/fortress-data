"""Run PostgreSQL Silver-to-Gold reconciliation."""

import json

from fortress.infrastructure.database.connection import get_connection
from fortress.quality.postgres_reconciliation import reconcile_postgres


def main() -> None:
    with get_connection() as connection:
        result = reconcile_postgres(connection)

    print(json.dumps(result, ensure_ascii=False, indent=2))

    if result["status"] != "PASS":
        raise SystemExit("POSTGRES RECONCILIATION FAILED")


if __name__ == "__main__":
    main()
