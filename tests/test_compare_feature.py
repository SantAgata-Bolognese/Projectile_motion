"""Scientific oracle and UI tests for the Compare tab planet feature (AC2, AC3, AC6, AC7, AC8)."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np
from bokeh.models import ColumnDataSource, Div, Select, Slider

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.projectile import Engine  # noqa: E402
from tabs.compare_tab import compare_tab_layout  # noqa: E402

E = Engine()
G = {"Earth": 9.8, "Moon": 1.62, "Mars": 3.71}
ANGLES = [30, 45, 60]
V = 20.0
SWEEP_POINTS = 181  # 0 to 90 degrees in 0.5 degree steps


def ref_T(v, a, h, g):
    """Reference flight time from the closed form."""
    vy = v * math.sin(math.radians(a))
    return (vy + math.sqrt(vy * vy + 2 * g * h)) / g


def ref_R(v, a, h, g):
    """Reference range."""
    return v * math.cos(math.radians(a)) * ref_T(v, a, h, g)


def ref_H(v, a, h, g):
    """Reference peak height."""
    vy = v * math.sin(math.radians(a))
    return h + vy * vy / (2 * g)


def close(got, want):
    """Relative 1e-6."""
    return abs(got - want) <= 1e-6 * abs(want)


def sources(layout):
    """All ColumnDataSource models in a layout."""
    return list(layout.select({"type": ColumnDataSource}))


def selects(layout):
    """All Select models in a layout."""
    return list(layout.select({"type": Select}))


class TestCompareOracle(unittest.TestCase):
    def test_t_eng_01_earth_closed_form(self):
        """AC2: Earth/Earth at v=20, h=0 matches reference formulas at g=9.8."""
        for a in ANGLES:
            with self.subTest(a=a):
                self.assertTrue(close(E.range_m(V, a, 0, g=9.8), ref_R(V, a, 0, 9.8)))
                self.assertTrue(close(E.peak_height(V, a, 0, g=9.8), ref_H(V, a, 0, 9.8)))
                self.assertTrue(close(E.flight_time(V, a, 0, g=9.8), ref_T(V, a, 0, 9.8)))

    def test_t_eng_02_moon_mars_closed_form(self):
        """AC3: Moon and Mars values match reference formulas; plot size R45 Moon 246.9136."""
        for name in ("Moon", "Mars"):
            g = G[name]
            for a in ANGLES:
                with self.subTest(name=name, a=a):
                    self.assertTrue(close(E.range_m(V, a, 0, g=g), ref_R(V, a, 0, g)))
                    self.assertTrue(close(E.peak_height(V, a, 0, g=g), ref_H(V, a, 0, g)))
                    self.assertTrue(close(E.flight_time(V, a, 0, g=g), ref_T(V, a, 0, g)))
        self.assertLess(abs(E.range_m(V, 45, 0, g=1.62) - 246.9136), 2 * 246.9136 * 1e-3)
        self.assertLess(abs(E.range_m(V, 45, 0, g=3.71) - 107.8167), 2 * 107.8167 * 1e-3)

    def test_t_eng_04_sweep_peak_at_45_each_g(self):
        """AC6: sweep argmax is exactly 45 deg at h=0 for each planet's g."""
        for name, g in G.items():
            with self.subTest(name=name):
                angles, ranges = E.range_sweep(V, 0, g=g)
                self.assertEqual(float(angles[np.argmax(ranges)]), 45.0)

    def test_t_eng_04_peak_ratio_equals_g_ratio(self):
        """AC6: peak range values differ by the g ratio at h=0 (range scales with 1/g)."""
        _, r_earth = E.range_sweep(V, 0, g=9.8)
        _, r_moon = E.range_sweep(V, 0, g=1.62)
        # Range scales with 1/g, so the Moon peak over the Earth peak is g_Earth / g_Moon.
        self.assertLessEqual(abs(r_moon.max() / r_earth.max() - 9.8 / 1.62), 1e-6 * 9.8 / 1.62)


class TestCompareUIPlanets(unittest.TestCase):
    def _layout(self):
        return compare_tab_layout(E, {})

    def test_t_tab_01_planet_selects_options(self):
        """AC1: two planet selects with options exactly Earth, Moon, Mars."""
        layout, _ = self._layout()
        titles = {s.title: s for s in selects(layout)}
        self.assertEqual(list(titles["Planet, throw A"].options), ["Earth", "Moon", "Mars"])
        self.assertEqual(list(titles["Planet, throw B"].options), ["Earth", "Moon", "Mars"])

    def test_t_tab_02_table_has_throws_and_ratio(self):
        """AC4: table source has two throw rows and a ratio row with planet, g, angle."""
        layout, actions = self._layout()
        actions["refresh"]()
        src = [s for s in sources(layout) if "flight_time" in s.data][0]
        self.assertEqual(len(src.data["throw"]), 3)
        self.assertEqual(src.data["throw"][2], "Ratio B/A")
        self.assertEqual(src.data["planet"][0], "Earth")
        self.assertEqual(src.data["planet"][1], "Moon")
        self.assertAlmostEqual(src.data["g"][0], 9.8)
        self.assertAlmostEqual(src.data["g"][1], 1.62)

    def test_t_tab_03_change_planet_updates(self):
        """AC7: set planet A to Mars and refresh: table row and path change, no error."""
        layout, actions = self._layout()
        actions["refresh"]()
        before = [list(s.data["y"]) for s in sources(layout) if "y" in s.data]
        for s in selects(layout):
            if s.title == "Planet, throw A":
                s.value = "Mars"
        actions["refresh"]()
        src = [s for s in sources(layout) if "flight_time" in s.data][0]
        self.assertEqual(src.data["planet"][0], "Mars")
        after = [list(s.data["y"]) for s in sources(layout) if "y" in s.data]
        self.assertNotEqual(before, after)

    def test_t_tab_04_sweep_per_throw_gravity(self):
        """AC6: two sweep curves, each with its own g; peak ratio equals g ratio.

        Each sweep curve is identified by content: it must match the engine's
        range_sweep output for one of the two gravities. The check does not
        depend on the order of the sources in the layout.
        """
        layout, actions = self._layout()
        actions["refresh"]()
        sweeps = [s for s in sources(layout) if len(s.data.get("x", [])) == SWEEP_POINTS]
        self.assertEqual(len(sweeps), 2)

        # Reference sweeps at the tab's default speed and height (h = 0 shared start).
        s_ref = float(V)
        h_ref = 0.0
        _, ref_earth = E.range_sweep(s_ref, h_ref, g=9.8)
        _, ref_moon = E.range_sweep(s_ref, h_ref, g=1.62)

        def matches(src, ref):
            return np.allclose(np.array(src.data["y"]), ref, rtol=1e-9, atol=1e-9)

        earth_src = [s for s in sweeps if matches(s, ref_earth)]
        moon_src = [s for s in sweeps if matches(s, ref_moon)]
        self.assertEqual(len(earth_src), 1, "one sweep must match the Earth gravity")
        self.assertEqual(len(moon_src), 1, "one sweep must match the Moon gravity")

        ya = np.array(earth_src[0].data["y"])
        yb = np.array(moon_src[0].data["y"])
        # Peak range scales with 1/g: Moon over Earth equals g_Earth / g_Moon.
        self.assertLessEqual(abs(yb.max() / ya.max() - 9.8 / 1.62), 1e-6 * 9.8 / 1.62)

    def test_t_tab_05_invalid_speed_shows_error(self):
        """AC8: invalid speed shows an error in the status div; tab still renders."""
        layout, actions = self._layout()
        for sl in layout.select({"type": Slider}):
            if sl.title.startswith("Shared launch speed"):
                sl.value = 0.0
        actions["refresh"]()
        texts = [d.text for d in layout.select({"type": Div})]
        self.assertTrue(any("Launch speed" in t for t in texts))

    def test_t_tab_06_same_planet_ratio_one(self):
        """AC7: Moon/Moon at equal angles gives ratio row all 1."""
        layout, actions = self._layout()
        for s in selects(layout):
            if s.title == "Planet, throw A":
                s.value = "Moon"
        for sl in layout.select({"type": Slider}):
            if sl.title.startswith("Second angle"):
                sl.value = 30
        actions["refresh"]()
        src = [s for s in sources(layout) if "flight_time" in s.data][0]
        self.assertAlmostEqual(src.data["range"][2], 1.0, places=9)
        self.assertAlmostEqual(src.data["flight_time"][2], 1.0, places=9)


if __name__ == "__main__":
    unittest.main()
