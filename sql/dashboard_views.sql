-- Private web status surface. Omits source paths and all listening-level fields.
CREATE OR REPLACE VIEW analytics.dashboard_pipeline_runs AS
SELECT
    run_id,
    status,
    source_rows,
    inserted_rows,
    updated_rows,
    unchanged_rows,
    raw_source_rows,
    play_end_rows,
    duplicate_rows_removed,
    missing_event_ids_removed,
    missing_timestamp_rows,
    invalid_duration_rows,
    started_at,
    completed_at,
    duration_ms,
    quality_summary,
    non_play_end_rows_filtered
FROM etl_runs;
