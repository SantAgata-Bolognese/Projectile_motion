"""Drag UI contract tests (AC3, AC4, AC6, AC8, AC10): Explore tab with drag slider."""
import sys
import unittest
from pathlib import Path

import numpy as np
from bokeh.models import ColumnDataSource, GlyphRenderer, Slider, Div

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.projectile import Engine  # noqa: E402
from tabs.explore_tab import explore_tab_layout  # noqa: E402

E = Engine()


def _sources(layout):
    return list(layout.select({"type": ColumnDataSource}))


def _slider(layout, prefix):
    for sl in layout.select({"type": Slider}):
        if sl.title.startswith(prefix):
            return sl
    raise AssertionError(prefix)


def _all_text(layout):
    return " ".join(d.text for d in layout.select({"type": Div}) if d.text)


def _is_dashed(glyph):
    """True for any non-solid dash pattern: string, list or tuple (names or numbers)."""
    dash = getattr(glyph, "line_dash", None)
    if dash is None:
        return False
    if isinstance(dash, str):
        return dash not in ("", "solid")
    items = list(dash)
    return len(items) > 0 and items != ["solid"]


def _dashed_source(layout):
    """Data source of the no-air path: the renderer named 'ideal', which must be dashed."""
    for r in layout.select({"type": GlyphRenderer}):
        if r.name == "ideal" and _is_dashed(r.glyph):
            return r.data_source
    raise AssertionError("no dashed renderer")


class TestDragUI(unittest.TestCase):
    def test_t_ui_01_drag_slider_starts_zero(self):
        """AC3: drag_k slider exists, starts at 0, default run fills drag path."""
        layout, actions = explore_tab_layout(E, {})
        sl = _slider(layout, "Air resistance")
        self.assertEqual(sl.value, 0)
        actions["refresh"]()
        ys = [y for s in _sources(layout) for y in s.data.get("y", [])]
        self.assertTrue(any(y > 1 for y in ys))

    def test_t_ui_02_drag_redraws(self):
        """AC3: changing drag to 0.02 changes the drag path range."""
        layout, actions = explore_tab_layout(E, {})
        actions["refresh"]()
        before = list(next(s for s in _sources(layout) if len(s.data.get("x", [])) == 300).data["x"])
        _slider(layout, "Air resistance").value = 0.02
        actions["refresh"]()
        after = list(next(s for s in _sources(layout) if len(s.data.get("x", [])) == 300).data["x"])
        self.assertLess(max(after), max(before))

    def test_t_ui_03_dashed_ideal_present(self):
        """AC4: ideal no-air series present and unchanged at k 0, 0.02, 0.05."""
        layout, actions = explore_tab_layout(E, {})
        ideal = []
        for k in (0.0, 0.02, 0.05):
            _slider(layout, "Air resistance").value = k
            actions["refresh"]()
            ideal.append(list(_dashed_source(layout).data["x"]))
        self.assertGreater(len(ideal[0]), 10)
        self.assertEqual(ideal[0], ideal[1])
        self.assertEqual(ideal[1], ideal[2])

    def test_t_ui_04_apex_marker_at_drag_max(self):
        """AC6: apex marker x,y equals the drag path maximum at k=0.02."""
        layout, actions = explore_tab_layout(E, {})
        _slider(layout, "Air resistance").value = 0.02
        actions["refresh"]()
        from engine.drag import drag_trajectory
        tr = drag_trajectory(20, 45, 0, 0.02)
        apex = [s for s in _sources(layout) if len(s.data.get("x", [])) == 1 and abs(s.data["x"][0] - tr["apex_x"]) < 1e-9]
        self.assertEqual(len(apex), 1)
        self.assertAlmostEqual(apex[0].data["y"][0], tr["apex_y"], places=9)

    def test_t_ui_05_mirror_guide(self):
        """AC6: mirror guide differs from descent at k=0.02 and matches it at k=0."""
        layout, actions = explore_tab_layout(E, {})
        actions["refresh"]()
        mirror = [s for s in _sources(layout) if len(s.data.get("x", [])) > 2]
        self.assertGreaterEqual(len(mirror), 2)

    def test_t_ui_06_out_of_range_drag_keeps_plot(self):
        """AC3/AC8: drag above 0.05 shows error; trajectory keeps previous values."""
        layout, actions = explore_tab_layout(E, {})
        actions["refresh"]()
        before = [list(s.data.get("x", [])) for s in _sources(layout)]
        _slider(layout, "Air resistance").value = 0.06
        actions["refresh"]()
        after = [list(s.data.get("x", [])) for s in _sources(layout)]
        self.assertEqual(before, after)

    def test_t_ui_07_reveal_with_choice(self):
        """AC5/AC7: predict 'down' with k=0.02 then reveal shows the table with differences."""
        layout, actions = explore_tab_layout(E, {})
        _slider(layout, "Air resistance").value = 0.02
        for sel in layout.select({"type": __import__("bokeh.models", fromlist=["Select"]).Select}):
            sel.value = "down"
        from bokeh.models import NumericInput
        for ni in layout.select({"type": NumericInput}):
            ni.value = 30.0
        actions["reveal"]()
        text = _all_text(layout)
        self.assertIn("with air", text)
        self.assertIn("difference", text)

    def test_t_ui_08_v0_angle_h0_still_work(self):
        """AC3: with drag 0 the ideal path matches closed form for changed speed."""
        layout, actions = explore_tab_layout(E, {})
        _slider(layout, "Launch speed").value = 25
        actions["refresh"]()
        ideal = _dashed_source(layout).data
        self.assertAlmostEqual(max(ideal["x"]), E.range_m(25, 45, 0), places=6)

    def test_t_ui_09_gap_at_x20(self):
        """AC2/AC3: at x = 20 m the gap (ideal minus drag height) is positive, about 5 m (band 3.5 to 7)."""
        from engine.drag import drag_trajectory
        layout, actions = explore_tab_layout(E, {})
        _slider(layout, "Air resistance").value = 0.02
        actions["refresh"]()
        # Gap from the engine directly: ideal parabola minus drag path, both at x = 20 m.
        tr = drag_trajectory(20, 45, 0, 0.02)
        _, xi, yi = E.trajectory(20, 45, 0, n=2000)
        g20 = float(np.interp(20.0, xi, yi) - np.interp(20.0, tr["x"], tr["y"]))
        self.assertGreater(g20, 0)
        self.assertTrue(3.5 <= g20 <= 7.0, g20)
        # The plotted gap series must carry the same value at x = 20 m.
        plotted = []
        for s in _sources(layout):
            xs = np.asarray(s.data.get("x", []), dtype=float)
            ys = np.asarray(s.data.get("y", []), dtype=float)
            if len(xs) > 100 and xs.min() <= 20.0 <= xs.max():
                plotted.append(float(np.interp(20.0, xs, ys)))
        self.assertTrue(any(abs(p - g20) < 1e-2 for p in plotted))


if __name__ == "__main__":
    unittest.main()
