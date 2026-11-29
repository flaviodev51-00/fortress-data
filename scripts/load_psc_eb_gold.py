"""Load aggregated PSC-EB data into PostgreSQL Gold tables."""

from uuid import uuid4

from psycopg.types.json import Jsonb

from fortress.infrastructure.database.connection import get_connection
from fortress.infrastructure.observability.logging import configure_logging
from fortress.infrastructure.observability.metrics import PipelineTimer

logger = configure_logging("fortress.pipelines.psc_eb_gold")

AGGREGATIONS = {
    "annual": """
        INSERT INTO gold.psc_eb_annual_analysis (
            year,
            record_count,
            personnel_total,
            financial_total,
            duplicate_records,
            zero_personnel_records
        )
        SELECT
            year,
            COUNT(*),
            SUM(personnel_count),
            SUM(total_value),
            COUNT(*) FILTER (WHERE is_exact_duplicate),
            COUNT(*) FILTER (WHERE personnel_count = 0)
        FROM silver.psc_eb_records
        WHERE source_sha256 = %s
        GROUP BY year
        ORDER BY year
    """,
    "state": """
        INSERT INTO gold.psc_eb_state_analysis (
            state,
            record_count,
            personnel_total,
            financial_total,
            duplicate_records,
            zero_personnel_records
        )
        SELECT
            state,
            COUNT(*),
            SUM(personnel_count),
            SUM(total_value),
            COUNT(*) FILTER (WHERE is_exact_duplicate),
            COUNT(*) FILTER (WHERE personnel_count = 0)
        FROM silver.psc_eb_records
        WHERE source_sha256 = %s
        GROUP BY state
        ORDER BY state
    """,
    "organization": """
        INSERT INTO gold.psc_eb_organization_analysis (
            military_organization,
            record_count,
            personnel_total,
            financial_total,
            duplicate_records,
            zero_personnel_records
        )
        SELECT
            military_organization,
            COUNT(*),
            SUM(personnel_count),
            SUM(total_value),
            COUNT(*) FILTER (WHERE is_exact_duplicate),
            COUNT(*) FILTER (WHERE personnel_count = 0)
        FROM silver.psc_eb_records
        WHERE source_sha256 = %s
        GROUP BY military_organization
        ORDER BY military_organization
    """,
}


def run() -> None:
    run_id = uuid4()
    timer = PipelineTimer()
    connection = None

    context = {
        "pipeline": "psc_eb_gold",
        "run_id": str(run_id),
    }

    try:
        logger.info(
            "Gold pipeline started",
            extra={"context": context},
        )

        connection = get_connection()

        source_result = connection.execute("""
            SELECT
                versions.source_sha256,
                versions.record_count,
                versions.ingestion_run_id::text,
                COUNT(records.source_sha256)
            FROM metadata.source_versions AS versions
            LEFT JOIN silver.psc_eb_records AS records
                ON records.source_sha256 = versions.source_sha256
            WHERE versions.dataset_name = %s
              AND versions.is_current = TRUE
            GROUP BY
                versions.source_version_id,
                versions.source_sha256,
                versions.record_count,
                versions.ingestion_run_id
        """, ("psc_eb_silver",)).fetchone()

        if source_result is None:
            raise RuntimeError("No active PSC-EB source version found.")

        (
            source_hash,
            registered_source_count,
            source_run_id,
            source_count,
        ) = source_result

        if source_count == 0:
            raise RuntimeError("Active Silver version is empty. Gold load cancelled.")

        if source_count != registered_source_count:
            raise RuntimeError(
                "Active source version record count does not match Silver."
            )

        source_lineage = {
            "source_sha256": source_hash,
            "source_sha256_list": [source_hash],
            "source_ingestion_run_ids": [source_run_id],
            "source_versions_count": 1,
        }

        context.update(source_lineage)

        logger.info(
            "Gold source lineage identified",
            extra={"context": context},
        )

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
                %s, %s, %s, %s, %s, NOW(), %s, 0, 0, %s
            )
            """,
            (
                run_id,
                "psc_eb_gold",
                "PostgreSQL silver.psc_eb_records",
                "psc_eb_gold",
                "running",
                source_count,
                Jsonb(
                    {
                        "source_records": source_count,
                        **source_lineage,
                    }
                ),
            ),
        )
        connection.commit()

        with connection.transaction():
            connection.execute("DELETE FROM gold.psc_eb_annual_analysis")
            connection.execute("DELETE FROM gold.psc_eb_state_analysis")
            connection.execute("DELETE FROM gold.psc_eb_organization_analysis")

            for name, sql in AGGREGATIONS.items():
                connection.execute(sql, (source_hash,))
                logger.info(
                    "Gold aggregation completed",
                    extra={"context": {**context, "aggregation": name}},
                )

            annual_count = connection.execute(
                "SELECT COUNT(*) FROM gold.psc_eb_annual_analysis"
            ).fetchone()[0]

            state_count = connection.execute(
                "SELECT COUNT(*) FROM gold.psc_eb_state_analysis"
            ).fetchone()[0]

            organization_count = connection.execute(
                "SELECT COUNT(*) FROM gold.psc_eb_organization_analysis"
            ).fetchone()[0]

            inserted_count = annual_count + state_count + organization_count
            duration = timer.duration_seconds

            metrics = {
                "annual_rows": annual_count,
                "state_rows": state_count,
                "organization_rows": organization_count,
                "cost_per_participant_persisted": False,
                "duration_seconds": duration,
                "source_records": source_count,
                "gold_records": inserted_count,
                **source_lineage,
            }

            connection.execute(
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
                """,
                (
                    source_count,
                    inserted_count,
                    Jsonb(metrics),
                    run_id,
                ),
            )

        logger.info(
            "Gold pipeline completed",
            extra={
                "context": {
                    **context,
                    "status": "succeeded",
                    "records_read": source_count,
                    "records_inserted": inserted_count,
                    "duration_seconds": duration,
                }
            },
        )

        print("\nGOLD LOAD COMPLETED")
        print(f"Execution ID: {run_id}")
        print(f"Silver records read: {source_count}")
        print(f"Annual rows: {annual_count}")
        print(f"State rows: {state_count}")
        print(f"Organization rows: {organization_count}")
        print(f"Total Gold rows: {inserted_count}")
        print(f"Duration: {duration:.3f} seconds")

    except Exception as error:
        if connection is not None:
            connection.rollback()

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
                    Jsonb({"duration_seconds": timer.duration_seconds}),
                    run_id,
                ),
            )
            connection.commit()

        logger.exception(
            "Gold pipeline failed",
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
