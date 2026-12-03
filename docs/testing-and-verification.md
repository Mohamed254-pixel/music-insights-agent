# Testing and verification

## Commands

```bash
python -m unittest discover -s tests -t . -v
python powerbi/validate_project.py --schemas
python -m evals.run_agent
```

Optional full-export verification requires the local private export. PostgreSQL unit/integration tests require `TEST_DATABASE_URL` with permission to create/drop disposable databases. Synthetic demo role, database, queries, and rendered app tests run when all of `TEST_DEMO_ADMIN_DATABASE_URL`, `TEST_DEMO_DATABASE_URL`, and `TEST_DEMO_WEB_PASSWORD` point to an isolated PostgreSQL database; do not point these at production.

## CI configuration

GitHub Actions installs the base/web/dev requirements, starts PostgreSQL 17, creates a separate synthetic demo database, runs unittest discovery, installs Chromium, runs `tests.browser_e2e`, and validates the Power BI project schemas. CI does not need private Apple Music files or a live OpenAI key. The browser suite runs after the demo fixture initializer and receives only the demo web-role URL.

## December 2, 2026 final release verification

- Unit, regression, and PostgreSQL integration suite: **63 tests run, 62 passed, 0 failed, 1 skipped**. The skipped case needs the private Apple Music export, which was not available for this run. A temporary PostgreSQL 17 container supplied the disposable integration database and was removed afterward. Demo integration checks used the isolated local synthetic demo database.
- Playwright: **3/3 tests passed** against the existing Neon synthetic database. Coverage includes all six pages at 375×812, 390×844, 768×1024, and 1440×900, responsive overflow checks, metrics/charts, track search, device filter, offline assistant, and data-quality reporting. Each viewport uses a fresh browser session; selectors wait for rendered controls.
- Offline agent evaluation: **24/24 recorded-plan cases passed** using a temporary disposable PostgreSQL fixture. No LLM request was made.
- Power BI schema validation: **3 pages, 32 visuals, and 41 files** validated. This does not verify Desktop refresh/render; Power BI Desktop is Windows-only in the documented workflow.
- Security checks: `pip-audit` reported no known vulnerabilities in declared Python requirements; a pattern-based scan of reachable Git history and working-tree source found no production-like credentials, private-export paths, or cache artifacts. `.env` remains ignored and is not tracked.
- Docker: the existing synthetic PostgreSQL container was healthy. The demo web image built and its `/_stcore/health` endpoint returned HTTP 200. The temporary web container was stopped afterward; the local demo database remains running.
- Neon: TLS was active for both database roles. The read-only web role queried the approved analytics views; it could not read the base event table or insert, update, delete, truncate, create a database, or create in the public schema. The database contains only 1,200 fixed-seed synthetic events.

The full-export metrics elsewhere in the repository are from the documented December 2 private-data run and were not repeated because the private source CSV was absent. No paid OpenAI evaluation or public Streamlit deployment ran. Browser checks are not a full accessibility audit. Release PR [#3](https://github.com/Mohamed254-pixel/music-insights-agent/pull/3) passed GitHub Actions run [#16](https://github.com/Mohamed254-pixel/music-insights-agent/actions/runs/47022545598), including the PostgreSQL-backed regression suite, Chromium browser verification, and Power BI schema validation.

Earlier GitHub Actions push run [#10](https://github.com/Mohamed254-pixel/music-insights-agent/actions/runs/47002167253) and PR run [#11](https://github.com/Mohamed254-pixel/music-insights-agent/actions/runs/47002313329) passed on feature head `42d53af`; they predate the final browser-test changes and are not a substitute for checks on this release branch. See the [final report](final-engineering-report.md) and [ETL evidence](final-etl-verification.md).
