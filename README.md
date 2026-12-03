# Music Insights Agent

A personal-data analytics project that turns an Apple Music activity export into validated Parquet and PostgreSQL analytics, a Power BI report, a constrained AI question-answering agent, and a synthetic-data web demo. It shows Python, Pandas, SQL, PostgreSQL, Docker, data quality, ETL, BI, and safe tool-based AI development.

[![Pipeline tests](https://github.com/Mohamed254-pixel/music-insights-agent/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Mohamed254-pixel/music-insights-agent/actions/workflows/tests.yml)

## Project highlights

- The latest recorded full-export verification processed 278,231 Apple Music rows, loaded 172,899 distinct `PLAY_END` events, and reconciled 160,417 analytics-eligible events against PostgreSQL. These are results from the documented December 2 run; the private export was not available to rerun during final release checks.
- Writes cleaned events incrementally to Parquet in chunks, validates the file, stages rows in PostgreSQL, then applies an event-ID UPSERT with inserted, updated, and unchanged accounting.
- Provides four PostgreSQL analytics views, data-quality summaries, ETL run audit metadata, and a sanitized pipeline status view.
- Preserves a three-page Power BI report and a fixed-tool terminal AI agent using a dedicated read-only PostgreSQL login.
- Adds a six-page Streamlit dashboard backed by fixed parameterized queries, plus a separate deterministic synthetic demo database with no private-data fallback.
- The synthetic demo was verified in Docker Compose and in the existing Neon Free project using TLS and a read-only app role. Neon has 1,200 fictional events; no public Streamlit deployment or Power BI Desktop refresh is claimed.

## Results and visual evidence

The screenshots below are genuine Chromium captures of the fixed-seed synthetic demo. They contain no private listening history.

**Desktop overview (1440 × 900):** metrics, date coverage, and aggregate charts.

![Synthetic demo desktop overview](docs/portfolio/screenshots/web-overview-desktop-1440x900.png)

**Mobile overview (375 × 812):** responsive KPI layout with no horizontal overflow.

![Synthetic demo mobile overview](docs/portfolio/screenshots/web-overview-mobile-375x812.png)

**Desktop assistant:** deterministic synthetic answer with the no-LLM disclosure.

![Offline synthetic assistant](docs/portfolio/screenshots/web-assistant-desktop-1440x1200.png)

An earlier local capture of the overview and assistant is also retained for reference:

![Synthetic demo overview](docs/portfolio/screenshots/synthetic-demo-overview.png)

The offline demo assistant displays its synthetic-data and no-LLM status explicitly.

![Synthetic demo assistant](docs/portfolio/screenshots/synthetic-demo-assistant.png)

### Reproduced private-export pipeline verification

This local run used the private source file only as input, wrote Parquet under `/tmp`, and loaded a disposable PostgreSQL 17 container. No row-level data, source hash, or private listening details are committed. See [the full run record](docs/final-etl-verification.md).

| Check | December 2, 2026 result |
| --- | ---: |
| Source records read | 278,231 |
| Non-`PLAY_END` records filtered | 105,332 |
| `PLAY_END` records | 172,899 |
| Missing / duplicate event IDs removed | 0 / 0 |
| Rows loaded | 172,899 |
| Analytics-eligible events | 160,417 |
| Eligible records without timestamps | 56,679 (64.67% date coverage) |
| Missing or invalid durations retained | 5,972 |
| Durations over media length | 2,378 |
| Repeated identical load | 0 inserted, 0 updated, 172,899 unchanged |
| Pandas-to-SQL reconciliation | Exact for event count and capped duration; monthly, track, and device counts reconciled |
| One observed pipeline runtime / peak process RSS | 13.04 seconds / 396 MiB |
| Generated Parquet / resulting database size | 15.31 MB / 81.43 MB |

The older [October verification report](docs/verification.md) records different duration counts. The December 2 record is the latest reproduced full-export run; it was not repeated during this finalization because the private CSV was unavailable. Do not combine results across runs.

### Verified SQL analytics result

The query below ran against the disposable PostgreSQL database populated from the same private export. Only all-time aggregates are recorded; no song, album, or device labels are published.

| Aggregate from `analytics.valid_listening_events` | Result |
| --- | ---: |
| Eligible listening events | 160,417 |
| Unique song/album pairs | 16,723 |
| Capped listening hours | 3,472.07 |
| Skipped events / count-weighted skip rate | 31,043 / 19.35% |
| Dated / undated eligible events | 103,738 / 56,679 |

These results reconcile with the cleaner's eligibility, capped-duration, date-coverage, and skip classifications. The [SQL analytics definitions](sql/analytics_views.sql) and [Power BI verification queries](sql/powerbi_checks.sql) are reviewable in the repository.

### Synthetic demo database verification

The separate fixed-seed dataset contains 1,200 fictional events, 1,132 with dates. Neon analytics returned 36 monthly groups and 4 device groups. The app role queried the approved analytics views over TLS but could not read the base event table or perform writes. This was a database and app verification, not a public deployment.

## Architecture

```mermaid
flowchart LR
    A[Private Apple Music CSV] --> B[Python + chunked Pandas cleaning]
    B --> C[Temporary Parquet]
    C --> D[Schema and quality validation]
    D --> E[PostgreSQL staging]
    E --> F[Transactional event-ID UPSERT]
    F --> G[ETL run metadata + reconciliation]
    F --> H[Four analytics views]
    H --> I[Power BI report<br/>saved; refresh is manual]
    H --> J[Terminal AI tools<br/>fixed parameterized SQL]
    J --> K[Dedicated read-only agent role]
    H --> L[Streamlit analytics app]
    L --> M[Read-only web role]
    N[Fixed-seed fictional CSV] --> O[Separate demo PostgreSQL]
    O --> L
    P[Question] --> Q[LLM selects approved function]
    Q --> J
    P2[Demo question] --> R[Deterministic offline assistant]
    R --> O
```

The public-safe demo cannot use the private database URL as a fallback and requires the dedicated `music_insights_demo` database and `music_insights_web` role. The live agent's LLM receives the question and approved tool schema; database query results stay local.

## Stack

Python 3.13 · Pandas · PyArrow / Parquet · PostgreSQL 17 · Psycopg · SQL · Docker Compose · Power BI · Streamlit · Plotly · OpenAI Responses API · GitHub Actions

## ETL and data quality

`python -m src.run_pipeline` performs CSV schema validation, chunked cleaning, temporary Parquet generation, migrations and view setup, staging load, UPSERT, data-quality summary, and cross-view reconciliation. The source CSV is not modified. Source file fingerprints and run statuses are stored for auditing, but private file paths and hashes are omitted from the web status view.

The analytics grain is one unique `PLAY_END` event. Events with missing timestamps remain in all-time, track, and device totals; monthly and date-filtered results use dated events only. Dates are never inferred. Missing or invalid duration and over-media duration counts are quality warnings; missing timestamp coverage is an expected source limitation. The reproduced eligible population has 64.67% timestamp coverage.

The principal tradeoffs—event grain, duration selection, missing-date handling, incremental state, and demo/private separation—are documented in [engineering decisions](docs/engineering-decisions.md).

## PostgreSQL analytics

- `analytics.valid_listening_events`: eligible positive-duration events, with duration capped to media length where available.
- `analytics.monthly_listening`: dated monthly events, unique track names, minutes, skip, and natural-end metrics.
- `analytics.track_summary`: event counts, capped minutes, completion, skip, and last local timestamp by song/album.
- `analytics.device_summary`: event counts, capped minutes, skip, and first/last local timestamp by device.

A repeat load is event-ID based, not timestamp based, because source timestamp coverage is incomplete. It stages and compares source values: identical records are unchanged, changed existing IDs update, and new IDs insert. See [incremental ingestion](docs/incremental-ingestion.md) and [data model](docs/data-model.md).

## Power BI

The repository contains a three-page native PBIP report and a separate saved web report. The report definitions and measures are in [`powerbi/`](powerbi/README.md). Schema validation is automated, but native Desktop refresh and visual verification require Power BI Desktop on Windows and remain unverified in this environment. The cloud snapshot is manual; automatic refresh is not configured. Details: [Power BI final verification](powerbi/final-verification.md).

## AI analytics agent

The terminal agent uses the OpenAI Responses API to select exactly one approved tool and validated arguments. Application-owned SQL templates use bound parameters and run through a restricted SELECT-only role in read-only transactions. The model cannot submit SQL. Supported tool families cover track rankings, monthly listening, device usage, skip rates, and limited date/device filters. Unsupported or ambiguous requests are clarified or refused.

The live LLM evaluation results in the historical [Milestone 5 record](docs/milestone-5-agent.md) are finite dated checks, not a general accuracy guarantee. This completion did not incur API charges or repeat live evaluation. In the synthetic web demo, the assistant is deterministic and offline.

## Web app and local synthetic demo

The Streamlit app has Overview, Listening Analytics, Track Explorer, Device Analytics, AI Music Assistant, and Data Pipeline & Quality pages. Analytics use the read-only web role. Demo mode uses only fictional records and no API key; its pipeline page describes synthetic data setup rather than presenting it as monitored ETL.

1. Install project and web requirements, then copy the environment template:

   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   python -m pip install -r requirements-web.txt
   test -f .env || cp .env.example .env
   ```

2. Set unique local passwords in ignored `.env`, then start the isolated demo database:

   ```bash
   docker compose --profile demo up -d demo-postgres
   python -m scripts.init_demo_database
   ```

3. Run the UI:

   ```bash
   MUSIC_INSIGHTS_MODE=demo streamlit run app.py
   ```

   Or start the containerized demo after initialization:

   ```bash
   docker compose --profile demo up --build -d web-demo
   ```

The generator is reproducible with `python scripts/generate_demo_data.py --seed 20261202`. Demo schema and web role are separate from the private stack. Private mode requires `WEB_DATABASE_URL` for dashboard pages and only enables paid LLM calls after the user explicitly toggles them on. For a public synthetic-only deployment plan and current free-tier estimate, see [deployment assessment](docs/deployment.md). If `.env` already exists, keep it and add only missing demo keys from `.env.example` rather than overwriting credentials.

## Verification

```bash
python -m unittest discover -s tests -t . -v
python powerbi/validate_project.py --schemas
python -m evals.run_agent
```

The Playwright browser suite is a separate command because it starts its own Streamlit process. Point it only at the isolated synthetic demo login, after initializing that database:

```bash
RUN_BROWSER_E2E=1 E2E_DEMO_DATABASE_URL="$TEST_DEMO_DATABASE_URL" \
  python -m unittest tests.browser_e2e -v
```

It checks all six pages at 375×812, 390×844, 768×1024, and 1440×900, including overflow, charts, navigation, track search, device filters, the offline assistant, and synthetic quality reporting. To regenerate the committed captures, also set `CAPTURE_BROWSER_SCREENSHOTS=1`. GitHub Actions installs Chromium and runs this suite after initializing the synthetic database.

PostgreSQL integration tests use a disposable database from `TEST_DATABASE_URL`. Demo database and app integration tests are opt-in via `TEST_DEMO_ADMIN_DATABASE_URL`, `TEST_DEMO_DATABASE_URL`, and `TEST_DEMO_WEB_PASSWORD`. The full-export check requires your private local CSV. CI does not require private data or call OpenAI. Exact results and boundaries: [testing report](docs/testing-and-verification.md), [benchmark report](docs/performance-benchmarks.md), and [final engineering report](docs/final-engineering-report.md).

Release scope and limitations are summarized in the [v1.0.0 release notes](docs/release-notes-v1.0.0.md).

Final local verification for this release candidate: **63 regression and integration tests run, 62 passed, 0 failed, and 1 skipped** (private-export integration; source CSV unavailable); **3/3 Playwright browser tests passed** across four viewport sizes, all six pages, search, device filter, offline assistant, and data-quality reporting; **24/24 recorded-plan agent evaluation cases passed offline**; and Power BI schema validation passed for 3 pages, 32 visuals, and 41 files. The demo Docker app build and health check passed. These checks did not call the paid LLM API or deploy the public app.

## Privacy, limitations, next steps

Apple Music history is personal data. Raw exports, Parquet snapshots, `.env`, Power BI caches, and database dumps must remain local/private. The committed demo CSV is fictional and seed-reproducible. Do not publish the private Power BI report or connect a public app to the personal database.

Portfolio implementation is demonstrated locally and against the isolated synthetic Neon database. This is not a production deployment: no public Streamlit app was created, live OpenAI evaluation was not repeated, and native Power BI Desktop refresh remains unverified. Full-export results are from the prior local run; the private CSV was absent for final verification. Keep private mode local because the application has no user-authentication layer. See the [security review](docs/security-and-privacy.md), [deployment preparation](docs/deployment.md), and [final engineering report](docs/final-engineering-report.md) for verified results and limits.
