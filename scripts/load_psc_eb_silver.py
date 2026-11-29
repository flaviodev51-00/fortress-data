"""Load PSC-EB Silver records into PostgreSQL."""

import csv
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from psycopg.types.json import Jsonb

from fortress.infrastructure.database.connection import get_connection
from fortress.infrastructure.observability.logging import configure_logging
from fortress.infrastructure.observability.metrics import PipelineTimer

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT_ROOT / "datasets" / "silver" / "ministerio_defesa" / "psc_eb_silver.csv"

logger = configure_logging("fortress.pipelines.psc_eb_silver")


def load_records() -> tuple[list[tuple], str]:
    """Read Silver CSV and prepare typed records for PostgreSQL."""

    if not SOURCE.exists():
        raise FileNotFoundError(f"Silver dataset not found: {SOURCE}")

    source_hash = sha256(SOURCE.read_bytes()).hexdigest()
    records = []

    with SOURCE.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        required_columns = {
            "source_row_number",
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
        }

        missing = required_columns - set(reader.fieldnames or [])

        if missing:
            raise ValueError(f"Missing CSV columns: {sorted(missing)}")

        for row in reader:
            workload = row["workload_hours"].strip()

            records.append(
                (
                    int(row["source_row_number"]),
                    int(row["year"]),
                    row["force"],
                    row["military_command"],
                    row["state"],
                    row["municipality"],
                    row["military_organization"],
                    row["course"],
                    row["provider"],
                    Decimal(workload) if workload else None,
                    int(row["personnel_count"]),
                    Decimal(row["total_value"]),
                    row["workload_raw"],
                    int(row["exact_duplicate_count"]),
                    row["is_exact_duplicate"].strip().lower() == "true",
                )
            )

    return records, source_hash


def run() -> None:
    run_id = uuid4()
    timer = PipelineTimer()
    connection = None
    execution_registered = False

    context = {
        "pipeline": "psc_eb_silver",
        "run_id": str(run_id),
    }

    insert_sql = """
        INSERT INTO silver.psc_eb_records (
            ingestion_run_id,
            source_sha256,
            source_row_number,
            year,
            force,
            military_command,
            state,
            municipality,
            military_organization,
            course,
            provider,
            workload_hours,
            personnel_count,
            total_value,
            workload_raw,
            exact_duplicate_count,
            is_exact_duplicate
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s
        )
        ON CONFLICT (source_sha256, source_row_number) DO NOTHING
    """

    try:
        logger.info(
            "Silver pipeline started",
            extra={"context": context},
        )

        records, source_hash = load_records()

        context.update(
            {
                "source_records": len(records),
                "source_sha256": source_hash,
            }
        )

        logger.info(
            "Silver source loaded",
            extra={"context": context},
        )

        connection = get_connection()

        connection.execute(
            """
            INSERT INTO metadata.ingestion_runs (
                run_id,
                pipeline_name,
                source_name,
                dataset_name,
                status,
                started_at,
                records_read,
                records_inserted,
                records_rejected,
                details
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            """,
            (
                run_id,
                "psc_eb_silver",
                "Ministerio da Defesa - PSC EB",
                "psc_eb_silver",
                "running",
                timer.started_at,
                len(records),
                0,
                0,
                Jsonb(
                    {
                        "source_file": str(SOURCE.relative_to(PROJECT_ROOT)),
                        "source_sha256": source_hash,
                    }
                ),
            ),
        )
        connection.commit()
        execution_registered = True

        # Load records and activate the source version atomically.
        with connection.transaction():
            # Serialize source-version changes.
            connection.execute(
                "SELECT pg_advisory_xact_lock(20261128, 4)"
            )

            before_count = connection.execute(
                """
                SELECT COUNT(*)
                FROM silver.psc_eb_records
                WHERE source_sha256 = %s
                """,
                (source_hash,),
            ).fetchone()[0]

            values = [(run_id, source_hash, *record) for record in records]

            with connection.cursor() as cursor:
                cursor.executemany(insert_sql, values)

            after_count = connection.execute(
                """
                SELECT COUNT(*)
                FROM silver.psc_eb_records
                WHERE source_sha256 = %s
                """,
                (source_hash,),
            ).fetchone()[0]

            inserted = after_count - before_count
            already_present = len(records) - inserted

            if after_count != len(records):
                raise RuntimeError(
                    "Silver record count does not match the source file."
                )

            # Register source version without duplicating history.
            connection.execute(
                """
                INSERT INTO metadata.source_versions (
                    dataset_name,
                    source_sha256,
                    record_count,
                    ingestion_run_id,
                    is_current
                )
                VALUES ('psc_eb_silver', %s, %s, %s, FALSE)
                ON CONFLICT (dataset_name, source_sha256) DO NOTHING
                """,
                (source_hash, after_count, run_id),
            )

            # Deactivate the previous source version.
            connection.execute(
                """
                UPDATE metadata.source_versions
                SET is_current = FALSE
                WHERE dataset_name = 'psc_eb_silver'
                  AND is_current = TRUE
                  AND source_sha256 <> %s
                """,
                (source_hash,),
            )

            # Activate the incoming source version.
            activation = connection.execute(
                """
                UPDATE metadata.source_versions
                SET
                    is_current = TRUE,
                    activated_at = NOW()
                WHERE dataset_name = 'psc_eb_silver'
                  AND source_sha256 = %s
                """,
                (source_hash,),
            )

            if activation.rowcount != 1:
                raise RuntimeError(
                    "Could not activate the registered source version."
                )

            duration = timer.duration_seconds

            metrics = {
                "source_records": len(records),
                "records_inserted": inserted,
                "records_already_present": already_present,
                "source_records_in_database": after_count,
                "source_sha256": source_hash,
                "duration_seconds": duration,
            }

            # Complete the ingestion run in the same transaction.
            result = connection.execute(
                """
                UPDATE metadata.ingestion_runs
                SET
                    status = 'succeeded',
                    finished_at = NOW(),
                    records_read = %s,
                    records_inserted = %s,
                    records_rejected = 0,
                    details = details || %s
                WHERE run_id = %s
                  AND status = 'running'
                """,
                (
                    len(records),
                    inserted,
                    Jsonb(metrics),
                    run_id,
                ),
            )

            if result.rowcount != 1:
                raise RuntimeError(
                    "Could not mark the ingestion run as succeeded."
                )

        logger.info(
            "Silver pipeline completed",
            extra={
                "context": {
                    **context,
                    "status": "succeeded",
                    "records_read": len(records),
                    "records_inserted": inserted,
                    "records_already_present": already_present,
                    "duration_seconds": duration,
                }
            },
        )

        print("\nSILVER LOAD COMPLETED")
        print(f"Execution ID: {run_id}")
        print(f"Records read: {len(records)}")
        print(f"Records inserted: {inserted}")
        print(f"Records already present: {already_present}")
        print(f"Source SHA-256: {source_hash}")
        print(f"Duration: {duration:.3f} seconds")

    except Exception as error:
        if connection is not None:
            connection.rollback()

            if execution_registered:
                try:
                    connection.execute(
                        """
                        UPDATE metadata.ingestion_runs
                        SET
                            status = 'failed',
                            finished_at = NOW(),
                            error_message = %s,
                            details = details || %s
                        WHERE run_id = %s
                          AND status = 'running'
                        """,
                        (
                            str(error)[:4000],
                            Jsonb(
                                {
                                    "duration_seconds": timer.duration_seconds,
                                }
                            ),
                            run_id,
                        ),
                    )
                    connection.commit()
                except Exception:
                    connection.rollback()
                    logger.exception(
                        "Failed to persist Silver execution failure",
                        extra={"context": context},
                    )

        logger.exception(
            "Silver pipeline failed",
            extra={
                "context": {
                    **context,
                    "status": "failed",
                    "duration_seconds": timer.duration_seconds,
                }
            },
        )
        raise

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    run()
