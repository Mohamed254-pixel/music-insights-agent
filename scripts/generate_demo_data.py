"""Generate deterministic fictional listening events for the public-safe demo."""

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data" / "sample" / "demo_events.csv"
SEED = 20261202
FIELDS = (
    "event_id", "listening_date", "song_name", "album_name", "device_type",
    "listening_duration_ms", "is_skipped", "is_natural_end", "completion_percent",
)
DEVICES = ("iPhone", "Mac", "Tablet", "Game Console")


def generate_rows(rows=1200, seed=SEED):
    if rows < 1 or rows > 100_000:
        raise ValueError("rows must be between 1 and 100000")
    rng = random.Random(seed)
    first_day = date(2024, 1, 1)
    day_count = (date(2026, 12, 1) - first_day).days + 1
    for index in range(rows):
        duration = rng.randint(12_000, 360_000)
        skipped = rng.random() < 0.19
        yield {
            "event_id": f"DEMO-{index + 1:07d}",
            "listening_date": "" if rng.random() < 0.05 else (first_day + timedelta(days=rng.randrange(day_count))).isoformat(),
            "song_name": f"Demo Track {rng.randint(1, 48):02d}",
            "album_name": f"Demo Album {rng.randint(1, 16):02d}",
            "device_type": rng.choice(DEVICES),
            "listening_duration_ms": duration,
            "is_skipped": str(skipped).lower(),
            "is_natural_end": str(not skipped and rng.random() < 0.76).lower(),
            "completion_percent": round(min(100, duration * 100 / 240_000), 2),
        }


def write_demo_data(output=DEFAULT_OUTPUT, rows=1200, seed=SEED):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(generate_rows(rows, seed))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=1200)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = write_demo_data(args.output, args.rows, args.seed)
    print(f"Generated {args.rows} fictional events at {output.name} (seed {args.seed}).")


if __name__ == "__main__":
    main()
