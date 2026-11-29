-- FORTRESS AI
-- Migration: 004_source_versioning
-- Purpose: Track immutable source versions and identify the active version.

CREATE TABLE IF NOT EXISTS metadata.source_versions (
    source_version_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset_name TEXT NOT NULL,
    source_sha256 VARCHAR(64) NOT NULL
        CHECK (source_sha256 ~ '^[0-9a-f]{64}$'),
    record_count BIGINT NOT NULL
        CHECK (record_count >= 0),
    ingestion_run_id UUID NOT NULL
        REFERENCES metadata.ingestion_runs(run_id),
    is_current BOOLEAN NOT NULL DEFAULT FALSE,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    activated_at TIMESTAMPTZ,
    CONSTRAINT uq_source_versions_dataset_hash
        UNIQUE (dataset_name, source_sha256)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_source_versions_current
    ON metadata.source_versions (dataset_name)
    WHERE is_current = TRUE;

CREATE INDEX IF NOT EXISTS idx_source_versions_hash
    ON metadata.source_versions (source_sha256);

CREATE INDEX IF NOT EXISTS idx_source_versions_dataset
    ON metadata.source_versions (dataset_name, first_seen_at DESC);

-- Register all existing versions and activate only the latest successful one.
WITH version_counts AS (
    SELECT
        source_sha256,
        COUNT(*) AS record_count
    FROM silver.psc_eb_records
    GROUP BY source_sha256
),
ranked_runs AS (
    SELECT
        run_id,
        details ->> 'source_sha256' AS source_sha256,
        started_at,
        ROW_NUMBER() OVER (
            PARTITION BY details ->> 'source_sha256'
            ORDER BY started_at DESC
        ) AS version_run_rank
    FROM metadata.ingestion_runs
    WHERE pipeline_name = 'psc_eb_silver'
      AND status = 'succeeded'
      AND details ? 'source_sha256'
),
latest_version AS (
    SELECT source_sha256
    FROM ranked_runs
    WHERE version_run_rank = 1
    ORDER BY started_at DESC
    LIMIT 1
)
INSERT INTO metadata.source_versions (
    dataset_name,
    source_sha256,
    record_count,
    ingestion_run_id,
    is_current,
    activated_at
)
SELECT
    'psc_eb_silver',
    versions.source_sha256,
    versions.record_count,
    runs.run_id,
    versions.source_sha256 = latest.source_sha256,
    CASE
        WHEN versions.source_sha256 = latest.source_sha256
        THEN NOW()
        ELSE NULL
    END
FROM version_counts AS versions
JOIN ranked_runs AS runs
    ON runs.source_sha256 = versions.source_sha256
   AND runs.version_run_rank = 1
CROSS JOIN latest_version AS latest
ON CONFLICT (dataset_name, source_sha256) DO NOTHING;
