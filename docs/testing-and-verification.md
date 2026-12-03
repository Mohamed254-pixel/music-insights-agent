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

## December 2, 2026 verification

The current worktree run on disposable PostgreSQL completed **63 unit/integration/regression tests: 62 passed, 0 failed, 1 skipped**. The skipped case is full-private-export integration because the raw CSV is not in this worktree. The earlier December 2 full-export run remains documented separately; this turn did not rerun it. The independent Playwright suite completed **3 tests passed, 0 failed, 0 skipped**, covering six pages at all four requested viewports plus interactions. The fixed-seed synthetic web database was used for every browser screenshot.

Power BI schema validation passed for **3 pages, 32 visuals, and 41 schema files**. Recorded-plan offline agent evaluation passed **24/24** without an LLM request. A clean project-named Docker Compose run built the demo app, initialized 1,200 synthetic events, reported both services healthy, and returned HTTP 200 from `/_stcore/health`; only the temporary test containers and volume were removed afterward.

No paid live API evaluation or public deployment ran. Windows Power BI Desktop refresh remains a manual step. Browser checks verify layout overflow and the tested interactions; they are not a full accessibility audit. GitHub Actions push run [#10](https://github.com/Mohamed254-pixel/music-insights-agent/actions/runs/47002167253) and pull-request run [#11](https://github.com/Mohamed254-pixel/music-insights-agent/actions/runs/47002313329) both passed on feature commit `42d53af`; both include the Chromium browser job. See the [final report](final-engineering-report.md) and [ETL evidence](final-etl-verification.md).
