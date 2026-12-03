"""Optional destructive integration checks for a dedicated disposable demo DB."""

import os
import unittest

import psycopg

from scripts.init_demo_database import initialize
from src.web import queries
from src.web.db import DashboardConfigurationError, config, requires_tls


ADMIN_URL = os.getenv("TEST_DEMO_ADMIN_DATABASE_URL")
WEB_URL = os.getenv("TEST_DEMO_DATABASE_URL")
WEB_PASSWORD = os.getenv("TEST_DEMO_WEB_PASSWORD")


@unittest.skipUnless(ADMIN_URL and WEB_URL and WEB_PASSWORD, "dedicated demo PostgreSQL is not configured")
class DemoDatabaseIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = initialize(ADMIN_URL, WEB_URL, WEB_PASSWORD)

    def test_synthetic_load_and_views_are_queryable_by_web_role(self):
        self.assertEqual(self.result["rows"], 1200)
        old = dict(os.environ)
        try:
            os.environ["MUSIC_INSIGHTS_MODE"] = "demo"
            os.environ["DEMO_DATABASE_URL"] = WEB_URL
            mode, summary = queries.summary()
            self.assertEqual(mode, "demo")
            self.assertEqual(summary["listening_events"], 1200)
            self.assertGreater(len(queries.monthly()), 1)
            self.assertTrue(queries.tracks(search="Demo Track"))
            self.assertEqual(queries.tracks(search="!%_"), [])
            self.assertTrue(queries.devices())
            self.assertEqual(queries.pipeline_runs()[0], "demo")
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_demo_role_is_read_only_and_cannot_read_base_table(self):
        with psycopg.connect(WEB_URL) as connection:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                connection.execute("SELECT COUNT(*) FROM public.demo_listening_events")
        with psycopg.connect(WEB_URL) as connection:
            with self.assertRaises(psycopg.errors.UndefinedTable):
                connection.execute("SELECT COUNT(*) FROM public.listening_events")
        with psycopg.connect(WEB_URL) as connection:
            privileges = connection.execute(
                """SELECT has_table_privilege('public.demo_listening_events','INSERT') AS can_insert,
                          has_table_privilege('public.demo_listening_events','UPDATE') AS can_update,
                          has_table_privilege('public.demo_listening_events','DELETE') AS can_delete,
                          has_schema_privilege('public','CREATE') AS create_schema"""
            ).fetchone()
            self.assertEqual(
                tuple(privileges), (False, False, False, False)
            )

    def test_demo_target_requires_dedicated_database_and_login(self):
        old = dict(os.environ)
        try:
            os.environ["MUSIC_INSIGHTS_MODE"] = "demo"
            os.environ["DEMO_DATABASE_URL"] = WEB_URL.replace("music_insights_demo", "music_insights")
            with self.assertRaises(DashboardConfigurationError):
                config()
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_demo_rejects_overlap_with_private_web_database(self):
        old = dict(os.environ)
        try:
            os.environ["MUSIC_INSIGHTS_MODE"] = "demo"
            os.environ["DEMO_DATABASE_URL"] = WEB_URL
            os.environ["WEB_DATABASE_URL"] = WEB_URL
            with self.assertRaises(DashboardConfigurationError):
                config()
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_remote_database_requires_tls_but_local_demo_does_not(self):
        self.assertTrue(requires_tls("postgresql://u:p@db.example.com/music_insights_demo"))
        self.assertFalse(requires_tls("postgresql://u:p@localhost:5541/music_insights_demo"))


if __name__ == "__main__":
    unittest.main()
