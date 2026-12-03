# Power BI final verification

## Repository evidence

- The native PBIP report and semantic model remain present under `powerbi/`; its three page definitions, 16 measures, PostgreSQL parameters, and metadata are checked by `python powerbi/validate_project.py --schemas`.
- The separate saved Power BI web report and its three pages remain documented in [`README.md`](README.md) and [`verification.md`](verification.md). That historical browser snapshot was private and is not embedded here.
- This task reran the repository schema validator. It did not refresh the private source into Power BI or recapture the private report.

## Not verified here

The available machine is macOS. Native Power BI Desktop refresh/render requires Windows Power BI Desktop; this task did not claim to open or validate it. The Power BI Service snapshot is manual and no automatic refresh or public sharing is configured. Power BI Service cannot connect to this Mac's loopback PostgreSQL host.

## Manual Windows verification

1. Start the private PostgreSQL database locally or use a trusted reachable PostgreSQL host. Confirm that `analytics.powerbi_listening_events` exists and that its source is the same export snapshot used for reconciliation.
2. On Windows, open `powerbi/MusicInsights.pbip` in Power BI Desktop and wait for the model to load.
3. Select **Home → Transform data → Manage parameters**. Set `PostgreSQL Server` to the reachable `host:port` (the checked-in default is `localhost:5432`) and `PostgreSQL Database` to the database name (default `music_insights`). Select **Apply changes**.
4. If Desktop prompts for credentials, choose the PostgreSQL/database authentication method for that trusted server and enter the credentials in the prompt. If no prompt appears, use **File → Options and settings → Data source settings → Edit Permissions** for the PostgreSQL source, then **Edit** credentials. Do not put a password, DSN, or credential in the PBIP/model source.
5. Select **Home → Refresh**. Confirm all model tables complete without errors. Inspect pages `Listening Overview`, `Track Explorer`, and `Devices & Data Coverage`; try the date/device slicers on at least one page.
6. Reconcile eligible events, capped listening hours, unique track keys, skip rate, dated and undated counts, and slicer combinations against `sql/powerbi_checks.sql` against the same database snapshot.
7. Confirm the report discloses timestamp coverage and never assigns undated events to a month. Keep the report private. Record the refresh date and test result in this file only after executing it.

This process is not a configured scheduled-refresh workflow. Do not publish the personal dataset publicly.
