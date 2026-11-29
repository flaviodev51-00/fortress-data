-- FORTRESS AI
-- Migration: 001_initial_schemas
-- Purpose: Initialize data architecture and ingestion metadata.

CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS metadata;

CREATE TABLE IF NOT EXISTS metadata.ingestion_runs (
    run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    pipeline_name TEXT NOT NULL,
    source_name TEXT NOT NULL,
    dataset_name TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'running'
        CHECK (status IN ('running', 'succeeded', 'failed')),

    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,

    records_read BIGINT NOT NULL DEFAULT 0
        CHECK (records_read >= 0),

    records_inserted BIGINT NOT NULL DEFAULT 0
        CHECK (records_inserted >= 0),

    records_rejected BIGINT NOT NULL DEFAULT 0
        CHECK (records_rejected >= 0),

    error_message TEXT,

    details JSONB NOT NULL DEFAULT '{}'::jsonb,

    CONSTRAINT ingestion_runs_finished_at_check
        CHECK (finished_at IS NULL OR finished_at >= started_at)
);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_started_at
    ON metadata.ingestion_runs (started_at DESC);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_status
    ON metadata.ingestion_runs (status);

CREATE INDEX IF NOT EXISTS idx_ingestion_runs_source
    ON metadata.ingestion_runs (source_name, dataset_name);
