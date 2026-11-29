-- FORTRESS AI
-- Migration: 003_gold_analytics
-- Purpose: Create analytical Gold tables for PSC-EB.

CREATE TABLE IF NOT EXISTS gold.psc_eb_annual_analysis (
    year SMALLINT PRIMARY KEY,
    record_count BIGINT NOT NULL CHECK (record_count >= 0),
    personnel_total BIGINT NOT NULL CHECK (personnel_total >= 0),
    financial_total NUMERIC(18,2) NOT NULL CHECK (financial_total >= 0),
    duplicate_records BIGINT NOT NULL CHECK (duplicate_records >= 0),
    zero_personnel_records BIGINT NOT NULL CHECK (zero_personnel_records >= 0),
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS gold.psc_eb_state_analysis (
    state VARCHAR(2) PRIMARY KEY,
    record_count BIGINT NOT NULL CHECK (record_count >= 0),
    personnel_total BIGINT NOT NULL CHECK (personnel_total >= 0),
    financial_total NUMERIC(18,2) NOT NULL CHECK (financial_total >= 0),
    duplicate_records BIGINT NOT NULL CHECK (duplicate_records >= 0),
    zero_personnel_records BIGINT NOT NULL CHECK (zero_personnel_records >= 0),
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS gold.psc_eb_organization_analysis (
    military_organization TEXT PRIMARY KEY,
    record_count BIGINT NOT NULL CHECK (record_count >= 0),
    personnel_total BIGINT NOT NULL CHECK (personnel_total >= 0),
    financial_total NUMERIC(18,2) NOT NULL CHECK (financial_total >= 0),
    duplicate_records BIGINT NOT NULL CHECK (duplicate_records >= 0),
    zero_personnel_records BIGINT NOT NULL CHECK (zero_personnel_records >= 0),
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_gold_annual_financial
    ON gold.psc_eb_annual_analysis (financial_total DESC);

CREATE INDEX IF NOT EXISTS idx_gold_state_financial
    ON gold.psc_eb_state_analysis (financial_total DESC);

CREATE INDEX IF NOT EXISTS idx_gold_organization_financial
    ON gold.psc_eb_organization_analysis (financial_total DESC);
