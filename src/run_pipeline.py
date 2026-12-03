"""One-command local pipeline: migrate, validate, clean, load, and reconcile."""

import argparse
import json
import os
import resource
import tempfile
import time
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

from src import clean_listening_events as cleaner
from src.load_postgres import (
    create_run_record,
    load_into_postgres,
    mark_run_failed,
    read_and_validate_data,
    fingerprint_file,
)
from src.migrations import apply_migrations
from src.quality import evaluate_frame


ROOT = Path(__file__).resolve().parents[1]


def peak_rss_bytes():
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports bytes, Linux reports KiB.
    return int(value if os.uname().sysname == "Darwin" else value * 1024)


def prepare_database(database_url):
    apply_migrations(database_url)
    with psycopg.connect(database_url) as connection:
        for filename in ("analytics_views.sql", "powerbi_view.sql", "agent_views.sql", "dashboard_views.sql"):
            sql = (ROOT / "sql" / filename).read_text(encoding="utf-8")
            connection.execute(sql)


def reconcile(database_url, data):
    valid = data.loc[data.is_listening_event & data.listening_duration_ms.gt(0)].copy()
    capped = valid.listening_duration_ms.where(
        ~valid.media_duration_ms.gt(0),
        valid.listening_duration_ms.clip(upper=valid.media_duration_ms),
    )
    expected = {"analytics_events": len(valid), "capped_duration_ms": int(capped.sum())}
    with psycopg.connect(database_url) as connection:
        actual = connection.execute(
            """SELECT COUNT(*), COALESCE(SUM(analytics_listening_duration_ms), 0)
               FROM analytics.valid_listening_events"""
        ).fetchone()
        by_month = connection.execute(
            "SELECT COALESCE(SUM(listening_events), 0) FROM analytics.monthly_listening"
        ).fetchone()[0]
        by_track = connection.execute(
            "SELECT COALESCE(SUM(listening_events), 0) FROM analytics.track_summary"
        ).fetchone()[0]
        by_device = connection.execute(
            "SELECT COALESCE(SUM(listening_events), 0) FROM analytics.device_summary"
        ).fetchone()[0]
        database_size = connection.execute(
            "SELECT pg_database_size(current_database())"
        ).fetchone()[0]
    if (actual[0], actual[1]) != (expected["analytics_events"], expected["capped_duration_ms"]):
        raise RuntimeError("SQL analytics totals do not match cleaned Parquet totals.")
    expected_dated = int(valid.event_timestamp_local.notna().sum())
    if by_month != expected_dated or by_track != len(valid) or by_device != len(valid):
        raise RuntimeError("Monthly, track, or device analytics totals do not reconcile.")
    return {
        **expected,
        "dated_monthly_events": int(by_month),
        "track_events": int(by_track),
        "device_events": int(by_device),
        "database_size_bytes": int(database_size),
        "parquet_size_bytes": None,
        "reconciled": True,
    }


def run(source_file=None, output_file=None):
    load_dotenv(ROOT / ".env", override=False)
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise ValueError("Set DATABASE_URL in the environment or ignored .env file.")
    source_file = Path(source_file or os.getenv("MUSIC_SOURCE_CSV", cleaner.INPUT_FILE)).resolve()
    output_file = Path(output_file or cleaner.OUTPUT_FILE).resolve()
    prepare_database(database_url)

    source_sha, source_size = fingerprint_file(source_file)
    metadata = {
        "source_file": source_file.name,
        "source_sha256": source_sha,
        "source_size_bytes": source_size,
    }
    run_id = create_run_record(database_url, metadata)
    started = time.monotonic()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    temporary_directory = None
    try:
        cleaner.validate_csv_schema(source_file)
        temporary_directory = tempfile.TemporaryDirectory(
            prefix=".music-insights-etl-", dir=output_file.parent
        )
        temporary_parquet = Path(temporary_directory.name) / "listening_events.parquet"
        cleaning = cleaner.run_cleaning(source_file, temporary_parquet)
        data = read_and_validate_data(temporary_parquet)
        parquet_sha, parquet_size = fingerprint_file(temporary_parquet)
        quality = evaluate_frame(data, cleaning)
        if quality["critical_errors"]:
            raise ValueError("Data-quality validation found critical errors.")

        metadata.update(cleaning)
        metadata.update({
            "source_sha256": source_sha,
            "source_size_bytes": source_size,
            "parquet_size_bytes": parquet_size,
            "parquet_sha256": parquet_sha,
            "quality_summary": quality,
        })
        load_result = load_into_postgres(data, metadata, run_id=run_id, finalize=False)
        reconciliation = reconcile(database_url, data)
        reconciliation["parquet_size_bytes"] = parquet_size
        quality["analytics_reconciliation"] = reconciliation
        os.replace(temporary_parquet, output_file)
        with psycopg.connect(database_url) as connection:
            connection.execute(
                """UPDATE etl_runs SET quality_summary=%s, status='succeeded',
                    completed_at=CURRENT_TIMESTAMP,
                    duration_ms=(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - started_at)) * 1000)::bigint
                    WHERE run_id=%s AND status='running'""",
                (Jsonb(quality), run_id),
            )
            database_size = connection.execute(
                "SELECT pg_database_size(current_database())"
            ).fetchone()[0]
        result = {
            "run_id": run_id,
            "status": "succeeded",
            "source_file": source_file.name,
            "source_sha256": source_sha,
            "source_size_bytes": source_size,
            "raw_rows": cleaning["raw_rows"],
            "play_end_rows": cleaning["play_end_rows"],
            "non_play_end_rows_filtered": cleaning["non_play_end_rows_filtered"],
            "duplicate_rows_removed": cleaning["duplicate_rows_removed"],
            "missing_event_ids_removed": cleaning["missing_event_ids_removed"],
            "loaded_rows": load_result["source_rows"],
            "inserted_rows": load_result["inserted_rows"],
            "updated_rows": load_result["updated_rows"],
            "unchanged_rows": load_result["unchanged_rows"],
            "analytics_eligible_events": cleaning["analytics_eligible_rows"],
            "missing_timestamps": cleaning["missing_timestamp_rows"],
            "missing_timestamps_all_events": cleaning["missing_timestamps_all_events"],
            "invalid_durations": cleaning["invalid_duration_rows"],
            "parquet_size_bytes": parquet_size,
            "database_size_bytes": int(database_size),
            "duration_ms": round((time.monotonic() - started) * 1000),
            "peak_rss_bytes": peak_rss_bytes(),
            "quality": quality,
        }
        return result
    except Exception as error:
        mark_run_failed(database_url, run_id, "Pipeline", error)
        raise
    finally:
        if temporary_directory is not None:
            temporary_directory.cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", help="Apple Music CSV path; defaults to MUSIC_SOURCE_CSV")
    parser.add_argument("--output", help="Parquet output path")
    arguments = parser.parse_args()
    try:
        print(json.dumps(run(arguments.source, arguments.output), indent=2))
    except Exception as error:
        parser.exit(1, f"Pipeline failed ({type(error).__name__}): {error}\n")


if __name__ == "__main__":
    main()
