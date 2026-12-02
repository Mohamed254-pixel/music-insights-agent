# Data quality framework

`src/quality.py` returns JSON with `status`, `critical_errors`, `warnings`, `expected_source_limitations`, and named checks. Each ETL audit row stores the result. `python -m src.run_pipeline` stops before loading when critical checks fail, then compares cleaned Pandas totals with PostgreSQL analytics view totals.

## Severity rules

| Class | Checks / response |
| --- | --- |
| Critical errors | Missing or duplicate event IDs in loaded records, invalid event types, negative duration values, and SQL/Pandas aggregate mismatch. Stop the load or mark the run failed. |
| Warnings | Missing or invalid duration (retained for audit), duration greater than media length (retained; analytics duration is capped), and unexpected timestamp ranges. Investigate, but do not discard legitimate records. |
| Expected source limitations | Missing timestamps. Retain events, exclude only from date/month aggregations, report coverage, and never infer dates. |

## Verified December 2 checks

278,231 CSV records were read; 105,332 non-`PLAY_END` events were filtered; 172,899 `PLAY_END` rows were written and loaded; zero IDs were missing or duplicated; 160,417 qualified for listening analytics. There were 5,972 negative original play-duration values retained as null derived durations, 5,972 missing/invalid derived durations, 2,378 durations longer than media, and zero future timestamps over one day. Of eligible events, 56,679 lacked timestamps; coverage is 64.67%. SQL counts for monthly dated events (103,738), track totals (160,417), and device totals (160,417) reconciled to source-derived expectations.

Validation distinguishes all loaded records from eligible listening events. For example, the full loaded population has 66,103 undated records, while the eligible population has 56,679 undated events.

## Scope gaps

Tests cover ID validation, duration handling, expected timestamp gaps, rollback, idempotent loads, and view reconciliation. Timezone edge cases are unit-tested through fixtures, but no source-zone change or daylight-saving boundary was present in the supplied export. Distribution-shift thresholds and a separate anomaly-alerting service are not implemented. The quality summary is an ETL-run result, not a live monitor.
