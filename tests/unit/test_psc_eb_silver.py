
import csv
from decimal import Decimal

import pytest

from fortress.data.pipelines import psc_eb_silver


def make_record(**overrides) -> dict:
    record = {
        "year": 2024,
        "force": "Exército",
        "military_command": "CMNE",
        "state": "PE",
        "municipality": "Recife",
        "military_organization": "14 BIMtz",
        "course": "Curso A",
        "provider": "Entidade A",
        "workload_raw": "40",
        "workload_hours": 40,
        "personnel_count": 10,
        "total_value": Decimal("1500.00"),
    }
    record.update(overrides)
    return record


def configure_pipeline(monkeypatch, tmp_path, records):
    monkeypatch.setattr(
        psc_eb_silver,
        "load_psc_eb",
        lambda source: records,
    )
    monkeypatch.setattr(
        psc_eb_silver,
        "OUTPUT_DIR",
        tmp_path,
    )


def test_silver_processes_records(monkeypatch, tmp_path):
    records = [make_record()]
    configure_pipeline(monkeypatch, tmp_path, records)

    report = psc_eb_silver.run_silver_pipeline()

    assert report["source_records"] == 1
    assert report["silver_records"] == 1
    assert report["duplicates_removed"] == 0
    assert report["financial_total"] == "1500.00"


def test_silver_identifies_exact_duplicates(monkeypatch, tmp_path):
    records = [
        make_record(),
        make_record(),
        make_record(course="Curso B"),
    ]
    configure_pipeline(monkeypatch, tmp_path, records)

    psc_eb_silver.run_silver_pipeline()

    with (tmp_path / "psc_eb_silver.csv").open(
        encoding="utf-8", newline=""
    ) as file:
        result = list(csv.DictReader(file))

    assert len(result) == 3
    assert result[0]["is_exact_duplicate"] == "True"
    assert result[1]["is_exact_duplicate"] == "True"
    assert result[2]["is_exact_duplicate"] == "False"
    assert result[0]["exact_duplicate_count"] == "2"


def test_silver_preserves_source_row_numbers(monkeypatch, tmp_path):
    records = [
        make_record(),
        make_record(course="Curso B"),
    ]
    configure_pipeline(monkeypatch, tmp_path, records)

    psc_eb_silver.run_silver_pipeline()

    with (tmp_path / "psc_eb_silver.csv").open(
        encoding="utf-8", newline=""
    ) as file:
        result = list(csv.DictReader(file))

    assert result[0]["source_row_number"] == "2"
    assert result[1]["source_row_number"] == "3"


def test_silver_rejects_empty_source(monkeypatch, tmp_path):
    configure_pipeline(monkeypatch, tmp_path, [])

    with pytest.raises(
        ValueError,
        match="Bronze dataset contains no records",
    ):
        psc_eb_silver.run_silver_pipeline()


def test_silver_execution_is_idempotent(monkeypatch, tmp_path):
    records = [
        make_record(),
        make_record(course="Curso B"),
    ]
    configure_pipeline(monkeypatch, tmp_path, records)

    psc_eb_silver.run_silver_pipeline()

    csv_before = (tmp_path / "psc_eb_silver.csv").read_bytes()
    report_before = (tmp_path / "quality_report.json").read_bytes()

    psc_eb_silver.run_silver_pipeline()

    csv_after = (tmp_path / "psc_eb_silver.csv").read_bytes()
    report_after = (tmp_path / "quality_report.json").read_bytes()

    assert csv_before == csv_after
    assert report_before == report_after
