"""Read-only database selection and runtime privilege checks for the dashboard."""

import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
ALLOWED_VIEWS = {
    "analytics.valid_listening_events",
    "analytics.monthly_listening",
    "analytics.track_summary",
    "analytics.device_summary",
    "analytics.dashboard_pipeline_runs",
    "analytics.demo_dataset_info",
}


class DashboardConfigurationError(RuntimeError):
    """Safe configuration error without any connection string values."""


def config():
    load_dotenv(ROOT / ".env", override=False)
    mode = os.getenv("MUSIC_INSIGHTS_MODE", "demo").strip().lower()
    if mode not in {"demo", "private"}:
        raise DashboardConfigurationError("MUSIC_INSIGHTS_MODE must be demo or private.")
    if mode == "demo":
        url = os.getenv("DEMO_DATABASE_URL")
        if not url:
            raise DashboardConfigurationError(
                "Demo mode requires a separate DEMO_DATABASE_URL. Private database settings are never used as a fallback."
            )
        details = conninfo_to_dict(url)
        if details.get("dbname") != "music_insights_demo" or details.get("user") != "music_insights_web":
            raise DashboardConfigurationError("Demo mode requires the dedicated demo database and read-only login.")
        for variable in ("DATABASE_URL", "AGENT_DATABASE_URL", "WEB_DATABASE_URL", "ADMIN_DATABASE_URL"):
            private_url = os.getenv(variable)
            if private_url and _same_database(url, private_url):
                raise DashboardConfigurationError("Demo database target overlaps a private database target.")
        return mode, url

    url = os.getenv("WEB_DATABASE_URL")
    if not url:
        raise DashboardConfigurationError("Private mode requires the dedicated WEB_DATABASE_URL read-only login.")
    details = conninfo_to_dict(url)
    if details.get("user") != "music_insights_web":
        raise DashboardConfigurationError("Private mode requires the dedicated music_insights_web login.")
    return mode, url


def requires_tls(url):
    """Require TLS for non-local PostgreSQL targets; permit loopback Docker/dev."""
    details = conninfo_to_dict(url)
    host = details.get("host", "").strip().lower()
    local_hosts = {"", "localhost", "127.0.0.1", "::1", "demo-postgres"}
    return host not in local_hosts


def _same_database(left, right):
    a, b = conninfo_to_dict(left), conninfo_to_dict(right)
    keys = ("host", "port", "dbname")
    if a.get("dbname") != b.get("dbname") or a.get("port", "5432") != b.get("port", "5432"):
        return False
    host_a, host_b = a.get("host", "").lower(), b.get("host", "").lower()
    local_hosts = {"", "localhost", "127.0.0.1", "::1"}
    if host_a in local_hosts and host_b in local_hosts:
        return True
    return all(a.get(k, "") == b.get(k, "") for k in keys)


def audit_web_role(connection, mode):
    identity = connection.execute(
        """SELECT current_user AS name, rolcanlogin, rolsuper, rolcreatedb,
                  rolcreaterole, rolreplication, rolbypassrls, rolinherit
           FROM pg_catalog.pg_roles WHERE rolname=current_user"""
    ).fetchone()
    if not identity or identity["name"] != "music_insights_web" or not identity["rolcanlogin"]:
        raise DashboardConfigurationError("Database login is not the approved web analytics role.")
    if any(identity[key] for key in (
        "rolsuper", "rolcreatedb", "rolcreaterole", "rolreplication", "rolbypassrls", "rolinherit"
    )):
        raise DashboardConfigurationError("Web analytics role has unsafe database attributes.")
    if connection.execute(
        "SELECT 1 FROM pg_catalog.pg_auth_members WHERE member=(SELECT oid FROM pg_catalog.pg_roles WHERE rolname=current_user)"
    ).fetchone():
        raise DashboardConfigurationError("Web analytics role must not inherit other roles.")
    if connection.execute(
        "SELECT has_database_privilege(current_database(),'CREATE') AS allowed"
    ).fetchone()["allowed"]:
        raise DashboardConfigurationError("Web analytics role has database creation access.")
    allowed = ALLOWED_VIEWS if mode == "private" else {
        "analytics.valid_listening_events", "analytics.monthly_listening",
        "analytics.track_summary", "analytics.device_summary", "analytics.demo_dataset_info",
    }
    extras = connection.execute(
        """SELECT n.nspname || '.' || c.relname AS object_name
           FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
           WHERE n.nspname='analytics' AND c.relkind IN ('r','p','v','m')
             AND pg_catalog.has_table_privilege(c.oid,'SELECT')"""
    ).fetchall()
    extra_names = {row["object_name"] for row in extras} - allowed
    if extra_names:
        raise DashboardConfigurationError("Web analytics role can read unapproved analytics objects.")
    required = allowed.intersection({
        "analytics.valid_listening_events", "analytics.monthly_listening",
        "analytics.track_summary", "analytics.device_summary",
    })
    for view in required:
        if not connection.execute(
            "SELECT has_table_privilege(%s,'SELECT') AS allowed", (view,)
        ).fetchone()["allowed"]:
            raise DashboardConfigurationError("Web analytics role is missing an approved analytics view.")
    if mode == "private" and not connection.execute(
        "SELECT has_table_privilege('analytics.dashboard_pipeline_runs','SELECT') AS allowed"
    ).fetchone()["allowed"]:
        raise DashboardConfigurationError("Web role is missing the sanitized pipeline status view.")
    if mode == "demo" and not connection.execute(
        "SELECT has_table_privilege('analytics.demo_dataset_info','SELECT') AS allowed"
    ).fetchone()["allowed"]:
        raise DashboardConfigurationError("Demo web role is missing synthetic dataset metadata access.")


@contextmanager
def readonly_connection():
    mode, url = config()
    if requires_tls(url) and conninfo_to_dict(url).get("sslmode") not in {"require", "verify-ca", "verify-full"}:
        raise DashboardConfigurationError("Remote analytics database URLs must require TLS (sslmode=require or stronger).")
    try:
        with psycopg.connect(url, connect_timeout=5, row_factory=dict_row) as connection:
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            connection.execute("SET LOCAL statement_timeout='5000ms'")
            connection.execute("SET LOCAL lock_timeout='1000ms'")
            connection.execute("SET LOCAL search_path=pg_catalog,analytics")
            audit_web_role(connection, mode)
            yield mode, connection
    except psycopg.Error:
        raise DashboardConfigurationError(
            "Read-only analytics database is unavailable. Check the selected mode and database setup."
        ) from None
