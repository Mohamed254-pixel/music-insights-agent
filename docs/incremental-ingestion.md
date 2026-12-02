# Incremental and repeatable ingestion

## Current design

`python -m src.run_pipeline` validates the full CSV export, fingerprints the source, cleans to a temporary Parquet file, validates it, stages rows, and upserts by stable `event_id`. The timestamp is not used as a checkpoint because timestamp coverage is incomplete. Overlapping exports are safe: the same ID with identical values is counted unchanged; changed source values update the matching event; new IDs insert.

`etl_runs` records `running`, `succeeded`, and `failed` outcomes, start/completion times, source and row counts, inserted/updated/unchanged counts, output size, quality JSON, and elapsed time. Exceptions persist only a safe stage and exception type, not credentials, SQL details, or source rows. A PostgreSQL advisory transaction lock serializes upsert transactions.

## Recovery and idempotency

- Cleaning writes a sibling temporary Parquet and atomically replaces the requested output only after the complete CSV has been streamed.
- The loader stages all rows and applies changes in a database transaction; a failed load rolls back event changes while retaining a failed audit record.
- Reconciliation must pass before an ETL run is marked succeeded.
- A rerun after failure uses the source again; no timestamp-only checkpoint can skip records.
- The final local repeat on December 2 inserted 0, updated 0, and left 172,899 rows unchanged.

## One-command operation

```bash
DATABASE_URL='postgresql://…' MUSIC_SOURCE_CSV='/private/path/export.csv' \
  python -m src.run_pipeline
```

The command runs migrations, creates current SQL views, validates/cleans, loads, reconciles summary totals, and emits a JSON run summary. Protect the terminal output because the local command includes a source filename and fingerprint. Do not schedule automatic Apple Music collection: no authorized source or API integration exists.

## Limitations

The tool processes complete exports rather than checkpointed byte ranges. File fingerprints identify repeat source files but are not currently used to skip work automatically: reprocessing is deliberate so source corrections with existing event IDs can be detected. The loader is serialized at the upsert boundary, but simultaneous cleaning runs can consume duplicate memory and temporary disk. The project uses a Python orchestration command and does not require Airflow.
