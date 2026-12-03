"""Playwright end-to-end checks against the isolated synthetic demo database.

Run with RUN_BROWSER_E2E=1 and E2E_DEMO_DATABASE_URL set to the demo-only web role.
Set CAPTURE_BROWSER_SCREENSHOTS=1 to write portfolio screenshots from synthetic data.
"""

import os
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
DEMO_URL = os.getenv("E2E_DEMO_DATABASE_URL")
RUN_E2E = os.getenv("RUN_BROWSER_E2E") == "1" and bool(DEMO_URL)
VIEWPORTS = ((375, 812), (390, 844), (768, 1024), (1440, 900))
PAGES = {
    "Overview": "Listening overview",
    "Listening Analytics": "Listening analytics",
    "Track Explorer": "Track explorer",
    "Device Analytics": "Device analytics",
    "AI Music Assistant": "Offline demo assistant",
    "Data Pipeline & Quality": "Data pipeline & quality",
}


@unittest.skipUnless(RUN_E2E, "set RUN_BROWSER_E2E=1 and E2E_DEMO_DATABASE_URL to run Playwright")
class BrowserE2ETests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = _free_port()
        env = dict(os.environ)
        env.update({
            "MUSIC_INSIGHTS_MODE": "demo",
            "DEMO_DATABASE_URL": DEMO_URL,
            "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
        })
        cls.server = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "app.py",
             "--server.headless=true", f"--server.port={cls.port}",
             "--server.address=127.0.0.1", "--browser.gatherUsageStats=false"],
            cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            if cls.server.poll() is not None:
                raise RuntimeError("Synthetic Streamlit process exited before becoming ready.")
            try:
                with urllib.request.urlopen(cls.base_url + "/_stcore/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.25)
        else:
            cls.server.terminate()
            raise RuntimeError("Synthetic Streamlit app did not become healthy within 45 seconds.")
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "browser"):
            cls.browser.close()
            cls.playwright.stop()
        if hasattr(cls, "server"):
            cls.server.terminate()
            try:
                cls.server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                cls.server.kill()
                cls.server.wait(timeout=5)

    def setUp(self):
        self.page = self.browser.new_page(viewport={"width": 1440, "height": 900})
        self.page.set_default_timeout(8000)
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.get_by_role("heading", name="Listening overview").wait_for(timeout=60000)
        self._wait_for_page_content("Overview")

    def tearDown(self):
        self.page.close()

    def _navigate(self, label, heading):
        expand = self.page.get_by_role("button", name="Expand sidebar")
        if expand.is_visible():
            expand.click()
        sidebar_content = self.page.locator('[data-testid="stSidebarContent"]')
        sidebar_content.evaluate("el => el.scrollTop = el.scrollHeight")
        radio = self.page.locator('[data-testid="stSidebar"]').get_by_role("radio", name=label)
        radio.evaluate("element => element.click()")
        self.page.get_by_role("heading", name=heading).wait_for(timeout=30000)

    def _wait_for_page_content(self, label):
        if label == "Overview":
            self.page.get_by_text("Synthetic demo data", exact=False).first.wait_for(state="visible", timeout=30000)
            self.page.locator('[data-testid="stMetric"]').first.wait_for(state="visible", timeout=30000)
            self.page.locator('[data-testid="stPlotlyChart"]').first.wait_for(state="visible", timeout=30000)
        elif label == "Listening Analytics":
            self.page.locator('[data-testid="stPlotlyChart"]').first.wait_for(state="visible", timeout=30000)
        elif label == "Track Explorer":
            self.page.locator('[data-testid="stDataFrame"]').first.wait_for(state="visible", timeout=30000)
        elif label == "Device Analytics":
            self.page.locator('[data-testid="stPlotlyChart"]').first.wait_for(state="visible", timeout=30000)
        elif label == "AI Music Assistant":
            self.page.locator('[data-testid="stChatInput"] textarea').wait_for(state="visible", timeout=30000)
        elif label == "Data Pipeline & Quality":
            self.page.get_by_text("not a live or monitored ETL pipeline", exact=False).wait_for(state="visible", timeout=30000)
            self.page.get_by_text("1,200", exact=True).first.wait_for(state="visible", timeout=30000)

    def _capture(self, filename):
        if os.getenv("CAPTURE_BROWSER_SCREENSHOTS") == "1":
            target = ROOT / "docs" / "portfolio" / "screenshots" / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            self.page.evaluate("window.scrollTo(0, 0)")
            self.page.screenshot(path=target, full_page=True, animations="disabled")

    def test_all_six_pages_and_responsive_viewports(self):
        for index, (width, height) in enumerate(VIEWPORTS):
            with self.subTest(viewport=f"{width}x{height}"):
                # A fresh browser session prevents Streamlit widget state from carrying
                # the previously selected page into the next viewport iteration.
                if index:
                    self.page.close()
                    self.page = self.browser.new_page(viewport={"width": width, "height": height})
                    self.page.set_default_timeout(8000)
                else:
                    self.page.set_viewport_size({"width": width, "height": height})
                self.page.goto(self.base_url, wait_until="domcontentloaded")
                self.page.get_by_role("heading", name="Listening overview").wait_for(timeout=60000)
                self._wait_for_page_content("Overview")
                self.assertTrue(self.page.get_by_text("Synthetic demo data", exact=False).is_visible())
                if width in (375, 1440):
                    suffix = "mobile-375x812" if width == 375 else "desktop-1440x900"
                    self._capture(f"web-overview-{suffix}.png")
                for label, heading in PAGES.items():
                    if label != "Overview":
                        self._navigate(label, heading)
                        self._wait_for_page_content(label)
                    self.assertTrue(self.page.get_by_role("heading", name=heading).is_visible())
                    self.assertLessEqual(
                        self.page.evaluate("document.documentElement.scrollWidth - window.innerWidth"),
                        2,
                        f"horizontal page overflow at {width}x{height} on {label}",
                    )

    def test_metrics_charts_track_search_and_filters(self):
        self.page.locator('[data-testid="stMetric"]').first.wait_for(state="visible", timeout=15000)
        self.assertEqual(self.page.locator('[data-testid="stMetric"]').count(), 4)
        self.assertGreaterEqual(self.page.locator('[data-testid="stPlotlyChart"]').count(), 2)
        self._navigate("Track Explorer", "Track explorer")
        search = self.page.get_by_role("textbox", name="Search track or album")
        search.fill("Demo Track 09")
        search.press("Enter")
        self.page.locator('[data-testid="stDataFrame"]').wait_for(state="visible", timeout=10000)
        self.assertFalse(self.page.get_by_text("No tracks match the current filters.").is_visible())
        search.fill("no synthetic match 91b7")
        search.press("Enter")
        self.page.get_by_text("No tracks match the current filters.").wait_for(timeout=10000)
        self._navigate("Listening Analytics", "Listening analytics")
        self.page.locator('[data-testid="stPlotlyChart"]').first.wait_for(state="visible", timeout=15000)
        device_filter = self.page.get_by_role("combobox", name="Device")
        device_filter.wait_for(state="visible", timeout=10000)
        device_filter.click()
        self.page.get_by_role("option", name="Mac", exact=True).click()
        device_filter = self.page.get_by_role("combobox", name="Device")
        device_filter.wait_for(state="visible", timeout=10000)
        self.page.wait_for_function(
            "() => { const e = document.querySelector('input[role=\"combobox\"][aria-label=\"Device\"]'); return e && e.value === 'Mac'; }",
            timeout=15000,
        )
        self.assertEqual(device_filter.input_value(), "Mac")
        self.page.locator('[data-testid="stPlotlyChart"]').wait_for(state="visible", timeout=10000)
        self._navigate("Device Analytics", "Device analytics")
        self.page.locator('[data-testid="stPlotlyChart"]').first.wait_for(state="visible", timeout=10000)
        self.assertGreaterEqual(self.page.locator('[data-testid="stPlotlyChart"]').count(), 1)

    def test_offline_assistant_and_pipeline_quality_reporting(self):
        self._navigate("AI Music Assistant", "Offline demo assistant")
        self.assertTrue(self.page.get_by_text("no LLM or paid API calls", exact=False).is_visible())
        self.page.set_viewport_size({"width": 390, "height": 844})
        chat = self.page.locator('[data-testid="stChatInput"] textarea')
        chat.fill("What is the overall skip rate?")
        chat.press("Enter")
        self.page.get_by_text("Synthetic demo data:", exact=False).wait_for(timeout=15000)
        self.page.get_by_text("no LLM request was made", exact=False).wait_for(timeout=10000)
        self.page.set_viewport_size({"width": 1440, "height": 1200})
        self.page.get_by_text("no LLM request was made", exact=False).wait_for(timeout=10000)
        self._capture("web-assistant-desktop-1440x1200.png")
        self.page.set_viewport_size({"width": 1440, "height": 900})
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.get_by_role("heading", name="Listening overview").wait_for(timeout=60000)
        self.page.locator('[data-testid="stMetric"]').first.wait_for(state="visible", timeout=15000)
        self._navigate("Data Pipeline & Quality", "Data pipeline & quality")
        self.page.get_by_text("not a live or monitored ETL pipeline", exact=False).wait_for()
        self.page.get_by_text("1,200", exact=True).first.wait_for()


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


if __name__ == "__main__":
    unittest.main(verbosity=2)
