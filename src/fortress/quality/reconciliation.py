
"""Data reconciliation and integrity checks for FORTRESS AI."""

import csv
import json
from decimal import Decimal
from pathlib import Path

SILVER_DIR = Path("datasets/silver/ministerio_defesa")
GOLD_DIR = Path("datasets/gold/ministerio_defesa")


class ReconciliationError(ValueError):
    """Raised when data reconciliation fails."""


def read_csv(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def read_json(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Report not found: {path}")

    return json.loads(path.read_text(encoding="utf-8"))


def decimal_total(records: list[dict], field: str) -> Decimal:
    return sum(
        (Decimal(record[field]) for record in records),
        Decimal("0"),
    )


def reconcile() -> dict:
    silver = read_csv(SILVER_DIR / "psc_eb_silver.csv")
    quality = read_json(SILVER_DIR / "quality_report.json")
    summary = read_json(GOLD_DIR / "gold_summary.json")

    if not silver:
        raise ReconciliationError("Silver dataset is empty.")

    financial_total = decimal_total(silver, "total_value")
    personnel_total = sum(
        int(record["personnel_count"]) for record in silver
    )

    checks = {
        "silver_record_count": (
            len(silver) == quality["silver_records"]
        ),
        "bronze_silver_preservation": (
            quality["source_records"] == len(silver)
        ),
        "financial_total": (
            financial_total == Decimal(summary["financial_total"])
        ),
        "personnel_total": (
            personnel_total == summary["total_personnel"]
        ),
        "duplicate_count": (
            sum(
                record["is_exact_duplicate"] == "True"
                for record in silver
            )
            == summary["duplicate_records_included"]
        ),
    }

    for filename in (
        "annual_analysis.csv",
        "state_analysis.csv",
        "organization_analysis.csv",
    ):
        records = read_csv(GOLD_DIR / filename)

        checks[f"{filename}_financial_total"] = (
            decimal_total(records, "financial_total")
            == financial_total
        )

        checks[f"{filename}_personnel_total"] = (
            sum(int(record["personnel_total"]) for record in records)
            == personnel_total
        )

    passed = sum(checks.values())
    total = len(checks)

    return {
        "dataset": "PSC-EB",
        "status": "PASS" if passed == total else "FAIL",
        "checks_passed": passed,
        "checks_total": total,
        "financial_total": str(financial_total),
        "personnel_total": personnel_total,
        "checks": checks,
    }


def main() -> None:
    result = reconcile()

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        )
    )

    if result["status"] != "PASS":
        raise SystemExit("RECONCILIATION FAILED")


if __name__ == "__main__":
    main()
