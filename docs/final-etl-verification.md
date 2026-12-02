# Final ETL verification — December 2, 2026

## Scope and method

The full local Apple Music CSV was read as input, cleaned in 10,000-row chunks, written to a temporary Parquet file, then loaded into a disposable PostgreSQL 17 container on loopback. The project database and committed repository files were not used as a target. The generated Parquet file was `/tmp/music-insights-final.parquet` and is not committed. No row-level records or raw identifiers are included here.

A prior run in this same disposable database had already loaded all events. The final run below is therefore a genuine identical repeat and tests UPSERT idempotency. Earlier work on this branch had also recorded a first clean insert (172,899 inserted), followed by unchanged rows on rerun.

## Reproduced results

| Metric | Result |
| --- | ---: |
| Raw source rows | 278,231 |
| Non-`PLAY_END` source rows filtered | 105,332 |
| `PLAY_END` rows | 172,899 |
| Missing event IDs dropped | 0 |
| Duplicate event IDs dropped | 0 |
| Validated staged rows | 172,899 |
| Inserted / updated / unchanged on final repeat | 0 / 0 / 172,899 |
| Analytics-eligible events | 160,417 |
| Missing/invalid listening durations retained | 5,972 |
| Negative durations | 0 |
| Durations longer than media | 2,378 |
| Eligible events without local timestamp | 56,679 |
| Timestamp coverage among eligible events | 64.67% |
| Undated rows across all loaded events | 66,103 |
| Future timestamps more than one day ahead | 0 |
| Analytics event total | 160,417 |
| Capped duration total | 12,499,454,196 ms (3,472.07 hours) |
| Dated monthly event sum | 103,738 |
| Track summary event sum | 160,417 |
| Device summary event sum | 160,417 |
| SQL/Pandas reconciliation | PASS |
| Parquet size | 15,314,023 bytes |
| Disposable PostgreSQL database size after run | 81,434,291 bytes |
| Final run elapsed time | 13,038 ms |
| Observed process peak RSS | 415,236,096 bytes (about 396 MiB) |

Negative source play-duration values retained as null derived durations: 5,972. The current reproduced over-media count (2,378) differs from an older October report (2,616). These values belong to distinct code/data verification snapshots; this current report supersedes the older value for the current cleaner. The source export contains many undated records, which remain retained but cannot be assigned to a month.

## Pipeline behavior verified

- Required CSV headers are checked before row transformation.
- Input is read in 10,000-row chunks, and Parquet is streamed to a temporary file before atomic replacement.
- Duplicate and missing event IDs are tracked across chunks.
- PostgreSQL staging, validation, event-ID upsert accounting, and analytics reconciliation complete.
- The transaction-level advisory lock serializes overlapping loads.
- Repeated input results in unchanged rows rather than duplicate inserts.
- The final run row stores safe operational metadata and a machine-readable quality summary. The stored source fingerprint and private filename are not copied to public docs.

## Limitations

The pipeline still reads the generated Parquet into a Pandas DataFrame for pre-load validation and staging, so peak RSS is not strictly bounded to one CSV chunk. The reported peak is an observed process high-water mark from one local run, not a capacity benchmark. Database failure recovery is covered by tests, but power-loss interruption and concurrent multi-process stress were not simulated. The exact private source file is not present in CI, so CI relies on synthetic fixtures.
