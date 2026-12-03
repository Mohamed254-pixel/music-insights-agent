# Security and privacy review

## Controls implemented

- Private data, `.env`, Power BI caches, and database artifacts are ignored; committed demo events use synthetic `DEMO-` IDs and generic fictional track/album labels.
- `scripts/init_demo_database.py` requires the dedicated `music_insights_demo` database, `music_demo_admin` initializer, and `music_insights_web` app account. Demo mode has no fallback to private URLs and rejects targets overlapping configured private endpoints.
- The web role has `NOINHERIT`, no admin/replication/creation/bypass flags, five-connection limit, default read-only transactions, statement/lock timeouts, and SELECT on explicit analytics views. Runtime checks verify role attributes and accessible analytics objects.
- Agent and web SQL are static application-owned queries with bound user parameters and bounded limits. No model-generated SQL is executed.
- The web pipeline status projection omits file path, hash, and event-level data. Demo pipeline status is synthetic metadata, not a live run monitor.
- Local API/database credentials use environment variables; `.env.example` contains placeholders only. The hosted app reads its demo DSN from Streamlit's server-side `st.secrets`, and local environment variables take precedence. Private web agent calls are explicitly opt-in. The synthetic assistant makes no provider call.
- Demo configuration rejects a target overlapping `DATABASE_URL`, `AGENT_DATABASE_URL`, `WEB_DATABASE_URL`, or `ADMIN_DATABASE_URL`. Remote PostgreSQL connections require explicit TLS `sslmode`; local Compose/loopback targets are allowed without TLS.
- The committed Playwright screenshots and automated browser runs use the separate generated demo database. The demo mode never constructs an OpenAI planner or calls the OpenAI API.
- Compose binds local development ports to loopback and keeps demo PostgreSQL in a separate profile and volume.

## Remaining risks / limits

- Private mode has no user authentication, CSRF/session hardening review, or deployment access-control layer. Keep it local/trusted. Do not deploy private data publicly.
- No public Streamlit hosting is configured. Neon TLS was verified from the local app role, but a deployed network perimeter, managed secret-store setup, database firewall, backups, and production monitoring are not implemented or verified.
- The read-only database login and app role were verified on disposable PostgreSQL and the dedicated synthetic Neon database; repeat grant checks after privilege changes.
- `pip-audit` reported no known vulnerabilities in the declared Python requirements during final verification. This is a point-in-time package audit; OS and container image vulnerability status is not assessed.
- Browser-level prompt-injection and session isolation testing against a live OpenAI model was not performed in this task. Browser tests cover the synthetic offline assistant and UI flow; offline contract tests and historical finite live evaluation are separate evidence.

## Repository privacy checks

The exact source export, Parquet, `.env`, and Power BI cache were not staged. The generated sample CSV contains 1,200 fixed-seed fictional events. Screenshots show only the synthetic database. Final scans checked the staged change set and reachable Git history for credential patterns and private-data paths; only aggregate counts are reported, and no matched values are printed. These scans are pattern-based and do not establish that secrets could never be encoded in another form.
