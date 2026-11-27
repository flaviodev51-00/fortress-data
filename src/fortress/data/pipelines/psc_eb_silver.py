"""Silver transformation pipeline for PSC-EB."""

import csv
import json
from collections import Counter
from pathlib import Path

from fortress.data.ingestion.psc_eb import load_psc_eb

SOURCE = Path("datasets/bronze/ministerio_defesa/exercito_psc_2017_2025.csv")
OUTPUT_DIR = Path("datasets/silver/ministerio_defesa")


def run_silver_pipeline() -> dict:
    records = load_psc_eb(SOURCE)

    if not records:
        raise ValueError("Bronze dataset contains no records.")

    business_fields = list(records[0].keys())

    signatures = Counter(
        tuple(str(record[field]) for field in business_fields)
        for record in records
    )

    output_records = []

    for row_number, record in enumerate(records, start=2):
        signature = tuple(
            str(record[field]) for field in business_fields
        )

        transformed = dict(record)
        transformed["source_row_number"] = row_number
        transformed["exact_duplicate_count"] = signatures[signature]
        transformed["is_exact_duplicate"] = signatures[signature] > 1

        output_records.append(transformed)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = OUTPUT_DIR / "psc_eb_silver.csv"

    fieldnames = [
        "source_row_number",
        *business_fields,
        "exact_duplicate_count",
        "is_exact_duplicate",
    ]

    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_records)

    duplicate_groups = sum(
        quantity > 1 for quantity in signatures.values()
    )

    duplicate_excess = sum(
        quantity - 1
        for quantity in signatures.values()
        if quantity > 1
    )

    report = {
        "dataset": "PSC-EB",
        "source_records": len(records),
        "silver_records": len(output_records),
        "distinct_record_signatures": len(signatures),
        "exact_duplicate_groups": duplicate_groups,
        "duplicate_excess_records": duplicate_excess,
        "records_in_duplicate_groups": sum(
            quantity
            for quantity in signatures.values()
            if quantity > 1
        ),
        "missing_workload_values": sum(
            record["workload_hours"] is None
            for record in records
        ),
        "financial_total": str(
            sum(
                (record["total_value"] for record in records),
                start=0
            )
        ),
        "duplicates_removed": 0,
    }

    report_path = OUTPUT_DIR / "quality_report.json"

    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return report


if __name__ == "__main__":
    result = run_silver_pipeline()
    print(json.dumps(result, ensure_ascii=False, indent=2))
