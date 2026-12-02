# Testing and verification

## Commands

```bash
python -m unittest discover -s tests -t . -v
python powerbi/validate_project.py --schemas
python -m evals.run_agent
```

Optional full-export verification requires the local private export. PostgreSQL unit/integration tests require `TEST_DATABASE_URL` with permission to create/drop disposable databases. Synthetic demo role, database, queries, and rendered app tests run when all of `TEST_DEMO_ADMIN_DATABASE_URL`, `TEST_DEMO_DATABASE_URL`, and `TEST_DEMO_WEB_PASSWORD` point to an isolated PostgreSQL database; do not point these at production.

## CI configuration

GitHub Actions installs the base and web requirements, starts PostgreSQL 17, creates a separate synthetic demo database, and runs unittest discovery plus Power BI project schema validation. CI does not need private Apple Music files or a live OpenAI key. Demo integration is explicitly pointed at `music_insights_demo` and does not load the private database.

## Current task verification

Final local integrated run: **61 tests passed, 0 failed, 0 skipped in 88.641 seconds**. It included the private-export test against a disposable PostgreSQL database, demo data/role/app integration, and all Streamlit AppTest pages. The Docker demo image built and its app health endpoint returned HTTP 200. Separate checks: Power BI schema validation passed for 3 pages/32 visuals/41 files; recorded-plan agent evaluation passed 24/24 without a model request; Python compilation and Compose config validation passed. See [final engineering report](final-engineering-report.md) and [ETL run details](final-etl-verification.md).

## Not covered

Playwright/browser tests at 375×812, 390×844, 768×1024, and 1440×900 have not been added. The local in-app browser confirmed the synthetic overview and assistant pages render and captured portfolio screenshots, but this is not equivalent to responsive browser automation or accessibility audit. No external paid API evaluation ran. Desktop Power BI refresh remains a Windows-only manual step.
