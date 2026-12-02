# Power BI final verification

## Repository evidence

- The native PBIP report and semantic model remain present under `powerbi/`; its three page definitions, 16 measures, PostgreSQL parameters, and metadata are checked by `python powerbi/validate_project.py --schemas`.
- The separate saved Power BI web report and its three pages remain documented in [`README.md`](README.md) and [`verification.md`](verification.md). That historical browser snapshot was private and is not embedded here.
- This task reran the repository schema validator. It did not refresh the private source into Power BI or recapture the private report.

## Not verified here

The available machine is macOS. Native Power BI Desktop refresh/render requires Windows Power BI Desktop; this task did not claim to open or validate it. The Power BI Service snapshot is manual and no automatic refresh or public sharing is configured. Power BI Service cannot connect to this Mac's loopback PostgreSQL host.

## Manual Windows verification

1. Start/load the private PostgreSQL database locally or use a trusted reachable database host.
2. Open `powerbi/MusicInsights.pbip` in Power BI Desktop on Windows.
3. Enter the reachable PostgreSQL server and database in the model parameters. Enter credentials only in the Desktop credential prompt; never save them in PBIP source.
4. Refresh and inspect all three pages: Listening Overview, Track Explorer, and Devices & Data Coverage.
5. Reconcile total eligible events, capped hours, unique tracks, skip rate, dated/undated counts, and slicer combinations against `sql/powerbi_checks.sql` for the same snapshot.
6. Confirm date coverage is disclosed and undated events are not assigned to a month. Keep the report private.

This process is not a configured scheduled-refresh workflow. Do not publish the personal dataset publicly.
