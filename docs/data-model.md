# PostgreSQL data model and dictionary

## Grain and flow

The private `listening_events` table has one row per unique Apple Music `PLAY_END` event, keyed by source `event_id`. The loader first stages a full cleaned export, then upserts by this stable key. The demo database is a separate schema/data directory, and its rows use a `DEMO-` identifier check.

```mermaid
erDiagram
  LISTENING_EVENTS ||--o{ ETL_RUNS : "loaded by runs (audit only)"
  LISTENING_EVENTS ||--o{ VALID_LISTENING_EVENTS : "filtered into"
  VALID_LISTENING_EVENTS ||--o{ MONTHLY_LISTENING : "aggregated by month"
  VALID_LISTENING_EVENTS ||--o{ TRACK_SUMMARY : "aggregated by song and album"
  VALID_LISTENING_EVENTS ||--o{ DEVICE_SUMMARY : "aggregated by device"
  ETL_RUNS ||--o{ DASHBOARD_PIPELINE_RUNS : "sanitized status projection"
```

The analytics objects are views rather than duplicated fact tables. `etl_runs` has operational run grain; it does not store event-level foreign keys.

## Tables

### `listening_events`

| Field group | Important fields | Meaning / rule |
| --- | --- | --- |
| Identity | `event_id`, `event_type` | Source event key (primary key); event type is constrained to `PLAY_END`. |
| Time | `event_timestamp_utc`, `event_start_timestamp_utc`, `event_end_timestamp_utc`, `utc_offset_seconds`, `event_timestamp_local` | Original and derived UTC/local timestamps and local offset. Unknown values remain NULL. |
| Music/device | `song_name`, `album_name`, `media_type`, `device_type`, `client_platform`, `source_type` | Event descriptive attributes. Missing descriptive values are not fabricated. |
| Playback | `end_reason`, `media_duration_ms`, `original_play_duration_ms`, `listening_duration_ms`, `completion_percent` | Original and normalized durations and completion; percentages are constrained to 0–100. |
| Quality/flags | `duration_exceeds_media`, `duration_quality`, `is_natural_end`, `is_skipped`, `is_listening_event` | Derived validation and analytics classification. |
| Load audit | `loaded_at` | Target load timestamp. |

Indexes currently cover UTC and local timestamp, song/album, end reason, device, and eligible-event timestamps. Query benchmarks are in [performance benchmarks](performance-benchmarks.md); they did not justify adding further indexes in this run.

### `etl_runs`

One row per attempted pipeline run. It records safe source counts and fingerprint, row-change counts, status, start/completion times, runtime, quality JSON, and a sanitized error field. Raw file path and hash are not exposed through the dashboard status view. Migrations `001_etl_run_metadata.sql` and `002_event_type_filter_count.sql` add audit columns to existing installations.

## Analytics views

| View | Grain | Key outputs | Eligibility |
| --- | --- | --- | --- |
| `analytics.valid_listening_events` | One eligible event | Capped analytics duration; event, timestamp, track, album, device, skip/completion flags | Positive-duration listening events; null source timestamps retained. |
| `analytics.monthly_listening` | One dated calendar month | Event counts, distinct song names, minutes, skip and natural-end measures | Events with local timestamp only. |
| `analytics.track_summary` | Song + album | Event count, minutes, average completion, skip metrics, last timestamp | All eligible events, including undated ones. |
| `analytics.device_summary` | Normalized device | Event count, minutes, skip metrics, first/last timestamps | All eligible events; blank device maps to `Unknown Device`. |
| `analytics.dashboard_pipeline_runs` | One ETL run | Status/counts/runtime/quality summary | Sanitized projection, no path/hash or listening-level values. |

## Demo database

`demo_listening_events` is initialized only from `data/sample/demo_events.csv`; IDs must start with `DEMO-`, durations must be positive, and completion must be 0–100. The demo exposes four compatible analytics view names and `analytics.demo_dataset_info`. Demo event records and metadata are not copied from the private database.

## Reconciliation

The pipeline checks eligible row count and sum of media-capped listening duration against Pandas, and verifies month count for dated events plus track and device count for all eligible events. It does not infer timestamps and does not compare totals from unrelated snapshots.
