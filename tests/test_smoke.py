"""Smoke test: the app builds with the Explore and Compare tab titles present (AC11)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Test_flight import build_app  # noqa: E402


def _titles(layout):
    """Collect all tab titles in the built layout."""
    from bokeh.models import Tabs
    titles = []
    for tabs in layout.select({"type": Tabs}):
        titles.extend(p.title for p in tabs.tabs)
    return titles


class TestSmoke(unittest.TestCase):
    def test_tc_smoke_01_app_builds(self):
        """AC11: build_app returns a layout with the Explore and Compare titles."""
        titles = _titles(build_app())
        self.assertIn("Explore", titles)
        self.assertIn("Compare", titles)


if __name__ == "__main__":
    unittest.main()
