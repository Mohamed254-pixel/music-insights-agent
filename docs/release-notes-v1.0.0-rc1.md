# Music Insights Agent v1.0.0-rc1 (local candidate)

This is a local release-candidate note, not a published GitHub release.

## Included

- One-command ETL orchestration with streaming CSV-to-Parquet cleaning, run audit metadata, versioned migration, staging UPSERT, idempotent accounting, quality summary, and analytics reconciliation.
- Reproduced private-export verification on disposable PostgreSQL 17, with current results and date-coverage caveats.
- Eight-query PostgreSQL EXPLAIN/ANALYZE benchmark harness and sanitized JSON result.
- Fixed-seed fictional event generator and isolated synthetic PostgreSQL initializer.
- Six-page Streamlit dashboard with fixed read-only analytics queries and deterministic offline demo assistant.
- Playwright browser suite for all six pages at 375×812, 390×844, 768×1024, and 1440×900, including search, filters, assistant and data-quality reporting.
- Genuine synthetic-only desktop and mobile screenshots with readable dark-theme form, assistant, and metric text.
- Demo/private DSN overlap checks, explicit TLS requirements for remote PostgreSQL, and server-side Streamlit Secrets support.
- Updated deployment, data-model, testing, security, Power BI, agent, and portfolio documentation with verified limits and manual steps.

## Known gaps before production deployment

No public hosting, user authentication, scheduled Power BI refresh, Windows Desktop refresh, live OpenAI reevaluation, full accessibility audit, dependency scanner, or production network/backup/monitoring controls are included. A free-tier synthetic demo plan is documented, but no resources were created. Private mode is intended for trusted local use only. The full-export metrics are documented from the prior December 2 run; this worktree did not contain the private CSV for another full-export run.
