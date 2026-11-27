
import csv
import json

import pytest

from fortress.quality import reconciliation


def create_csv(path, fieldnames, records):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def prepare_datasets(tmp_path, monkeypatch):
    silver_dir = tmp_path / "silver"
    gold_dir = tmp_path / "gold"

    silver_dir.mkdir()
    gold_dir.mkdir()

    silver_records = [
        {
            "total_value": "1500.00",
            "personnel_count": "10",
            "is_exact_duplicate": "False",
        },
        {
            "total_value": "2500.00",
            "personnel_count": "20",
            "is_exact_duplicate": "True",
        },
    ]

    create_csv(
        silver_dir / "psc_eb_silver.csv",
        ["total_value", "personnel_count", "is_exact_duplicate"],
        silver_records,
    )

    quality = {
        "source_records": 2,
        "silver_records": 2,
    }

    (silver_dir / "quality_report.json").write_text(
        json.dumps(quality),
        encoding="utf-8",
    )

    summary = {
        "financial_total": "4000.00",
        "total_personnel": 30,
        "duplicate_records_included": 1,
    }

    (gold_dir / "gold_summary.json").write_text(
        json.dumps(summary),
        encoding="utf-8",
    )

    gold_records = [
        {
            "financial_total": "4000.00",
            "personnel_total": 30,
        }
    ]

    for filename in (
        "annual_analysis.csv",
        "state_analysis.csv",
        "organization_analysis.csv",
    ):
        create_csv(
            gold_dir / filename,
            ["financial_total", "personnel_total"],
            gold_records,
        )

    monkeypatch.setattr(reconciliation, "SILVER_DIR", silver_dir)
    monkeypatch.setattr(reconciliation, "GOLD_DIR", gold_dir)


def test_reconciliation_passes_all_checks(tmp_path, monkeypatch):
    prepare_datasets(tmp_path, monkeypatch)

    result = reconciliation.reconcile()

    assert result["status"] == "PASS"
    assert result["checks_passed"] == 11
    assert result["checks_total"] == 11
    assert result["financial_total"] == "4000.00"
    assert result["personnel_total"] == 30


def test_reconciliation_detects_financial_mismatch(
    tmp_path, monkeypatch
):
    prepare_datasets(tmp_path, monkeypatch)

    summary_path = (
        tmp_path / "gold" / "gold_summary.json"
    )

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["financial_total"] = "9999.00"

    summary_path.write_text(
        json.dumps(summary),
        encoding="utf-8",
    )

    result = reconciliation.reconcile()

    assert result["status"] == "FAIL"
    assert result["checks"]["financial_total"] is False


def test_reconciliation_rejects_empty_silver(
    tmp_path, monkeypatch
):
    prepare_datasets(tmp_path, monkeypatch)

    silver_path = (
        tmp_path / "silver" / "psc_eb_silver.csv"
    )

    create_csv(
        silver_path,
        ["total_value", "personnel_count", "is_exact_duplicate"],
        [],
    )

    with pytest.raises(
        reconciliation.ReconciliationError,
        match="Silver dataset is empty",
    ):
        reconciliation.reconcile()
