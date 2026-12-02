# Public synthetic demo deployment assessment

## Recommended demo-only architecture

- **App:** Streamlit Community Cloud, linked to the GitHub repository and configured with `app.py` as the entry point.
- **Database:** a separate Neon Free PostgreSQL project/database loaded only with `scripts/generate_demo_data.py` output and `sql/demo_schema.sql`.
- **App configuration:** `MUSIC_INSIGHTS_MODE=demo` and `DEMO_DATABASE_URL` for the `music_insights_web` role. Store this credential in the host's secret settings, use TLS/verified certificate settings supported by the provider, and do not configure `DATABASE_URL`, `AGENT_DATABASE_URL`, or any private DSN.
- **LLM:** disabled; the demo assistant remains deterministic and offline.

As checked December 2, 2026, Streamlit Community Cloud is described by its provider as free to deploy and share. Neon Free is listed at $0/month and includes 100 CU-hours per project, 1 GB project storage, and 5 GB network transfer per project. A 1,200-row synthetic database is expected to fit these quotas, so estimated recurring hosting cost is **$0/month within the free limits**. This is a plan-based estimate, not a measured public workload or a guarantee: Neon Free has limited retention/monitoring and no security/compliance tier, and excess usage or plan changes may incur cost. Check current [Streamlit Community Cloud documentation](https://docs.streamlit.io/deploy/streamlit-community-cloud) and [Neon plan details](https://neon.com/docs/introduction/plans) before provisioning.

Render is an alternative, but its free PostgreSQL expires after 30 days and its free web service idles, so it is a poor fit for a persistent portfolio demo without repeated maintenance. See [Render's free service limits](https://render.com/docs/free).

## Deployment steps (not executed)

1. Review and merge the synthetic-only demo branch after approval.
2. Create a Neon Free project and database in a suitable region. Run `sql/demo_schema.sql` and initialize only generated demo data; do not upload any personal export or backup.
3. Provision the dedicated web login with SELECT on the demo analytics views. Use a newly generated URL-safe secret and store its DSN only in the Streamlit app's secret manager.
4. In Streamlit Community Cloud, select the repository, approved branch, and `app.py`; set `MUSIC_INSIGHTS_MODE=demo` and `DEMO_DATABASE_URL`. Root `requirements.txt` includes the web packages required by a normal Streamlit deployment.
5. Verify synthetic banner, all six pages, role grants, limits, app health, and database usage. Confirm no private connection string exists in the app configuration.
6. To roll back, stop or delete the Streamlit app and drop the dedicated demo database/role. There is no private-data backup in that environment.

## Private mode

Do not deploy private mode through this demo architecture. The app has no login/authorization layer, and private mode can display personal listening history. Keep private mode local and trusted until authentication, network restrictions, secret management, backup, logging, and privacy requirements are implemented and reviewed.

## Status

The code and local synthetic database setup are implemented and tested. No hosting account was accessed, no paid resources were created, and no app or database was deployed. Host-specific secret configuration, provider availability/quotas, TLS settings, deployed health checks, and rollback are therefore not verified.
