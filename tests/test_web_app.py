"""Streamlit rendering checks against an explicitly configured synthetic demo DB."""

import os
import unittest
from pathlib import Path

try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # the base ETL environment intentionally omits web dependencies
    AppTest = None


DEMO_URL = os.getenv("TEST_DEMO_DATABASE_URL")
APP_FILE = Path(__file__).resolve().parents[1] / "app.py"


@unittest.skipUnless(AppTest and DEMO_URL, "web dependencies or isolated demo database are not configured")
class WebAppIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_env = dict(os.environ)
        os.environ["MUSIC_INSIGHTS_MODE"] = "demo"
        os.environ["DEMO_DATABASE_URL"] = DEMO_URL

    @classmethod
    def tearDownClass(cls):
        os.environ.clear()
        os.environ.update(cls.original_env)

    def test_all_pages_render_without_exceptions(self):
        app = AppTest.from_file(str(APP_FILE), default_timeout=15).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric), 4)
        self.assertEqual(len(app.get("plotly_chart")), 2)
        for page in (
            "Listening Analytics", "Track Explorer", "Device Analytics",
            "AI Music Assistant", "Data Pipeline & Quality",
        ):
            with self.subTest(page=page):
                app.radio[0].set_value(page).run()
                self.assertFalse(app.exception)

    def test_demo_assistant_is_deterministic_and_offline(self):
        app = AppTest.from_file(str(APP_FILE), default_timeout=15).run()
        app.radio[0].set_value("AI Music Assistant").run()
        app.chat_input[0].set_value("What is my overall skip rate?").run()
        self.assertFalse(app.exception)
        messages = app.session_state["chat_messages"]
        self.assertIn("Synthetic demo data", messages[-1]["content"])
        self.assertIn("no LLM request was made", messages[-1]["content"])


if __name__ == "__main__":
    unittest.main()
