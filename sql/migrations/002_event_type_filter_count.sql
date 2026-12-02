-- Track source events discarded by the documented PLAY_END filter.
ALTER TABLE etl_runs
    ADD COLUMN IF NOT EXISTS non_play_end_rows_filtered BIGINT NOT NULL DEFAULT 0;
