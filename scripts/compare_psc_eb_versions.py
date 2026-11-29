"""Compare PSC-EB Silver source versions without modifying the database."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from fortress.infrastructure.database.connection import get_connection

# Source business fields. Technical ingestion identifiers and row position
# are excluded because they are not stable business identity attributes.
BUSINESS_COLUMNS = (
    "year",
    "force",
    "military_command",
    "state",
    "municipality",
    "military_organization",
    "course",
    "provider",
    "workload_hours",
    "personnel_count",
    "total_value",
    "workload_raw",
    "exact_duplicate_count",
    "is_exact_duplicate",
)


def compare_multisets(
    base_rows: list[tuple[Any, ...]],
    target_rows: list[tuple[Any, ...]],
) -> dict[str, Any]:
    """Compare row occurrences while preserving duplicate multiplicity."""

    base = Counter(base_rows)
    target = Counter(target_rows)

    unchanged = base & target
    added = target - base
    removed = base - target

    return {
        "base_records": sum(base.values()),
        "target_records": sum(target.values()),
        "unchanged_records": sum(unchanged.values()),
        "added_records": sum(added.values()),
        "removed_records": sum(removed.values()),
        "base_distinct_signatures": len(base),
        "target_distinct_signatures": len(target),
        "added_examples": [
            {"record": row, "occurrences": count}
            for row, count in list(added.items())[:5]
        ],
        "removed_examples": [
            {"record": row, "occurrences": count}
            for row, count in list(removed.items())[:5]
        ],
        "identity_limitation": (
            "Without a stable business key, additions and removals "
            "cannot reliably be classified as modifications."
        ),
    }


def get_versions(connection) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT
            source_sha256,
            record_count,
            is_current,
            first_seen_at,
            activated_at,
            ingestion_run_id
        FROM metadata.source_versions
        WHERE dataset_name = 'psc_eb_silver'
        ORDER BY first_seen_at DESC, source_version_id DESC
        """
    ).fetchall()

    return [
        {
            "source_sha256": row[0],
            "record_count": row[1],
            "is_current": row[2],
            "first_seen_at": row[3],
            "activated_at": row[4],
            "ingestion_run_id": row[5],
        }
        for row in rows
    ]


def load_version_rows(connection, source_hash: str):
    columns = ", ".join(BUSINESS_COLUMNS)

    return connection.execute(
        f"""
        SELECT {columns}
        FROM silver.psc_eb_records
        WHERE source_sha256 = %s
        ORDER BY source_row_number
        """,
        (source_hash,),
    ).fetchall()


def select_versions(
    versions: list[dict[str, Any]],
    base_hash: str | None,
    target_hash: str | None,
):
    by_hash = {item["source_sha256"]: item for item in versions}

    if base_hash and target_hash:
        if base_hash not in by_hash:
            raise ValueError("Base SHA-256 is not registered.")
        if target_hash not in by_hash:
            raise ValueError("Target SHA-256 is not registered.")
        if base_hash == target_hash:
            raise ValueError("Base and target versions must be different.")

        return by_hash[base_hash], by_hash[target_hash]

    if base_hash or target_hash:
        raise ValueError("Provide both --base and --target.")

    if len(versions) < 2:
        raise ValueError(
            "At least two registered source versions are required. "
            f"Currently registered: {len(versions)}."
        )

    # The catalog is ordered newest first.
    return versions[1], versions[0]


def json_default(value):
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare two registered PSC-EB Silver versions."
    )
    parser.add_argument("--base", help="Base version SHA-256.")
    parser.add_argument("--target", help="Target version SHA-256.")
    parser.add_argument(
        "--list",
        action="store_true",
        help="List registered source versions.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional JSON report output path.",
    )
    args = parser.parse_args()

    connection = None

    try:
        connection = get_connection()
        connection.execute("SET TRANSACTION READ ONLY")

        versions = get_versions(connection)

        print("\nFORTRESS DATA | PSC-EB SOURCE VERSION COMPARISON")
        print("=" * 62)
        print(f"Registered versions: {len(versions)}")

        for index, version in enumerate(versions, start=1):
            state = "CURRENT" if version["is_current"] else "HISTORICAL"
            print(
                f"{index}. {state} | "
                f"{version['source_sha256']} | "
                f"{version['record_count']} records"
            )

        if args.list:
            return 0

        base, target = select_versions(
            versions,
            args.base,
            args.target,
        )

        print("\nLoading source records...")

        base_rows = load_version_rows(
            connection,
            base["source_sha256"],
        )
        target_rows = load_version_rows(
            connection,
            target["source_sha256"],
        )

        if len(base_rows) != base["record_count"]:
            raise RuntimeError("Base version record count mismatch.")

        if len(target_rows) != target["record_count"]:
            raise RuntimeError("Target version record count mismatch.")

        comparison = compare_multisets(base_rows, target_rows)

        report = {
            "dataset": "psc_eb_silver",
            "base_sha256": base["source_sha256"],
            "target_sha256": target["source_sha256"],
            "base_ingestion_run_id": str(base["ingestion_run_id"]),
            "target_ingestion_run_id": str(target["ingestion_run_id"]),
            "comparison": comparison,
            "comparison_method": "multiset of business-field signatures",
            "database_modified": False,
        }

        print("\nCOMPARISON RESULT")
        print("-" * 62)
        print(f"Base records:       {comparison['base_records']}")
        print(f"Target records:     {comparison['target_records']}")
        print(f"Unchanged:          {comparison['unchanged_records']}")
        print(f"Added occurrences:  {comparison['added_records']}")
        print(f"Removed occurrences:{comparison['removed_records']}")
        print(
            "\nNote: without a stable business key, "
            "modifications cannot be identified reliably."
        )

        rendered = json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
            default=json_default,
        )

        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
            print(f"\nJSON report saved: {args.output}")

        print("\nDatabase modified: NO")
        print("\n" + rendered)

        return 0

    except ValueError as error:
        print(f"\nCOMPARISON NOT AVAILABLE: {error}")
        return 2
    except Exception as error:
        print(f"\nCOMPARISON FAILED: {error}")
        return 1
    finally:
        if connection is not None:
            connection.rollback()
            connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
