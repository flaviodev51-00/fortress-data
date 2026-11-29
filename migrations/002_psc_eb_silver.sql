-- FORTRESS AI
-- Migration: 002_psc_eb_silver

CREATE TABLE IF NOT EXISTS silver.psc_eb_records (
    ingestion_run_id UUID NOT NULL
        REFERENCES metadata.ingestion_runs(run_id),

    source_sha256 VARCHAR(64) NOT NULL
        CHECK (source_sha256 ~ '^[0-9a-f]{64}$'),

    source_row_number BIGINT NOT NULL
        CHECK (source_row_number >= 2),

    year SMALLINT NOT NULL,
    force TEXT NOT NULL,
    military_command TEXT NOT NULL,
    state VARCHAR(2) NOT NULL,
    municipality TEXT NOT NULL,
    military_organization TEXT NOT NULL,
    course TEXT NOT NULL,
    provider TEXT NOT NULL,

    workload_hours NUMERIC(10,2),
    personnel_count BIGINT NOT NULL
        CHECK (personnel_count >= 0),

    total_value NUMERIC(18,2) NOT NULL
        CHECK (total_value >= 0),

    workload_raw TEXT NOT NULL,

    exact_duplicate_count INTEGER NOT NULL
        CHECK (exact_duplicate_count >= 1),

    is_exact_duplicate BOOLEAN NOT NULL,

    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_psc_eb_source_row
        UNIQUE (source_sha256, source_row_number)
);

CREATE INDEX IF NOT EXISTS idx_psc_eb_year
    ON silver.psc_eb_records (year);

CREATE INDEX IF NOT EXISTS idx_psc_eb_state
    ON silver.psc_eb_records (state);

CREATE INDEX IF NOT EXISTS idx_psc_eb_organization
    ON silver.psc_eb_records (military_organization);

CREATE INDEX IF NOT EXISTS idx_psc_eb_ingestion_run
    ON silver.psc_eb_records (ingestion_run_id);
