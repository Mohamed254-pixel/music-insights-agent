# Music Insights Agent v1.0.0

## Release summary

Music Insights Agent is an end-to-end data engineering portfolio project for cleaning Apple Music activity exports, loading validated event data into PostgreSQL, defining analytics, and exploring results through Power BI, a constrained terminal agent, and a synthetic-data Streamlit demo.

## Included

- Chunked CSV-to-Parquet transformation with event validation, duration classification, quality summaries, and reproducible outputs.
- PostgreSQL staging loads with transactional event-ID UPSERTs, repeat-load accounting, migrations, run metadata, and reconciliation.
- Four analytics views for valid listening events, monthly trends, tracks, and devices.
- Fixed-tool terminal AI agent using validated arguments, parameterized SQL, and a dedicated read-only database role.
- Six-page Streamlit analytics application with fixed queries and a deterministic offline synthetic assistant.
- Isolated fixed-seed synthetic database, Docker Compose demo environment, and Neon Free demo database protected by TLS and a read-only app role.
- Power BI report definitions, automated schema validation, responsive Playwright tests, and genuine synthetic-only screenshots.
- Technical documentation for ETL, data quality, database model, security, performance, evaluation, Power BI, and deployment limitations.

## Verification at release

- Full unit/regression/integration suite: 63 tests run, 62 passed, 0 failed, 1 skipped because the private source export was unavailable.
- Browser verification: 3/3 Playwright tests passed against the synthetic Neon database, covering all six pages at four viewport sizes, chart and metric rendering, search, device selection, assistant, and data-quality reporting.
- Offline recorded-plan agent evaluation: 24/24 cases passed; no LLM API requests were made.
- Power BI schema validation: 3 pages, 32 visuals, and 41 files validated. Desktop refresh and rendering remain unverified.
- Docker Compose demo web image built and returned HTTP 200 from its health endpoint. Local synthetic PostgreSQL remained healthy.
- Neon TLS and app-role grants verified; app role cannot read the event base table or perform writes.

The full-export metrics in the README are from the separately documented December 2, 2026 run; the private export was not available to rerun during final release checks. No public Streamlit deployment, paid API evaluation, or production-readiness claim is included.

## Known limitations

- Private Apple Music exports and listening-level data are not included.
- Full-export metrics were not rerun during final release verification.
- Public Streamlit Community Cloud deployment is not performed; the app requires account-side setup of server-side demo secrets and post-deployment checks.
- Native Power BI Desktop refresh/render requires Windows and remains unverified.
- The terminal LLM agent and deterministic offline web assistant are separate interfaces; the public synthetic demo does not call an LLM.
- No full accessibility audit, production authentication, backup/monitoring setup, or production SLO testing is claimed.
