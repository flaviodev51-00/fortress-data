from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.sdk import dag, task

PROJECT_ROOT = Path("/opt/airflow/project")
BRONZE_SOURCE = (
    PROJECT_ROOT
    / "datasets/bronze/ministerio_defesa/"
    / "exercito_psc_2017_2025.csv"
)


def run_command(command: list[str]) -> None:
    subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        check=True,
    )


@dag(
    dag_id="fortress_data_pipeline",
    description="End-to-end PSC-EB data pipeline",
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    dagrun_timeout=timedelta(hours=1),
    default_args={
        "owner": "fortress-data",
        "retries": 1,
        "retry_delay": timedelta(minutes=2),
    },
    tags=["fortress-data", "data-engineering", "psc-eb"],
)
def fortress_data_pipeline():

    @task
    def validate_bronze() -> None:
        os.chdir(PROJECT_ROOT)

        from fortress.data.ingestion.psc_eb import load_psc_eb

        if not BRONZE_SOURCE.is_file():
            raise FileNotFoundError(
                f"Bronze source not found: {BRONZE_SOURCE}"
            )

        records = load_psc_eb(BRONZE_SOURCE)

        if not records:
            raise ValueError("Bronze source contains no records.")

        print(f"Bronze validation passed: {len(records)} records")

    @task
    def transform_silver() -> None:
        os.chdir(PROJECT_ROOT)

        from fortress.data.pipelines.psc_eb_silver import (
            run_silver_pipeline,
        )

        result = run_silver_pipeline()
        print(json.dumps(result, ensure_ascii=False, default=str))

    @task
    def build_gold_files() -> None:
        os.chdir(PROJECT_ROOT)

        from fortress.data.pipelines.psc_eb_gold import (
            run_gold_pipeline,
        )

        result = run_gold_pipeline()
        print(json.dumps(result, ensure_ascii=False, default=str))

    @task
    def load_silver_database() -> None:
        run_command([
            sys.executable,
            "scripts/load_psc_eb_silver.py",
        ])

    @task
    def load_gold_database() -> None:
        run_command([
            sys.executable,
            "scripts/load_psc_eb_gold.py",
        ])

    @task
    def quality_gate() -> None:
        commands = [
            [
                sys.executable,
                "-m",
                "compileall",
                "-q",
                "src",
                "scripts",
                "tests",
                "/opt/airflow/dags",
            ],
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
            ],
            [
                "ruff",
                "check",
                "--no-cache",
                "src",
                "scripts",
                "tests",
                "/opt/airflow/dags",
            ],
            [
                sys.executable,
                "scripts/compare_psc_eb_versions.py",
                "--list",
            ],
        ]

        for command in commands:
            print(f"Running: {' '.join(command)}")
            run_command(command)

        print("FORTRESS DATA QUALITY GATE PASSED")

    bronze = validate_bronze()
    silver = transform_silver()
    gold_files = build_gold_files()
    silver_db = load_silver_database()
    gold_db = load_gold_database()
    quality = quality_gate()

    bronze >> silver >> gold_files >> silver_db >> gold_db >> quality


fortress_data_pipeline()
