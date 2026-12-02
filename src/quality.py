"""Machine-readable checks for the normalized event data sent to PostgreSQL."""

from datetime import datetime, timedelta, timezone


def evaluate_frame(data, source_summary=None, *, now=None):
    """Return stable severity groups; missing dates are a warning, not a failure."""
    now = now or datetime.now(timezone.utc)
    timestamps = data["event_timestamp_utc"]
    eligible = data["is_listening_event"].fillna(False) & data[
        "listening_duration_ms"
    ].gt(0).fillna(False)
    eligible_timestamps = timestamps.loc[eligible]
    dated = int(eligible_timestamps.notna().sum())
    eligible_count = int(eligible.sum())
    total = len(data)
    future = int((eligible_timestamps > now + timedelta(days=1)).fillna(False).sum())
    checks = {
        "row_count": total,
        "unique_event_ids": int(data["event_id"].nunique(dropna=True)),
        "missing_event_ids": int(
            (data["event_id"].isna() | data["event_id"].astype("string").str.strip().eq("")).sum()
        ),
        "duplicate_event_ids": int(data["event_id"].duplicated().sum()),
        "invalid_event_types": int(data["event_type"].fillna("").ne("PLAY_END").sum()),
        "negative_durations": int(data["listening_duration_ms"].lt(0).fillna(False).sum()),
        "negative_source_duration_values": int(
            data["original_play_duration_ms"].lt(0).fillna(False).sum()
        ),
        "missing_durations": int(data["listening_duration_ms"].isna().sum()),
        "durations_exceeding_media": int(data["duration_exceeds_media"].fillna(False).sum()),
        "missing_timestamps": eligible_count - dated,
        "missing_timestamps_all_events": int(timestamps.isna().sum()),
        "timestamp_coverage_percent": round((dated * 100 / eligible_count), 2) if eligible_count else 0.0,
        "future_timestamps_over_one_day": future,
        "analytics_eligible_events": int(data["is_listening_event"].fillna(False).sum()),
    }
    critical = []
    warnings = []
    expected = []
    for key in ("missing_event_ids", "duplicate_event_ids", "invalid_event_types", "negative_durations"):
        if checks[key]:
            critical.append({"check": key, "count": checks[key]})
    if checks["missing_durations"]:
        warnings.append({"check": "missing_or_invalid_durations", "count": checks["missing_durations"]})
    if checks["negative_source_duration_values"]:
        warnings.append({
            "check": "negative_source_duration_values",
            "count": checks["negative_source_duration_values"],
        })
    if checks["durations_exceeding_media"]:
        warnings.append({"check": "duration_exceeds_media", "count": checks["durations_exceeding_media"]})
    if future:
        warnings.append({"check": "future_timestamps_over_one_day", "count": future})
    if checks["missing_timestamps"]:
        expected.append({
            "check": "missing_timestamp_coverage",
            "count": checks["missing_timestamps"],
            "coverage_percent": checks["timestamp_coverage_percent"],
        })
    if source_summary:
        checks.update({
            key: value for key, value in source_summary.items()
            if key.endswith(("_removed", "_filtered")) or key == "raw_rows"
        })
    return {
        "status": "fail" if critical else "pass_with_warnings" if warnings or expected else "pass",
        "critical_errors": critical,
        "warnings": warnings,
        "expected_source_limitations": expected,
        "checks": checks,
    }
