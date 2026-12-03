import unittest

from tests.helpers import event, raw_events
from src.clean_listening_events import clean_chunk
from src.quality import evaluate_frame


class DataQualityTests(unittest.TestCase):
    def test_negative_original_duration_is_reported_as_source_warning(self):
        data = clean_chunk(raw_events(event(
            "negative-source-duration",
            **{"Play Duration Milliseconds": -250},
        )))
        result = evaluate_frame(data)
        self.assertEqual(result["checks"]["negative_source_duration_values"], 1)
        self.assertIn(
            {"check": "negative_source_duration_values", "count": 1},
            result["warnings"],
        )

    def test_missing_dates_are_expected_limitation_not_failure(self):
        data = clean_chunk(raw_events(
            event("dated"),
            event("undated", **{"Event Timestamp": None}),
        ))
        result = evaluate_frame(data)
        self.assertEqual(result["status"], "pass_with_warnings")
        self.assertEqual(result["checks"]["timestamp_coverage_percent"], 50.0)
        self.assertEqual(result["critical_errors"], [])
        self.assertEqual(result["expected_source_limitations"][0]["count"], 1)

    def test_duplicate_ids_are_critical(self):
        data = clean_chunk(raw_events(event("same"), event("same")))
        data.loc[data.index[1], "event_id"] = "same"
        result = evaluate_frame(data)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["critical_errors"][0]["check"], "duplicate_event_ids")


if __name__ == "__main__":
    unittest.main()
