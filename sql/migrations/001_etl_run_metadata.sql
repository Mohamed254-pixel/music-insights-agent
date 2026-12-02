-- Additive migration. Existing successful run rows retain their historical values.
ALTER TABLE etl_runs
    ALTER COLUMN completed_at DROP NOT NULL,
    ADD COLUMN IF NOT EXISTS unchanged_rows BIGINT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS raw_source_rows BIGINT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS play_end_rows BIGINT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS duplicate_rows_removed BIGINT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS missing_event_ids_removed BIGINT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS missing_timestamp_rows BIGINT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS invalid_duration_rows BIGINT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS source_sha256 TEXT,
    ADD COLUMN IF NOT EXISTS source_size_bytes BIGINT,
    ADD COLUMN IF NOT EXISTS parquet_size_bytes BIGINT,
    ADD COLUMN IF NOT EXISTS quality_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'succeeded'
        CHECK (status IN ('running', 'succeeded', 'failed', 'interrupted')),
    ADD COLUMN IF NOT EXISTS error_message TEXT,
    ADD COLUMN IF NOT EXISTS started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ADD COLUMN IF NOT EXISTS duration_ms BIGINT;
