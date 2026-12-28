"""UI contract tests (AC2, AC3, AC8, AC11): build tabs, call actions, check sources."""
import sys
import unittest
from pathlib import Path

from bokeh.models import ColumnDataSource, Slider

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.projectile import Engine  # noqa: E402
from tabs.explore_tab import explore_tab_layout  # noqa: E402
from tabs.compare_tab import compare_tab_layout  # noqa: E402

E = Engine()
SWEEP_POINTS = 181  # 0 to 90 degrees in 0.5 degree steps


def sources(layout):
    """Return all ColumnDataSource models inside a layout."""
    return list(layout.select({"type": ColumnDataSource}))


def sliders(layout):
    """Return all Slider models inside a layout."""
    return list(layout.select({"type": Slider}))


class TestExploreUI(unittest.TestCase):
    def test_tc_ui_01_sliders_update_path(self):
        """AC2: changing speed, angle, height updates the trajectory source."""
        layout, actions = explore_tab_layout(E, {})
        for sl in sliders(layout):
            if sl.title.startswith("Launch speed"):
                sl.value = 25
            elif sl.title.startswith("Launch angle"):
                sl.value = 60
            elif sl.title.startswith("Starting height"):
                sl.value = 5
        actions["refresh"]()
        self.assertTrue(any(len(s.data.get("x", [])) > 1 for s in sources(layout)))

    def test_tc_ui_02_defaults_fill_path(self):
        """AC2: defaults give a non-flat path and finite values."""
        layout, actions = explore_tab_layout(E, {})
        actions["refresh"]()
        ys = [y for s in sources(layout) for y in s.data.get("y", [])]
        self.assertTrue(any(y > 1 for y in ys))

    def test_tc_ui_07_invalid_keeps_plot(self):
        """AC10: invalid speed shows an error and keeps the last valid path."""
        layout, actions = explore_tab_layout(E, {})
        actions["refresh"]()
        before = [list(s.data.get("x", [])) for s in sources(layout)]
        for sl in sliders(layout):
            if sl.title.startswith("Launch speed"):
                sl.value = 0.0
        actions["refresh"]()
        after = [list(s.data.get("x", [])) for s in sources(layout)]
        self.assertEqual(before, after)

    def test_tc_ui_08_reveal_callback_runs(self):
        """AC11: the reveal action runs with empty predictions without exception."""
        _, actions = explore_tab_layout(E, {})
        actions["reveal"]()


class TestCompareUI(unittest.TestCase):
    def test_tc_ui_03_two_paths_drawn(self):
        """AC3: two paths present with shared speed and height."""
        layout, actions = compare_tab_layout(E, {})
        actions["refresh"]()
        paths = [s for s in sources(layout) if len(s.data.get("x", [])) > 1]
        self.assertGreaterEqual(len(paths), 2)

    def test_tc_ui_04_shared_height_updates_both(self):
        """AC8: changing shared height changes both paths."""
        layout, actions = compare_tab_layout(E, {})
        before = [list(s.data.get("y", [])) for s in sources(layout)]
        for sl in sliders(layout):
            if sl.title.startswith("Shared starting height"):
                sl.value = 10
        actions["refresh"]()
        after = [list(s.data.get("y", [])) for s in sources(layout)]
        self.assertNotEqual(before, after)

    def test_tc_ui_05_complement_button(self):
        """AC6: complement action sets angle_2 to 90 minus angle_1."""
        layout, actions = compare_tab_layout(E, {})
        for sl in sliders(layout):
            if sl.title.startswith("First angle"):
                sl.value = 20
        actions["complement"]()
        second = [sl for sl in sliders(layout) if sl.title.startswith("Second angle")][0]
        self.assertAlmostEqual(second.value, 70.0)

    def test_tc_ui_06_sweep_has_181_points(self):
        """AC7: each throw's range sweep holds 181 angle/range pairs (one curve per throw)."""
        layout, actions = compare_tab_layout(E, {})
        actions["refresh"]()
        sweep = [s for s in sources(layout) if len(s.data.get("x", [])) == SWEEP_POINTS]
        self.assertEqual(len(sweep), 2)

    def test_tc_ui_08_all_callbacks_run(self):
        """AC11: every compare action runs without exception."""
        _, actions = compare_tab_layout(E, {})
        actions["refresh"]()
        actions["complement"]()


if __name__ == "__main__":
    unittest.main()
