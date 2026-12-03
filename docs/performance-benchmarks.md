# PostgreSQL performance benchmark

Generated with `python benchmarks/benchmark_postgres.py --repetitions 10` on December 2, 2026 against the disposable database populated by the full-export verification. The script uses PostgreSQL `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`. Ten repetitions per query; reported elapsed measurements wrap the EXPLAIN request, so they include planning/round-trip overhead and are not production latency SLAs.

Environment: PostgreSQL 17.11; database size 81,450,675 bytes; macOS 15.6 arm64, 10 logical CPUs. Hardware model and RAM capacity were not captured, so direct cross-machine comparisons are not valid. Raw sanitized plans, buffer values, repetition counts, timing distributions, and environment are in [`benchmarks/results/postgres_benchmark.json`](../benchmarks/results/postgres_benchmark.json). The plan file contains query plans and aggregate query output shapes, not returned listening rows.

| Query | Median ms | p95 ms | Min–max ms |
| --- | ---: | ---: | ---: |
| Overall summary | 14.656 | 40.286 | 14.139–40.286 |
| Monthly listening | 88.691 | 101.034 | 82.198–101.034 |
| Top tracks | 56.426 | 76.344 | 51.714–76.344 |
| Device usage | 20.580 | 22.630 | 20.027–22.630 |
| Skip rates | 42.134 | 45.612 | 40.701–45.612 |
| Date filtered | 1.418 | 3.948 | 1.308–3.948 |
| Date + device filtered | 1.445 | 1.881 | 1.365–1.881 |
| Agent fixed-tool top tracks | 11.492 | 12.220 | 10.992–12.220 |

No before/after claim is made: this task did not add an index or materialized view because the first benchmark is baseline evidence. Date-filtered queries used the existing local timestamp index in their plan where applicable; aggregate view scans remain the most expensive operations in this small benchmark. Repeat the script on target hardware and compare identical plans/results before tuning.

```bash
DATABASE_URL='postgresql://…' python benchmarks/benchmark_postgres.py --repetitions 30
```

Use a private or disposable database. The script executes queries and the saved JSON should be reviewed before sharing.
