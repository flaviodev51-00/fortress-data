"""Reliable Silver transformation pipeline for PSC-EB."""

import csv
import json
import os
import tempfile
from collections import Counter
from decimal import Decimal
from pathlib import Path

from fortress.data.ingestion.psc_eb import load_psc_eb

SOURCE = Path("datasets/bronze/ministerio_defesa/exercito_psc_2017_2025.csv")
OUTPUT_DIR = Path("datasets/silver/ministerio_defesa")


def _create_temporary_file(target: Path) -> Path:
    """Create a temporary file in the target directory."""
    descriptor, name = tempfile.mkstemp(
        prefix=f".{target.name}.",
        suffix=".tmp",
        dir=target.parent,
    )
    os.close(descriptor)
    return Path(name)


def _write_csv_temp(
    path: Path,
    records: list[dict],
    fieldnames: list[str],
    business_fields: list[str],
    signatures: Counter,
) -> Path:
    """Write transformed CSV data to a temporary file."""
    temporary_path = _create_temporary_file(path)

    try:
        with temporary_path.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()

            for row_number, record in enumerate(records, start=2):
                signature = tuple(str(record[field]) for field in business_fields)

                transformed = dict(record)
                transformed["source_row_number"] = row_number
                transformed["exact_duplicate_count"] = signatures[signature]
                transformed["is_exact_duplicate"] = signatures[signature] > 1

                writer.writerow(transformed)

        return temporary_path

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def _write_json_temp(path: Path, report: dict) -> Path:
    """Write JSON data to a temporary file."""
    temporary_path = _create_temporary_file(path)

    try:
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=2)

        return temporary_path

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def run_silver_pipeline() -> dict:
    """Transform Bronze records into a validated Silver dataset."""
    records = load_psc_eb(SOURCE)

    if not records:
        raise ValueError("Bronze dataset contains no records.")

    business_fields = list(records[0].keys())

    signatures = Counter(
        tuple(str(record[field]) for field in business_fields) for record in records
    )

    duplicate_groups = sum(quantity > 1 for quantity in signatures.values())

    duplicate_excess = sum(quantity - 1 for quantity in signatures.values() if quantity > 1)

    records_in_duplicate_groups = sum(quantity for quantity in signatures.values() if quantity > 1)

    missing_workload = sum(record["workload_hours"] is None for record in records)

    financial_total = sum(
        (record["total_value"] for record in records),
        Decimal("0"),
    )

    report = {
        "dataset": "PSC-EB",
        "source_records": len(records),
        "silver_records": len(records),
        "distinct_record_signatures": len(signatures),
        "exact_duplicate_groups": duplicate_groups,
        "duplicate_excess_records": duplicate_excess,
        "records_in_duplicate_groups": records_in_duplicate_groups,
        "missing_workload_values": missing_workload,
        "financial_total": str(financial_total),
        "duplicates_removed": 0,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = OUTPUT_DIR / "psc_eb_silver.csv"
    report_path = OUTPUT_DIR / "quality_report.json"

    fieldnames = [
        "source_row_number",
        *business_fields,
        "exact_duplicate_count",
        "is_exact_duplicate",
    ]

    temporary_paths = []

    try:
        csv_temp = _write_csv_temp(
            csv_path,
            records,
            fieldnames,
            business_fields,
            signatures,
        )
        temporary_paths.append(csv_temp)

        report_temp = _write_json_temp(report_path, report)
        temporary_paths.append(report_temp)

        os.replace(csv_temp, csv_path)
        temporary_paths.remove(csv_temp)

        os.replace(report_temp, report_path)
        temporary_paths.remove(report_temp)

    finally:
        for temporary_path in temporary_paths:
            temporary_path.unlink(missing_ok=True)

    return report


if __name__ == "__main__":
    result = run_silver_pipeline()
    print(json.dumps(result, ensure_ascii=False, indent=2))
