CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS agent_analytics;

CREATE TABLE IF NOT EXISTS demo_listening_events (
    event_id TEXT PRIMARY KEY CHECK (event_id LIKE 'DEMO-%'),
    listening_date DATE,
    song_name TEXT NOT NULL,
    album_name TEXT NOT NULL,
    device_type TEXT NOT NULL,
    listening_duration_ms INTEGER NOT NULL CHECK (listening_duration_ms > 0),
    is_skipped BOOLEAN NOT NULL,
    is_natural_end BOOLEAN NOT NULL,
    completion_percent NUMERIC(6,2) NOT NULL CHECK (completion_percent BETWEEN 0 AND 100)
);

CREATE TABLE IF NOT EXISTS demo_dataset_metadata (
    singleton BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (singleton),
    seed INTEGER NOT NULL,
    row_count INTEGER NOT NULL CHECK (row_count > 0),
    dated_events INTEGER NOT NULL CHECK (dated_events BETWEEN 0 AND row_count),
    generated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE OR REPLACE VIEW analytics.valid_listening_events AS
SELECT event_id, listening_date::timestamp AS event_timestamp_local,
       listening_date, song_name, album_name, device_type,
       listening_duration_ms, listening_duration_ms AS analytics_listening_duration_ms,
       is_skipped, is_natural_end, completion_percent
FROM demo_listening_events;

CREATE OR REPLACE VIEW analytics.monthly_listening AS
SELECT date_trunc('month', listening_date)::date AS listening_month,
       COUNT(*) AS listening_events,
       COUNT(DISTINCT (song_name, album_name)) AS unique_tracks,
       ROUND(SUM(listening_duration_ms) / 60000.0, 2) AS listening_minutes,
       COUNT(*) FILTER (WHERE is_skipped) AS skipped_events,
       ROUND(COUNT(*) FILTER (WHERE is_skipped) * 100.0 / NULLIF(COUNT(*), 0), 2) AS skip_rate_percent,
       COUNT(*) FILTER (WHERE is_natural_end) AS natural_end_events,
       ROUND(COUNT(*) FILTER (WHERE is_natural_end) * 100.0 / NULLIF(COUNT(*), 0), 2) AS natural_end_rate_percent
FROM demo_listening_events
WHERE listening_date IS NOT NULL
GROUP BY 1;

CREATE OR REPLACE VIEW analytics.track_summary AS
SELECT song_name, album_name, COUNT(*) AS listening_events,
       ROUND(SUM(listening_duration_ms) / 60000.0, 2) AS listening_minutes,
       ROUND(AVG(completion_percent), 2) AS average_completion_percent,
       COUNT(*) FILTER (WHERE is_skipped) AS skipped_events,
       ROUND(COUNT(*) FILTER (WHERE is_skipped) * 100.0 / NULLIF(COUNT(*), 0), 2) AS skip_rate_percent,
       MAX(listening_date)::timestamp AS last_listened_at
FROM demo_listening_events
GROUP BY song_name, album_name;

CREATE OR REPLACE VIEW analytics.device_summary AS
SELECT device_type, COUNT(*) AS listening_events,
       ROUND(SUM(listening_duration_ms) / 60000.0, 2) AS listening_minutes,
       COUNT(*) FILTER (WHERE is_skipped) AS skipped_events,
       ROUND(COUNT(*) FILTER (WHERE is_skipped) * 100.0 / NULLIF(COUNT(*), 0), 2) AS skip_rate_percent,
       MIN(listening_date)::timestamp AS first_used_at,
       MAX(listening_date)::timestamp AS last_used_at
FROM demo_listening_events
GROUP BY device_type;

CREATE OR REPLACE VIEW agent_analytics.listening_events AS
SELECT listening_date, song_name, album_name, device_type,
       listening_duration_ms, is_skipped
FROM demo_listening_events;

CREATE OR REPLACE VIEW analytics.demo_dataset_info AS
SELECT seed, row_count, dated_events, row_count - dated_events AS undated_events,
       ROUND(dated_events * 100.0 / NULLIF(row_count,0), 2) AS date_coverage_percent,
       generated_at, TRUE AS synthetic_data
FROM demo_dataset_metadata;

COMMENT ON TABLE demo_listening_events IS 'Fixed-seed fictional demo events; never private Apple Music data.';
