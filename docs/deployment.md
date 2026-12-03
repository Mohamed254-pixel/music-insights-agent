# Synthetic demo deployment preparation

## Recommended architecture

- **App:** Streamlit Community Cloud, repository `Mohamed254-pixel/music-insights-agent`, entry point `app.py`.
- **Database:** the existing Neon Free project, with an isolated `music_insights_demo` database initialized only from `scripts/generate_demo_data.py` output and `sql/demo_schema.sql`.
- **App role:** dedicated `music_insights_web` login with SELECT on approved analytics views only.
- **App mode:** `MUSIC_INSIGHTS_MODE=demo`; the deterministic assistant makes no provider requests.
- **Secrets:** configured in Streamlit's server-side Secrets settings. The app reads `st.secrets` without displaying values. Never configure private or admin DSNs there.

As checked December 2, 2026, Streamlit Community Cloud is described by its provider as free to deploy and share. Its deployment docs support selecting Python versions still receiving security updates, including Python 3.13 at this review date, and configuring app secrets through Advanced settings. Neon Free is listed at $0/month and includes 100 CU-hours per project, 1 GB PostgreSQL storage per project (20 GB account total), and 5 GB public network transfer per project; compute scales to zero after five minutes. The 1,200-row synthetic dataset should fit storage, but public usage could exceed compute or transfer allowances, so **$0 is only an allowance-bounded estimate**, not a guarantee. Free-plan history and monitoring are limited. Verify current [Streamlit deployment steps](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [Streamlit secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management), and [Neon plan limits](https://neon.com/docs/introduction/plans) before provisioning.

## Neon setup verified locally

On December 2, 2026, the existing Neon project was configured from the ignored local `.env`; no credentials were added to the repository. The repository initializer loaded only the fixed-seed synthetic dataset.

| Check | Verified result |
| --- | --- |
| Database | `music_insights_demo` created in the existing Neon project |
| Data | 1,200 synthetic events; 1,132 dated events; 36 monthly groups; 4 device groups |
| Initializer role | Dedicated `music_demo_admin`; no superuser or database-creation privilege; credentials remain local |
| Web role | `music_insights_web`; no superuser, database/role creation, replication, bypass-RLS, inheritance, or role memberships |
| Web grants | SELECT on the four analytics views and synthetic metadata view; no SELECT on the base event table; no INSERT, database CREATE, or public-schema CREATE privilege |
| Connection | TLS active for both admin and web connections; app connection requires TLS |
| Analytics | Summary, monthly, track, device, and deterministic assistant queries succeeded against Neon |
| Assistant | Deterministic synthetic-data response; no LLM/provider request |

Remote browser verification on December 2, 2026: all 3 Playwright tests passed against the synthetic Neon database. The suite checks six pages at 375×812, 390×844, 768×1024, and 1440×900; chart and metric rendering; search; the device filter; offline assistant; synthetic pipeline-quality reporting; and horizontal overflow. The test was corrected to use a fresh Streamlit session for each viewport and to wait for the device control to render before verifying its selected value. Local Docker demo configuration remains separate, and local private database settings were not changed.

## Remaining manual Streamlit Community Cloud steps

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) and choose **Create app → `Mohamed254-pixel/music-insights-agent` → `main` → `app.py`**.
2. Under **Advanced settings**, select Python 3.13 and add these two values to **Secrets**. Copy the read-only URL from the ignored local `.env` value named `NEON_DEMO_DATABASE_URL`; do not use either admin URL or a private database URL.

   ```toml
   MUSIC_INSIGHTS_MODE = "demo"
   DEMO_DATABASE_URL = "<value of NEON_DEMO_DATABASE_URL from ignored local .env>"
   ```

   Do not add `DATABASE_URL`, `WEB_DATABASE_URL`, `AGENT_DATABASE_URL`, an admin URL, or an OpenAI key. The application reads Streamlit secrets server-side and does not render them. Root `requirements.txt` is the deployment dependency file.
3. Deploy, then verify the synthetic-data banner, all six pages, and the offline-assistant disclosure in the hosted app. The remote database role and TLS connection have already been checked from this project environment; hosted behavior still needs the account-side check.
4. To roll back, stop/delete the Streamlit app. If you also choose to remove the demo database, delete only the dedicated `music_insights_demo` database/project. Do not create or retain a private-data copy there.

## Private mode

Do not deploy private mode through this demo architecture. The app has no user authentication/authorization layer and can display personal listening history. Keep private mode local and trusted until access control and network restrictions have been implemented and reviewed.

## Status

Code, local synthetic database setup, role restrictions, and offline assistant are locally implemented. No hosting account was accessed, no paid resources were created, and no app/database was deployed. Actual Neon initialization, cloud secrets, hosted TLS, deployment health, usage, and rollback remain unverified manual steps. Community Cloud's currently offered Python versions may change; confirm Python 3.13 is selectable when creating the app.
