# Security and privacy review

## Controls implemented

- Private data, `.env`, Power BI caches, and database artifacts are ignored; committed demo events use synthetic `DEMO-` IDs and generic fictional track/album labels.
- `scripts/init_demo_database.py` requires the dedicated `music_insights_demo` database, `music_demo_admin` initializer, and `music_insights_web` app account. Demo mode has no fallback to private URLs and rejects targets overlapping configured private endpoints.
- The web role has `NOINHERIT`, no admin/replication/creation/bypass flags, five-connection limit, default read-only transactions, statement/lock timeouts, and SELECT on explicit analytics views. Runtime checks verify role attributes and accessible analytics objects.
- Agent and web SQL are static application-owned queries with bound user parameters and bounded limits. No model-generated SQL is executed.
- The web pipeline status projection omits file path, hash, and event-level data. Demo pipeline status is synthetic metadata, not a live run monitor.
- API/database credentials are loaded from environment; `.env.example` contains placeholders only. Private web agent calls are explicitly opt-in. The synthetic assistant makes no provider call.
- Compose binds local development ports to loopback and keeps demo PostgreSQL in a separate profile and volume.

## Remaining risks / limits

- Private mode has no user authentication, CSRF/session hardening review, or deployment access-control layer. Keep it local/trusted. Do not deploy private data publicly.
- No public hosting is configured, so network perimeter, TLS, managed secret store, database firewall, backups, and production monitoring are not implemented or verified.
- The read-only database login and app role were verified on disposable PostgreSQL; production user grants must be reviewed independently.
- No dependency vulnerability scanner was present or run. Python packages are pinned in existing requirements; OS/container image vulnerability status is not assessed.
- Browser-level prompt-injection and session isolation testing against a live OpenAI model was not performed in this task. Offline contract tests and historical finite live evaluation are separate evidence.

## Repository privacy checks

The exact source export, Parquet, `.env`, and Power BI cache were not staged. The generated sample CSV contains 1,200 fixed-seed fictional events. Screenshots show only the synthetic database. A current/history secret-pattern scan should be run during final release review; findings and exact commands are recorded in the final report without printing any matched values.
