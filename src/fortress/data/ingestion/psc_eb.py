"""Ingestion and validation for the Brazilian Army PSC-EB dataset."""

import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path


class PSCDataError(ValueError):
    """Raised when PSC-EB source data is invalid."""


COLUMN_MAP = {
    "ANO": "year",
    "FORÇA": "force",
    "DN, C Mil A ou COMAR": "military_command",
    "UF": "state",
    "Município": "municipality",
    "OM": "military_organization",
    "Curso": "course",
    "Entidade": "provider",
    "Carga Horária": "workload_hours",
    "Efetivo": "personnel_count",
    "Valor total": "total_value",
}


def parse_brazilian_decimal(value: str) -> Decimal:
    """Convert Brazilian formatted numeric strings into Decimal."""
    normalized = value.strip().replace(".", "").replace(",", ".")

    try:
        result = Decimal(normalized)
    except InvalidOperation as exc:
        raise PSCDataError(f"Invalid monetary value: {value!r}") from exc

    if not result.is_finite():
        raise PSCDataError(f"Non-finite monetary value: {value!r}")

    return result


def load_psc_eb(path: Path) -> list[dict]:
    """Load and validate PSC-EB records without modifying the source."""
    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    records = []

    with path.open(encoding="cp1252", newline="") as source:
        reader = csv.DictReader(source, delimiter=";")

        if not reader.fieldnames:
            raise PSCDataError("CSV has no header.")

        headers = [header.strip() for header in reader.fieldnames]
        missing = set(COLUMN_MAP) - set(headers)

        if missing:
            raise PSCDataError(f"Missing required columns: {sorted(missing)}")

        for line_number, raw in enumerate(reader, start=2):
            row = {
                key.strip(): (value or "").strip() for key, value in raw.items() if key is not None
            }

            try:
                year = int(row["ANO"])
                personnel = int(row["Efetivo"])
                total_value = parse_brazilian_decimal(row["Valor total"])
            except (ValueError, KeyError, PSCDataError) as exc:
                raise PSCDataError(f"Invalid record at CSV line {line_number}: {exc}") from exc

            workload_raw = row["Carga Horária"]

            workload_hours = int(workload_raw) if workload_raw.isdigit() else None

            if not 2017 <= year <= 2025:
                raise PSCDataError(f"Invalid year at line {line_number}")

            if (
                (workload_hours is not None and workload_hours <= 0)
                or personnel < 0
                or total_value < 0
            ):
                raise PSCDataError(f"Invalid numeric values at CSV line {line_number}")

            record = {COLUMN_MAP[column]: row[column] for column in COLUMN_MAP}

            record["year"] = year
            record["workload_raw"] = workload_raw
            record["workload_hours"] = workload_hours
            record["personnel_count"] = personnel
            record["total_value"] = total_value

            records.append(record)

    return records
