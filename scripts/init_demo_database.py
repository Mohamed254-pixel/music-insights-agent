"""Load only the fixed-seed fictional dataset into the isolated demo database."""

import csv
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import conninfo_to_dict

from src.web.provision import provision


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "data" / "sample" / "demo_events.csv"


def _same_database(left, right):
    a, b = conninfo_to_dict(left), conninfo_to_dict(right)
    return all(a.get(k, "") == b.get(k, "") for k in ("host", "port", "dbname"))


def initialize(admin_url, app_url, web_password, csv_file=DEFAULT_CSV, seed=20261202):
    admin = conninfo_to_dict(admin_url)
    app = conninfo_to_dict(app_url)
    if admin.get("dbname") != "music_insights_demo" or app.get("dbname") != "music_insights_demo":
        raise ValueError("Demo initialization is restricted to music_insights_demo.")
    if admin.get("user") != "music_demo_admin" or app.get("user") != "music_insights_web":
        raise ValueError("Use the dedicated demo administrator and web logins.")
    for key in ("DATABASE_URL", "AGENT_DATABASE_URL", "WEB_DATABASE_URL", "ADMIN_DATABASE_URL"):
        private_url = os.getenv(key)
        if private_url and _same_database(admin_url, private_url):
            raise ValueError("Demo target overlaps a configured private database.")

    rows = []
    with Path(csv_file).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows.append((
                row["event_id"], row["listening_date"] or None, row["song_name"],
                row["album_name"], row["device_type"], int(row["listening_duration_ms"]),
                row["is_skipped"].lower() == "true",
                row["is_natural_end"].lower() == "true", float(row["completion_percent"]),
            ))
    if not rows or any(not row[0].startswith("DEMO-") for row in rows):
        raise ValueError("Demo CSV is empty or contains non-demo event IDs.")
    dated = sum(row[1] is not None for row in rows)
    with psycopg.connect(admin_url) as connection:
        connection.execute((ROOT / "sql" / "demo_schema.sql").read_text(encoding="utf-8"))
        connection.execute("TRUNCATE demo_listening_events, demo_dataset_metadata")
        connection.cursor().executemany(
            """INSERT INTO demo_listening_events
               (event_id, listening_date, song_name, album_name, device_type,
                listening_duration_ms, is_skipped, is_natural_end, completion_percent)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            rows,
        )
        connection.execute(
            "INSERT INTO demo_dataset_metadata (singleton, seed, row_count, dated_events) VALUES (TRUE,%s,%s,%s)",
            (seed, len(rows), dated),
        )
    view_count = provision(
        admin_url, web_password, include_pipeline=False, include_demo_metadata=True
    )
    return {"rows": len(rows), "dated_events": dated, "views": view_count}


def main():
    load_dotenv(ROOT / ".env", override=False)
    admin_url = os.getenv("DEMO_ADMIN_DATABASE_URL")
    app_url = os.getenv("DEMO_DATABASE_URL")
    password = os.getenv("DEMO_WEB_PASSWORD")
    if not admin_url or not app_url or not password:
        raise SystemExit("Set DEMO_ADMIN_DATABASE_URL, DEMO_DATABASE_URL, and DEMO_WEB_PASSWORD in ignored .env.")
    result = initialize(admin_url, app_url, password)
    print(f"Demo database initialized with {result['rows']:,} synthetic events; app role has SELECT on {result['views']} views.")


if __name__ == "__main__":
    main()
