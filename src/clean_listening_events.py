"""Chunked, duplicate-safe Apple Music CSV to Parquet transformation."""

import os
import tempfile
import time
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "Apple Music Play Activity.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "listening_events.parquet"
CHUNK_SIZE = 10_000

SOURCE_COLUMNS = [
    "Event ID", "Event Type", "Event Timestamp", "Event Start Timestamp",
    "Event End Timestamp", "UTC Offset In Seconds", "Song Name", "Album Name",
    "Media Type", "Device Type", "Client Platform", "Source Type",
    "End Reason Type", "Media Duration In Milliseconds",
    "Play Duration Milliseconds", "Offline", "Repeat Play", "Shuffle Play",
]

COLUMN_NAMES = {
    "Event ID": "event_id", "Event Type": "event_type",
    "Event Timestamp": "event_timestamp_utc",
    "Event Start Timestamp": "event_start_timestamp_utc",
    "Event End Timestamp": "event_end_timestamp_utc",
    "UTC Offset In Seconds": "utc_offset_seconds", "Song Name": "song_name",
    "Album Name": "album_name", "Media Type": "media_type",
    "Device Type": "device_type", "Client Platform": "client_platform",
    "Source Type": "source_type", "End Reason Type": "end_reason",
    "Media Duration In Milliseconds": "media_duration_ms",
    "Play Duration Milliseconds": "original_play_duration_ms",
    "Offline": "offline", "Repeat Play": "repeat_play", "Shuffle Play": "shuffle_play",
}


def clean_chunk(chunk):
    cleaned = chunk.loc[chunk["Event Type"] == "PLAY_END"].copy()
    cleaned = cleaned.rename(columns=COLUMN_NAMES)

    text_columns = [
        "event_id", "song_name", "album_name", "media_type", "device_type",
        "client_platform", "source_type", "end_reason",
    ]
    for column in text_columns:
        cleaned[column] = cleaned[column].astype("string").str.strip()

    timestamp_columns = [
        "event_timestamp_utc", "event_start_timestamp_utc", "event_end_timestamp_utc",
    ]
    for column in timestamp_columns:
        cleaned[column] = pd.to_datetime(
            cleaned[column], errors="coerce", utc=True, format="mixed"
        )

    numeric_columns = [
        "utc_offset_seconds", "media_duration_ms", "original_play_duration_ms",
    ]
    for column in numeric_columns:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")

    timestamp_duration = (
        cleaned["event_end_timestamp_utc"] - cleaned["event_start_timestamp_utc"]
    ).dt.total_seconds().mul(1000).round().astype("Int64")
    cleaned["listening_duration_ms"] = timestamp_duration.where(timestamp_duration >= 0)
    cleaned["event_timestamp_local"] = (
        cleaned["event_timestamp_utc"]
        + pd.to_timedelta(cleaned["utc_offset_seconds"], unit="s")
    ).dt.tz_localize(None)

    cleaned["duration_exceeds_media"] = (
        cleaned["listening_duration_ms"].notna()
        & cleaned["media_duration_ms"].gt(0)
        & cleaned["listening_duration_ms"].gt(cleaned["media_duration_ms"])
    )
    cleaned["duration_quality"] = "valid"
    cleaned.loc[
        cleaned["listening_duration_ms"].isna(), "duration_quality"
    ] = "missing_or_invalid_timestamp"
    cleaned.loc[
        cleaned["listening_duration_ms"].isna()
        & cleaned["original_play_duration_ms"].lt(0), "duration_quality"
    ] = "negative_original_and_missing_timestamp"
    cleaned.loc[cleaned["duration_exceeds_media"], "duration_quality"] = "exceeds_media"

    cleaned["completion_percent"] = float("nan")
    valid_completion = (
        cleaned["listening_duration_ms"].notna() & cleaned["media_duration_ms"].gt(0)
    )
    cleaned.loc[valid_completion, "completion_percent"] = (
        cleaned.loc[valid_completion, "listening_duration_ms"]
        / cleaned.loc[valid_completion, "media_duration_ms"] * 100
    ).clip(lower=0, upper=100).round(2)

    cleaned["is_natural_end"] = cleaned["end_reason"].eq("NATURAL_END_OF_TRACK").fillna(False)
    cleaned["is_skipped"] = cleaned["end_reason"].isin(
        ["TRACK_SKIPPED_FORWARDS", "TRACK_SKIPPED_BACKWARDS"]
    )
    cleaned["is_listening_event"] = (
        cleaned["end_reason"].ne("SCRUB_END").fillna(False)
        & cleaned["listening_duration_ms"].gt(0).fillna(False)
    )
    return cleaned


def validate_csv_schema(input_file):
    if not input_file.is_file():
        raise FileNotFoundError(f"Apple Music source file does not exist: {input_file.name}")
    columns = pd.read_csv(input_file, nrows=0, encoding="utf-8-sig").columns
    missing = sorted(set(SOURCE_COLUMNS) - set(columns))
    if missing:
        raise ValueError("CSV is missing required columns: " + ", ".join(missing))
    if len(columns) != len(set(columns)):
        raise ValueError("CSV contains duplicate column names.")


def run_cleaning(input_file=INPUT_FILE, output_file=OUTPUT_FILE):
    """Validate and transform CSV chunks, atomically replacing the Parquet output."""
    input_file = Path(input_file)
    output_file = Path(output_file)
    validate_csv_schema(input_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    started = time.monotonic()
    seen_event_ids = set()
    counts = {
        "raw_rows": 0,
        "play_end_rows": 0,
        "non_play_end_rows_filtered": 0,
        "duplicate_rows_removed": 0,
        "missing_event_ids_removed": 0,
        "cleaned_rows": 0,
        "analytics_eligible_rows": 0,
        "missing_timestamp_rows": 0,
        "missing_timestamps_all_events": 0,
        "invalid_duration_rows": 0,
        "duration_exceeds_media_rows": 0,
    }

    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{output_file.name}.", suffix=".tmp", dir=output_file.parent
    )
    os.close(fd)
    temporary_file = Path(temporary_name)
    writer = None
    try:
        for chunk_number, chunk in enumerate(
            pd.read_csv(
                input_file, usecols=SOURCE_COLUMNS, chunksize=CHUNK_SIZE,
                low_memory=False, encoding="utf-8-sig",
            ),
            start=1,
        ):
            counts["raw_rows"] += len(chunk)
            cleaned = clean_chunk(chunk)
            counts["play_end_rows"] += len(cleaned)
            counts["non_play_end_rows_filtered"] += len(chunk) - len(cleaned)

            missing_id = cleaned["event_id"].isna() | cleaned["event_id"].eq("")
            counts["missing_event_ids_removed"] += int(missing_id.sum())
            cleaned = cleaned.loc[~missing_id].copy()

            duplicate_id = (
                cleaned["event_id"].duplicated(keep="first")
                | cleaned["event_id"].isin(seen_event_ids)
            )
            counts["duplicate_rows_removed"] += int(duplicate_id.sum())
            cleaned = cleaned.loc[~duplicate_id].copy()
            seen_event_ids.update(cleaned["event_id"].tolist())

            counts["cleaned_rows"] += len(cleaned)
            counts["analytics_eligible_rows"] += int(cleaned["is_listening_event"].sum())
            eligible = cleaned["is_listening_event"].fillna(False) & cleaned[
                "listening_duration_ms"
            ].gt(0).fillna(False)
            counts["missing_timestamp_rows"] += int(
                (eligible & cleaned["event_timestamp_local"].isna()).sum()
            )
            counts["missing_timestamps_all_events"] += int(
                cleaned["event_timestamp_local"].isna().sum()
            )
            counts["invalid_duration_rows"] += int(cleaned["listening_duration_ms"].isna().sum())
            counts["duration_exceeds_media_rows"] += int(cleaned["duration_exceeds_media"].sum())

            table = pa.Table.from_pandas(cleaned, preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(temporary_file, table.schema)
            elif table.schema != writer.schema:
                table = table.cast(writer.schema, safe=False)
            writer.write_table(table)

            print(f"Processed chunk {chunk_number}: {counts['raw_rows']:,} raw rows")

        if writer is None:
            empty = clean_chunk(pd.DataFrame(columns=SOURCE_COLUMNS))
            writer = pq.ParquetWriter(
                temporary_file, pa.Table.from_pandas(empty, preserve_index=False).schema
            )
        writer.close()
        writer = None
        os.replace(temporary_file, output_file)
    except Exception:
        if writer is not None:
            writer.close()
        temporary_file.unlink(missing_ok=True)
        raise

    counts["elapsed_seconds"] = round(time.monotonic() - started, 3)
    counts["parquet_size_bytes"] = output_file.stat().st_size
    return counts


def main():
    result = run_cleaning(INPUT_FILE, OUTPUT_FILE)
    print("\nETL cleaning summary")
    for key, value in result.items():
        print(f"- {key.replace('_', ' ').capitalize()}: {value:,}" if isinstance(value, int) else f"- {key.replace('_', ' ').capitalize()}: {value}")
    print(f"- Output: {OUTPUT_FILE.name}")


if __name__ == "__main__":
    main()
