"""Apply base schema and ordered SQL migrations transactionally."""

from pathlib import Path

import psycopg


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = PROJECT_ROOT / "sql" / "migrations"
BASE_SCHEMA = PROJECT_ROOT / "sql" / "schema.sql"


def apply_migrations(database_url, connection_factory=psycopg.connect):
    """Bootstrap the existing schema and apply each numbered migration once."""
    with connection_factory(database_url) as connection:
        connection.execute(BASE_SCHEMA.read_text(encoding="utf-8"))
        connection.execute(
            """CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        applied = {
            row[0] for row in connection.execute(
                "SELECT version FROM schema_migrations"
            ).fetchall()
        }
        versions = []
        for migration in sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9]_*.sql")):
            if migration.name in applied:
                continue
            with connection.transaction():
                connection.execute(migration.read_text(encoding="utf-8"))
                connection.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s)",
                    (migration.name,),
                )
            versions.append(migration.name)
    return versions
