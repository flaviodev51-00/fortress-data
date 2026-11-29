"""Unit tests for PSC-EB source version comparison."""

from scripts.compare_psc_eb_versions import compare_multisets


def test_identical_versions():
    rows = [
        (2024, "EB", "PE"),
        (2025, "EB", "PB"),
    ]

    result = compare_multisets(rows, rows)

    assert result["base_records"] == 2
    assert result["target_records"] == 2
    assert result["unchanged_records"] == 2
    assert result["added_records"] == 0
    assert result["removed_records"] == 0


def test_added_record():
    base = [(2024, "EB", "PE")]
    target = [
        (2024, "EB", "PE"),
        (2025, "EB", "PB"),
    ]

    result = compare_multisets(base, target)

    assert result["unchanged_records"] == 1
    assert result["added_records"] == 1
    assert result["removed_records"] == 0


def test_removed_record():
    base = [
        (2024, "EB", "PE"),
        (2025, "EB", "PB"),
    ]
    target = [(2024, "EB", "PE")]

    result = compare_multisets(base, target)

    assert result["unchanged_records"] == 1
    assert result["added_records"] == 0
    assert result["removed_records"] == 1


def test_changed_signature_is_addition_and_removal():
    base = [(2024, "EB", "PE")]
    target = [(2024, "EB", "PB")]

    result = compare_multisets(base, target)

    assert result["unchanged_records"] == 0
    assert result["added_records"] == 1
    assert result["removed_records"] == 1


def test_duplicate_multiplicity_is_preserved():
    base = [
        (2024, "EB", "PE"),
        (2024, "EB", "PE"),
        (2025, "EB", "PB"),
    ]
    target = [
        (2024, "EB", "PE"),
        (2025, "EB", "PB"),
        (2025, "EB", "PB"),
    ]

    result = compare_multisets(base, target)

    assert result["unchanged_records"] == 2
    assert result["added_records"] == 1
    assert result["removed_records"] == 1


def test_empty_versions():
    result = compare_multisets([], [])

    assert result["base_records"] == 0
    assert result["target_records"] == 0
    assert result["unchanged_records"] == 0
    assert result["added_records"] == 0
    assert result["removed_records"] == 0


def test_completely_different_versions():
    base = [(2020, "EB", "PE"), (2021, "EB", "PE")]
    target = [(2024, "EB", "PB"), (2025, "EB", "PB")]

    result = compare_multisets(base, target)

    assert result["unchanged_records"] == 0
    assert result["added_records"] == 2
    assert result["removed_records"] == 2


def test_report_documents_identity_limitation():
    result = compare_multisets([(1,)], [(2,)])

    assert "stable business key" in result["identity_limitation"]
