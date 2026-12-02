"""Small fixed-query repository for dashboard pages; never accepts SQL text."""

from src.web.db import readonly_connection


def summary():
    query = """SELECT COUNT(*) AS listening_events,
        COUNT(DISTINCT (song_name, album_name)) AS unique_tracks,
        ROUND(COALESCE(SUM(analytics_listening_duration_ms),0) / 3600000.0, 2) AS listening_hours,
        COUNT(*) FILTER (WHERE is_skipped) AS skipped_events,
        ROUND(COUNT(*) FILTER (WHERE is_skipped) * 100.0 / NULLIF(COUNT(*),0),2) AS skip_rate_percent,
        COUNT(*) FILTER (WHERE event_timestamp_local IS NOT NULL) AS dated_events,
        COUNT(*) FILTER (WHERE event_timestamp_local IS NULL) AS undated_events,
        MIN(event_timestamp_local)::date AS first_date,
        MAX(event_timestamp_local)::date AS last_date
        FROM analytics.valid_listening_events"""
    with readonly_connection() as (mode, connection):
        return mode, connection.execute(query).fetchone()


def monthly(start_date=None, end_date=None, device=None):
    query = """SELECT date_trunc('month', event_timestamp_local)::date AS listening_month,
        COUNT(*) AS listening_events,
        ROUND(SUM(analytics_listening_duration_ms)/60000.0,2) AS listening_minutes,
        COUNT(*) FILTER (WHERE is_skipped) AS skipped_events,
        ROUND(COUNT(*) FILTER (WHERE is_skipped)*100.0/NULLIF(COUNT(*),0),2) AS skip_rate_percent
        FROM analytics.valid_listening_events
        WHERE event_timestamp_local IS NOT NULL
          AND (%s::date IS NULL OR event_timestamp_local::date >= %s::date)
          AND (%s::date IS NULL OR event_timestamp_local::date <= %s::date)
          AND (%s::text IS NULL OR device_type=%s::text)
        GROUP BY 1 ORDER BY 1"""
    parameters = (start_date, start_date, end_date, end_date, device, device)
    with readonly_connection() as (mode, connection):
        rows = connection.execute(query, parameters).fetchall()
    return rows


def tracks(search="", start_date=None, end_date=None, device=None, order="hours", limit=50):
    if order not in {"hours", "events"}:
        raise ValueError("order must be hours or events")
    if not 1 <= int(limit) <= 100:
        raise ValueError("limit must be from 1 to 100")
    ordering = {
        "hours": "SUM(analytics_listening_duration_ms) DESC, song_name, album_name",
        "events": "COUNT(*) DESC, song_name, album_name",
    }[order]
    pattern = "%" + search.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
    query = f"""SELECT song_name, album_name, COUNT(*) AS listening_events,
        ROUND(SUM(analytics_listening_duration_ms)/3600000.0,2) AS listening_hours,
        ROUND(AVG(completion_percent),2) AS average_completion_percent,
        COUNT(*) FILTER (WHERE is_skipped) AS skipped_events,
        ROUND(COUNT(*) FILTER (WHERE is_skipped)*100.0/NULLIF(COUNT(*),0),2) AS skip_rate_percent
        FROM analytics.valid_listening_events
        WHERE (%s::text='' OR song_name ILIKE %s ESCAPE '!' OR album_name ILIKE %s ESCAPE '!')
          AND (%s::date IS NULL OR event_timestamp_local::date >= %s::date)
          AND (%s::date IS NULL OR event_timestamp_local::date <= %s::date)
          AND (%s::text IS NULL OR device_type=%s::text)
        GROUP BY song_name, album_name ORDER BY {ordering} LIMIT %s"""
    parameters = (search, pattern, pattern, start_date, start_date, end_date, end_date, device, device, int(limit))
    with readonly_connection() as (mode, connection):
        return connection.execute(query, parameters).fetchall()


def devices(start_date=None, end_date=None):
    query = """SELECT COALESCE(NULLIF(BTRIM(device_type),''),'Unknown Device') AS device_type,
        COUNT(*) AS listening_events,
        ROUND(SUM(analytics_listening_duration_ms)/3600000.0,2) AS listening_hours,
        COUNT(*) FILTER (WHERE is_skipped) AS skipped_events,
        ROUND(COUNT(*) FILTER (WHERE is_skipped)*100.0/NULLIF(COUNT(*),0),2) AS skip_rate_percent
        FROM analytics.valid_listening_events
        WHERE (%s::date IS NULL OR event_timestamp_local::date >= %s::date)
          AND (%s::date IS NULL OR event_timestamp_local::date <= %s::date)
        GROUP BY 1 ORDER BY SUM(analytics_listening_duration_ms) DESC, device_type"""
    parameters = (start_date, start_date, end_date, end_date)
    with readonly_connection() as (mode, connection):
        return connection.execute(query, parameters).fetchall()


def pipeline_runs(limit=20):
    if not 1 <= int(limit) <= 100:
        raise ValueError("limit must be from 1 to 100")
    with readonly_connection() as (mode, connection):
        if mode == "demo":
            return mode, connection.execute(
                "SELECT * FROM analytics.demo_dataset_info"
            ).fetchall()
        return mode, connection.execute(
            "SELECT * FROM analytics.dashboard_pipeline_runs ORDER BY run_id DESC LIMIT %s",
            (int(limit),),
        ).fetchall()
