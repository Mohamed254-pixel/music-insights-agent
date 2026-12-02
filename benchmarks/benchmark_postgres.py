"""Measure supported analytics queries and save PostgreSQL JSON plans/results."""

import argparse
import json
import os
import platform
import statistics
import time
from pathlib import Path

import psycopg
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
QUERIES = {
    "overall_summary": (
        "SELECT COUNT(*), COALESCE(SUM(analytics_listening_duration_ms),0), "
        "COUNT(*) FILTER (WHERE is_skipped) FROM analytics.valid_listening_events", (),
    ),
    "monthly_listening": (
        "SELECT * FROM analytics.monthly_listening ORDER BY listening_month", (),
    ),
    "top_tracks": (
        "SELECT song_name, album_name, listening_events, listening_minutes "
        "FROM analytics.track_summary ORDER BY listening_minutes DESC LIMIT 25", (),
    ),
    "device_usage": (
        "SELECT * FROM analytics.device_summary ORDER BY listening_minutes DESC", (),
    ),
    "skip_rates": (
        "SELECT listening_month, listening_events, skipped_events, skip_rate_percent "
        "FROM analytics.monthly_listening ORDER BY listening_month", (),
    ),
    "date_filtered": (
        "SELECT COUNT(*), COALESCE(SUM(analytics_listening_duration_ms),0) "
        "FROM analytics.valid_listening_events WHERE event_timestamp_local >= %s "
        "AND event_timestamp_local < %s", ("2026-01-01", "2026-02-01"),
    ),
    "date_and_device": (
        "SELECT COUNT(*), COALESCE(SUM(analytics_listening_duration_ms),0) "
        "FROM analytics.valid_listening_events WHERE event_timestamp_local >= %s "
        "AND event_timestamp_local < %s AND device_type=%s",
        ("2026-01-01", "2026-02-01", "IPHONE"),
    ),
    "agent_top_tracks": (
        "SELECT song_name, album_name, COUNT(*) AS events, SUM(listening_duration_ms) AS ms "
        "FROM agent_analytics.listening_events WHERE listening_date >= %s "
        "AND listening_date < %s AND device_type=%s GROUP BY song_name, album_name "
        "ORDER BY SUM(listening_duration_ms) DESC, song_name, album_name LIMIT %s",
        ("2026-01-01", "2026-02-01", "IPHONE", 10),
    ),
}


def benchmark(database_url, repetitions=30):
    results = {}
    with psycopg.connect(database_url) as connection:
        version = connection.execute("SHOW server_version").fetchone()[0]
        database_size = connection.execute("SELECT pg_database_size(current_database())").fetchone()[0]
        for name, (query, parameters) in QUERIES.items():
            timings = []
            plan = None
            for _ in range(repetitions):
                started = time.perf_counter()
                plan_row = connection.execute(
                    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query,
                    parameters,
                ).fetchone()[0][0]
                timings.append((time.perf_counter() - started) * 1000)
                plan = plan_row
            ordered = sorted(timings)
            results[name] = {
                "median_ms": round(statistics.median(ordered), 3),
                "p95_ms": round(ordered[min(len(ordered) - 1, int(len(ordered) * .95))], 3),
                "min_ms": round(min(ordered), 3),
                "max_ms": round(max(ordered), 3),
                "repetitions": repetitions,
                "plan_execution_ms": round(plan["Execution Time"], 3),
                "plan_planning_ms": round(plan["Planning Time"], 3),
                "plan": plan["Plan"],
            }
    return {
        "database_version": version,
        "database_size_bytes": int(database_size),
        "environment": {
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "cpu_count": os.cpu_count(),
        },
        "repetitions": repetitions,
        "queries": results,
        "note": "Plans contain no returned listening rows; only query-plan and aggregate timing metadata are saved.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=30)
    parser.add_argument("--output", type=Path, default=ROOT / "benchmarks/results/postgres_benchmark.json")
    args = parser.parse_args()
    if not 5 <= args.repetitions <= 500:
        parser.error("--repetitions must be between 5 and 500")
    load_dotenv(ROOT / ".env", override=False)
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        parser.error("Set DATABASE_URL in the environment or ignored .env file")
    result = benchmark(database_url, args.repetitions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(result['queries'])} query benchmarks to {args.output.name}")
    for name, metrics in result["queries"].items():
        print(f"{name}: median={metrics['median_ms']}ms p95={metrics['p95_ms']}ms")


if __name__ == "__main__":
    main()
