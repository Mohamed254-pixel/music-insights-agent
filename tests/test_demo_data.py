import csv
import tempfile
import unittest
from pathlib import Path

from scripts.generate_demo_data import FIELDS, generate_rows, write_demo_data


class DemoDataTests(unittest.TestCase):
    def test_fixed_seed_is_reproducible_and_fictional(self):
        first = list(generate_rows(50, seed=77))
        second = list(generate_rows(50, seed=77))
        self.assertEqual(first, second)
        self.assertTrue(all(row["event_id"].startswith("DEMO-") for row in first))
        self.assertTrue(all(row["song_name"].startswith("Demo Track ") for row in first))
        self.assertEqual(len({row["event_id"] for row in first}), 50)

    def test_writer_uses_documented_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            target = write_demo_data(Path(directory) / "events.csv", rows=3, seed=9)
            with target.open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(tuple(reader.fieldnames), FIELDS)
                self.assertEqual(len(list(reader)), 3)

    def test_row_count_is_bounded(self):
        for count in (0, 100_001):
            with self.subTest(count=count), self.assertRaises(ValueError):
                list(generate_rows(count))


if __name__ == "__main__":
    unittest.main()
