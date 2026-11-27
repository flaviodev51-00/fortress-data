"""Gold analytical pipeline for the PSC-EB dataset."""

import csv
import json
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

SOURCE = Path("datasets/silver/ministerio_defesa/psc_eb_silver.csv")
OUTPUT = Path("datasets/gold/ministerio_defesa")


def aggregate(records: list[dict], dimension: str) -> list[dict]:
    groups = defaultdict(
        lambda: {
            "record_count": 0,
            "personnel_total": 0,
            "financial_total": Decimal("0"),
            "duplicate_records": 0,
            "zero_personnel_records": 0,
        }
    )

    for record in records:
        key = record[dimension]
        group = groups[key]

        personnel = int(record["personnel_count"])
        value = Decimal(record["total_value"])

        group["record_count"] += 1
        group["personnel_total"] += personnel
        group["financial_total"] += value

        if record["is_exact_duplicate"] == "True":
            group["duplicate_records"] += 1

        if personnel == 0:
            group["zero_personnel_records"] += 1

    results = []

    for key, group in groups.items():
        personnel = group["personnel_total"]
        financial = group["financial_total"]

        cost = (
            (financial / personnel).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if personnel > 0
            else None
        )

        results.append(
            {
                dimension: key,
                "record_count": group["record_count"],
                "personnel_total": personnel,
                "financial_total": str(financial),
                "cost_per_participant": str(cost) if cost is not None else "",
                "duplicate_records": group["duplicate_records"],
                "zero_personnel_records": group["zero_personnel_records"],
            }
        )

    return sorted(
        results,
        key=lambda row: Decimal(row["financial_total"]),
        reverse=True,
    )


def write_csv(path: Path, records: list[dict]) -> None:
    if not records:
        return

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)


def run_gold_pipeline() -> dict:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Silver dataset not found: {SOURCE}")

    with SOURCE.open(encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))

    if not records:
        raise ValueError("Silver dataset is empty.")

    OUTPUT.mkdir(parents=True, exist_ok=True)

    annual = aggregate(records, "year")
    states = aggregate(records, "state")
    organizations = aggregate(records, "military_organization")

    write_csv(OUTPUT / "annual_analysis.csv", annual)
    write_csv(OUTPUT / "state_analysis.csv", states)
    write_csv(OUTPUT / "organization_analysis.csv", organizations)

    total_financial = sum(
        (Decimal(row["total_value"]) for row in records),
        Decimal("0"),
    )

    total_personnel = sum(int(row["personnel_count"]) for row in records)

    summary = {
        "dataset": "PSC-EB",
        "source_records": len(records),
        "total_personnel": total_personnel,
        "financial_total": str(total_financial),
        "states_analyzed": len(states),
        "organizations_analyzed": len(organizations),
        "annual_periods": len(annual),
        "duplicate_records_included": sum(row["is_exact_duplicate"] == "True" for row in records),
        "duplicate_policy": (
            "All source records included. Exact duplicates are flagged, not removed."
        ),
        "financial_interpretation": (
            "Sum of the published PSC-EB total_value field; "
            "not an audited budget or expenditure total."
        ),
    }

    (OUTPUT / "gold_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return summary


if __name__ == "__main__":
    print(json.dumps(run_gold_pipeline(), ensure_ascii=False, indent=2))
