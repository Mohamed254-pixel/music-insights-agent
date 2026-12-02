"""Provision a narrowly scoped read-only web role using an admin DSN."""

import os

import psycopg
from psycopg import sql
from dotenv import load_dotenv

from src.web.db import ROOT


def provision(database_url, password, *, include_pipeline=True, include_demo_metadata=False):
    if not password or len(password) < 24:
        raise ValueError("WEB_DB_PASSWORD must contain at least 24 characters.")
    with psycopg.connect(database_url) as connection:
        role = connection.execute(
            "SELECT oid FROM pg_catalog.pg_roles WHERE rolname='music_insights_web'"
        ).fetchone()
        if role:
            connection.execute(sql.SQL(
                "ALTER ROLE music_insights_web WITH LOGIN PASSWORD {} NOINHERIT NOSUPERUSER "
                "NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5"
            ).format(sql.Literal(password)))
        else:
            connection.execute(sql.SQL(
                "CREATE ROLE music_insights_web WITH LOGIN PASSWORD {} NOINHERIT NOSUPERUSER "
                "NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 5"
            ).format(sql.Literal(password)))
        connection.execute("ALTER ROLE music_insights_web SET default_transaction_read_only='on'")
        connection.execute("ALTER ROLE music_insights_web SET statement_timeout='5s'")
        connection.execute("ALTER ROLE music_insights_web SET lock_timeout='1s'")
        connection.execute("ALTER ROLE music_insights_web SET search_path='pg_catalog,analytics'")
        database = connection.execute("SELECT current_database()").fetchone()[0]
        connection.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO music_insights_web").format(sql.Identifier(database)))
        connection.execute("REVOKE ALL ON SCHEMA analytics FROM music_insights_web")
        connection.execute("GRANT USAGE ON SCHEMA analytics TO music_insights_web")
        connection.execute("REVOKE ALL ON ALL TABLES IN SCHEMA analytics FROM music_insights_web")
        views = [
            "valid_listening_events", "monthly_listening", "track_summary", "device_summary",
        ]
        if include_pipeline:
            views.append("dashboard_pipeline_runs")
        if include_demo_metadata:
            views.append("demo_dataset_info")
        for view in views:
            connection.execute(sql.SQL("GRANT SELECT ON analytics.{} TO music_insights_web").format(sql.Identifier(view)))
    return len(views)


def main():
    load_dotenv(ROOT / ".env", override=False)
    database_url = os.getenv("ADMIN_DATABASE_URL")
    password = os.getenv("WEB_DB_PASSWORD")
    if not database_url:
        raise SystemExit("Set ADMIN_DATABASE_URL for role provisioning.")
    count = provision(database_url, password)
    print(f"Provisioned music_insights_web with SELECT on {count} approved analytics views.")


if __name__ == "__main__":
    main()
