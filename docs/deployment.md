# Synthetic demo deployment preparation

## Recommended architecture

- **App:** Streamlit Community Cloud, repository `Mohamed254-pixel/music-insights-agent`, entry point `app.py`.
- **Database:** a separate Neon Free PostgreSQL project/database named `music_insights_demo`, initialized only from `scripts/generate_demo_data.py` output and `sql/demo_schema.sql`.
- **App role:** dedicated `music_insights_web` login with SELECT on approved analytics views only.
- **App mode:** `MUSIC_INSIGHTS_MODE=demo`; the deterministic assistant makes no provider requests.
- **Secrets:** configured in Streamlit's server-side Secrets settings. The app reads `st.secrets` without displaying values. Never configure private or admin DSNs there.

As checked December 2, 2026, Streamlit Community Cloud is described by its provider as free to deploy and share. Its deployment docs support selecting Python versions still receiving security updates, including Python 3.13 at this review date, and configuring app secrets through Advanced settings. Neon Free is listed at $0/month and includes 100 CU-hours per project, 1 GB PostgreSQL storage per project (20 GB account total), and 5 GB public network transfer per project; compute scales to zero after five minutes. The 1,200-row synthetic dataset should fit storage, but public usage could exceed compute or transfer allowances, so **$0 is only an allowance-bounded estimate**, not a guarantee. Free-plan history and monitoring are limited. Verify current [Streamlit deployment steps](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [Streamlit secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management), and [Neon plan limits](https://neon.com/docs/introduction/plans) before provisioning.

## Exact manual setup steps (not executed)

1. After repository changes are reviewed and pushed with approval, create a Neon **Free** project and a database named `music_insights_demo`. Do not import the Apple Music export, private Parquet files, backups, or private database.
2. Generate demo data locally and initialize only the Neon demo database. The initializer requires a dedicated demo owner DSN and app-role password; it accepts only the `music_insights_demo` target and `DEMO-` event IDs. Use `scripts/generate_demo_data.py`, then run the SQL in `sql/demo_schema.sql` and follow `src/web/provision.py` grants (or run `python -m scripts.init_demo_database` with the documented demo-only environment values). Keep the owner DSN local; never put it in Streamlit.
3. In Neon, create/use the `music_insights_web` connection, grant only SELECT on the approved demo analytics views, and confirm it cannot read `public.demo_listening_events` or write to any object. Use Neon's TLS connection string; include `sslmode=require` or a stronger libpq mode. The app refuses remote PostgreSQL URLs without an explicit TLS mode.
4. In Streamlit Community Cloud choose **Create app → `Mohamed254-pixel/music-insights-agent` → approved branch → `app.py`**. Under **Advanced settings**, select **Python 3.13** and paste the following TOML into **Secrets** (replace the placeholder only in the host UI):

   ```toml
   MUSIC_INSIGHTS_MODE = "demo"
   DEMO_DATABASE_URL = "postgresql://music_insights_web:<generated-password>@<neon-host>/music_insights_demo?sslmode=require"
   ```

   Do not add `DATABASE_URL`, `WEB_DATABASE_URL`, `AGENT_DATABASE_URL`, `ADMIN_DATABASE_URL`, or an OpenAI key. The application reads Streamlit secrets server-side and does not render them. Root `requirements.txt` is the deployment dependency file.
5. After launch, manually check the synthetic-data banner, all six pages, offline-assistant disclosure, role grants, TLS connection, and provider usage. Verify no private records are accessible. This check has not been run because no cloud account or resources were accessed.
6. To roll back, stop/delete the Streamlit app and delete the dedicated Neon demo project. Do not create or retain a private-data copy there.

## Private mode

Do not deploy private mode through this demo architecture. The app has no user authentication/authorization layer and can display personal listening history. Keep private mode local and trusted until access control and network restrictions have been implemented and reviewed.

## Status

Code, local synthetic database setup, role restrictions, and offline assistant are locally implemented. No hosting account was accessed, no paid resources were created, and no app/database was deployed. Actual Neon initialization, cloud secrets, hosted TLS, deployment health, usage, and rollback remain unverified manual steps. Community Cloud's currently offered Python versions may change; confirm Python 3.13 is selectable when creating the app.
