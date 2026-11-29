"""Read-only audit of FORTRESS DATA Silver source versioning."""

from __future__ import annotations

import difflib
import hashlib
import py_compile
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOADER = ROOT / "scripts/load_psc_eb_silver.py"
BACKUP = ROOT / "scripts/load_psc_eb_silver.py.bak"
SOURCE = (
    ROOT
    / "datasets/silver/ministerio_defesa/psc_eb_silver.csv"
)

passed = 0
failed = 0
warnings = 0


def report(status: str, message: str) -> None:
    global passed, failed, warnings

    print(f"[{status}] {message}")

    if status == "PASS":
        passed += 1
    elif status == "FAIL":
        failed += 1
    else:
        warnings += 1


def audit_code() -> str | None:
    print("\n1. CODE AND VERSIONING AUDIT")

    if not LOADER.exists():
        report("FAIL", "Silver loader not found.")
        return None

    source = LOADER.read_text(encoding="utf-8")

    try:
        py_compile.compile(str(LOADER), doraise=True)
        report("PASS", "Silver loader Python syntax.")
    except Exception as error:
        report("FAIL", f"Python compilation: {error}")
        return None

    required = [
        "with connection.transaction():",
        "pg_advisory_xact_lock",
        "metadata.source_versions",
        "ON CONFLICT (dataset_name, source_sha256) DO NOTHING",
        "SET is_current = FALSE",
        "SET",
        "activated_at = NOW()",
        "activation.rowcount != 1",
        "result.rowcount != 1",
        'status = \'succeeded\'',
        'status = \'failed\'',
    ]

    for item in required:
        if item in source:
            report("PASS", f"Implementation contains: {item}")
        else:
            report("FAIL", f"Missing implementation: {item}")

    try:
        transaction_start = source.index(
            "with connection.transaction():"
        )
        activation = source.index(
            "activation = connection.execute("
        )
        success_update = source.index(
            "result = connection.execute("
        )
        logger = source.index(
            'logger.info(\n            "Silver pipeline completed"'
        )

        if (
            transaction_start < activation
            < success_update < logger
        ):
            report(
                "PASS",
                "Version activation and success update are "
                "inside the transaction block.",
            )
        else:
            report(
                "FAIL",
                "Transaction ordering is incorrect.",
            )

        if "connection.commit()" not in source[
            success_update:logger
        ]:
            report(
                "PASS",
                "No manual commit interrupts the atomic transaction.",
            )
        else:
            report(
                "FAIL",
                "Unexpected commit inside the transaction block.",
            )

    except ValueError as error:
        report("FAIL", f"Could not verify transaction boundaries: {error}")

    if BACKUP.exists():
        original = BACKUP.read_text(encoding="utf-8")
        diff = list(
            difflib.unified_diff(
                original.splitlines(),
                source.splitlines(),
                fromfile="backup",
                tofile="current",
            )
        )
        if diff:
            report(
                "PASS",
                f"Original backup preserved; {len(diff)} diff lines.",
            )
        else:
            report("WARN", "Current loader matches the backup.")
    else:
        report("WARN", "Original loader backup not found.")

    if SOURCE.exists():
        digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        report("PASS", f"Silver source file found; SHA-256: {digest}")
    else:
        digest = None
        report("WARN", "Silver CSV not found; hash comparison skipped.")

    return digest


def audit_database(source_hash: str | None) -> None:
    print("\n2. POSTGRESQL READ-ONLY AUDIT")

    try:
        from fortress.infrastructure.database.connection import (
            get_connection,
        )

        connection = get_connection()
    except Exception as error:
        report("FAIL", f"Database connection failed: {error}")
        return

    try:
        connection.execute("SET TRANSACTION READ ONLY")

        versions = connection.execute(
            """
            SELECT
                source_sha256,
                record_count,
                ingestion_run_id,
                is_current
            FROM metadata.source_versions
            WHERE dataset_name = 'psc_eb_silver'
              AND is_current = TRUE
            """
        ).fetchall()

        if len(versions) == 1:
            report("PASS", "Exactly one active Silver source version.")
        else:
            report(
                "FAIL",
                f"Expected one active version; found {len(versions)}.",
            )

        if not versions:
            return

        active_hash, expected_count, run_id, _ = versions[0]

        actual_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM silver.psc_eb_records
            WHERE source_sha256 = %s
            """,
            (active_hash,),
        ).fetchone()[0]

        if actual_count == expected_count:
            report(
                "PASS",
                f"Active version record count matches: {actual_count}.",
            )
        else:
            report(
                "FAIL",
                f"Version catalog says {expected_count}; "
                f"Silver contains {actual_count}.",
            )

        if source_hash:
            if source_hash == active_hash:
                report("PASS", "CSV hash matches the active version.")
            else:
                report(
                    "WARN",
                    "CSV hash differs from active version. "
                    "The file may have changed since its last load.",
                )

        run = connection.execute(
            """
            SELECT status
            FROM metadata.ingestion_runs
            WHERE run_id = %s
            """,
            (run_id,),
        ).fetchone()

        if run and run[0] == "succeeded":
            report("PASS", "Active version references a successful run.")
        else:
            report(
                "FAIL",
                f"Active version ingestion run status: "
                f"{run[0] if run else 'not found'}.",
            )

        history = connection.execute(
            """
            SELECT COUNT(*)
            FROM metadata.source_versions
            WHERE dataset_name = 'psc_eb_silver'
            """
        ).fetchone()[0]

        report("PASS", f"Registered historical source versions: {history}.")

        print(f"\nActive SHA-256: {active_hash}")
        print(f"Active records: {actual_count}")
        print(f"Active ingestion run: {run_id}")

    except Exception as error:
        report("FAIL", f"Database audit failed: {error}")
    finally:
        connection.rollback()
        connection.close()


def audit_tests() -> None:
    print("\n3. TARGETED UNIT TESTS")

    test_files = [
        ROOT / "tests/unit/test_psc_eb_silver.py",
        ROOT / "tests/unit/test_psc_eb_registry.py",
    ]

    existing = [str(path) for path in test_files if path.exists()]

    if not existing:
        report("WARN", "No targeted Silver tests found.")
        return

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", *existing],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
        )

        if result.stdout:
            print(result.stdout.strip())

        if result.returncode == 0:
            report("PASS", "Targeted unit tests passed.")
        else:
            report("FAIL", "Targeted unit tests failed.")
            if result.stderr:
                print(result.stderr.strip())

    except Exception as error:
        report("FAIL", f"Could not run unit tests: {error}")


def main() -> None:
    print("=" * 62)
    print("FORTRESS DATA | SILVER VERSIONING AUDIT")
    print("READ-ONLY DATABASE MODE")
    print("=" * 62)

    source_hash = audit_code()
    audit_database(source_hash)
    audit_tests()

    print("\n" + "=" * 62)
    print("AUDIT SUMMARY")
    print("=" * 62)
    print(f"PASS: {passed}")
    print(f"FAIL: {failed}")
    print(f"WARN: {warnings}")

    if failed:
        print("\nAUDIT RESULT: FAILED — corrections required.")
        sys.exit(1)

    print("\nAUDIT RESULT: PASSED — no detected failures.")
    print("No Silver ingestion was executed.")


if __name__ == "__main__":
    main()
