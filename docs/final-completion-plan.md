# Final engineering completion plan

## Baseline

- Audited current `origin/main` commit `d1e4e5a` on branch `feature/final-engineering-completion`; the starting worktree was clean. The active branch was created from the fetched `main` tip.
- Existing implementation includes chunked CSV cleaning to Parquet, transactional PostgreSQL staging plus `ON CONFLICT` update behavior, four analytics views, a dedicated restricted agent view/login, a terminal OpenAI Responses API planner, a saved three-page Power BI project, and a PostgreSQL-backed unittest suite.
- Existing GitHub Actions runs the unittest suite against PostgreSQL 17 and validates Power BI report metadata. There is no linter configured, application UI, public demo, migration runner, benchmark harness, or browser-test workflow.
- The repository contains no notebooks. The private source export was found in a separate Desktop checkout and read-only processed through a disposable test database; it is not part of this repository.
- The database schema has an event table and a basic successful-load audit table. It does not record unchanged counts, source fingerprints, run status/failure, timing, or data-quality summaries. A concurrent-load guard and orchestrated one-command workflow are absent.
- The loader UPSERT is transactional and supports overlapping exports and changed event rows, but fingerprinting/checkpointing are absent. The cleaner uses chunked CSV reads but retains cleaned chunks and all seen IDs in memory until writing Parquet.
- Agent SQL is fixed and parameterized and results stay local. The CLI has no multi-turn state. No live LLM calls are planned for this task without separate authorization.
- The Power BI report is a private manual snapshot; native Power BI Desktop refresh is not available for verification on this macOS host. No public report link or private screenshot will be added.
- The private CSV exists in the Desktop main checkout, but not in this feature worktree. It will only be read by tests that write temporary Parquet and use a disposable database. It will not be copied into Git or queried through the existing personal database.
- Docker Engine 29.7.2 is available. Other projects have running containers, so Music Insights verification will use a uniquely named disposable PostgreSQL 17 container and stop only that container afterward.

## Implementation approach

1. Add backward-compatible, versioned database migration support for richer ETL run tracking and serialize concurrent loads.
2. Make the pipeline configurable by private source path and database environment, atomic at Parquet output, schema-aware, incremental by stable event ID, and runnable through one orchestration command with machine-readable quality/run results.
3. Add reproducible safe aggregate benchmarks with PostgreSQL plans and environment metadata; do not introduce indexes without measured evidence.
4. Add deterministic synthetic demo-data generation and an isolated synthetic demo database/configuration.
5. Add a lightweight Streamlit interface over analytics views and fixed agent tools, with explicit demo/private mode separation and conversation/session reset handling.
6. Expand meaningful unit/integration/UI coverage and CI without requiring private data, secrets, or paid APIs.
7. Update Power BI and security docs, add diagrams/data dictionary, and make the README point to current evidence.
8. Run applicable end-to-end checks. Record every missing platform capability as BLOCKED, NOT VERIFIED, or a manual action; do not deploy or publish a release.

## Acceptance criteria

- Existing loader, CLI, SQL views, and Power BI metadata tests remain green.
- A disposable PostgreSQL 17 run verifies full private-export reconciliation when the local source file is available, plus same-file idempotency and changed/overlapping-file behavior. The existing personal database remains untouched.
- Failed and interrupted ETL attempts are observable; the successful run has counts, fingerprint, duration, and quality summary.
- Synthetic demo data is fixed-seed, reproducible, clearly labeled, and isolated from private database configuration.
- The UI uses the real approved views in private mode and synthetic records only in demo mode; it exposes no arbitrary SQL and makes no paid LLM call by default.
- README/docs accurately distinguish historical full-export and live-LLM results from current locally reproduced results.
- No private input, credentials, data-bearing Power BI cache, or generated real listening rows are staged.
- No public deployment, cloud resource, release, direct main push, or merge occurs in this work.
