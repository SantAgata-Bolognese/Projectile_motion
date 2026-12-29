"""Test cases T-UNIT-06 (AC8) and T-REG-01 (AC9): invalid drag input and Compare regression."""
import sys
import unittest
from pathlib import Path

from bokeh.models import ColumnDataSource, Div, Slider

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.projectile import Engine  # noqa: E402
from tabs.explore_tab import explore_tab_layout  # noqa: E402
from tabs.compare_tab import compare_tab_layout  # noqa: E402

E = Engine()


def _sources(layout):
    return list(layout.select({"type": ColumnDataSource}))


def _slider(layout, prefix):
    for sl in layout.select({"type": Slider}):
        if sl.title.startswith(prefix):
            return sl
    raise AssertionError(prefix)


def _status_text(layout):
    """Return the text of every Div in the layout joined, for error-message checks."""
    return " ".join(d.text for d in layout.select({"type": Div}) if d.text)


class TestT_UNIT_06(unittest.TestCase):
    """AC8: invalid drag_k shows a visible error and keeps the last valid plot data."""

    def test_t_unit_06_invalid_drag_shows_error_and_keeps_plot(self):
        """AC8: drag_k above 0.05 shows an error message and leaves plot data unchanged."""
        layout, actions = explore_tab_layout(E, {})
        actions["refresh"]()
        before = [(list(s.data.get("x", [])), list(s.data.get("y", [])))
                  for s in _sources(layout)]
        _slider(layout, "Air resistance").value = 0.06
        try:
            actions["refresh"]()
        except Exception as exc:  # no exception may escape the callback
            self.fail(f"exception escaped refresh: {exc!r}")
        after = [(list(s.data.get("x", [])), list(s.data.get("y", [])))
                 for s in _sources(layout)]
        self.assertEqual(before, after)
        status_texts = [d.text for d in layout.select({"type": Div}) if d.text and "0.06" in d.text]
        self.assertTrue(status_texts, "no visible error message mentions the invalid value")

    def test_t_unit_06_negative_drag_shows_error_and_keeps_plot(self):
        """AC8: negative drag_k is rejected with a visible message and no exception."""
        layout, actions = explore_tab_layout(E, {})
        actions["refresh"]()
        before = [list(s.data.get("y", [])) for s in _sources(layout)]
        _slider(layout, "Air resistance").value = -0.01
        try:
            actions["refresh"]()
        except Exception as exc:
            self.fail(f"exception escaped refresh: {exc!r}")
        after = [list(s.data.get("y", [])) for s in _sources(layout)]
        self.assertEqual(before, after)
        self.assertTrue(any("-0.01" in d.text for d in layout.select({"type": Div}) if d.text))


class TestT_REG_01(unittest.TestCase):
    """AC9: Compare tab is unchanged by the drag feature."""

    def test_t_reg_01_compare_builds_and_refresh_runs(self):
        """AC9: Compare tab builds and its refresh action runs without error."""
        layout, actions = compare_tab_layout(E, {})
        actions["refresh"]()
        self.assertTrue(_sources(layout))

    def test_t_reg_01_compare_outputs_fixed_inputs(self):
        """AC9: Compare path sources for fixed inputs equal the closed-form engine outputs.

        The tab's defaults are Earth for throw A and Moon for throw B, so each path
        is computed with its own planet's gravity. The check compares the two path
        sources as an unordered pair, so it does not depend on source order.
        """
        layout, actions = compare_tab_layout(E, {})
        for sl in layout.select({"type": Slider}):
            if sl.title.startswith("First angle"):
                sl.value = 30
            elif sl.title.startswith("Second angle"):
                sl.value = 60
            elif sl.title.startswith("Shared launch speed"):
                sl.value = 20
            elif sl.title.startswith("Shared starting height"):
                sl.value = 0
        actions["refresh"]()
        paths = [s for s in _sources(layout) if len(s.data.get("x", [])) == 200]
        self.assertGreaterEqual(len(paths), 2)
        g_earth = E.planet_gravity("Earth")
        g_moon = E.planet_gravity("Moon")
        _, x1, y1 = E.trajectory(20, 30, 0, g=g_earth)
        _, x2, y2 = E.trajectory(20, 60, 0, g=g_moon)
        got = sorted([(tuple(s.data["x"]), tuple(s.data["y"])) for s in paths])
        want = sorted([(tuple(x1.tolist()), tuple(y1.tolist())),
                       (tuple(x2.tolist()), tuple(y2.tolist()))])
        self.assertEqual(got, want)

    def test_t_reg_01_no_drag_control_in_compare(self):
        """AC9: the Compare layout has no air-resistance control."""
        layout, _ = compare_tab_layout(E, {})
        titles = [sl.title for sl in layout.select({"type": Slider})]
        self.assertFalse(any("Air resistance" in t or "drag" in t.lower() for t in titles))


if __name__ == "__main__":
    unittest.main()
