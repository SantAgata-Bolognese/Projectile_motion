"""Drag oracle tests (AC1, AC2, AC5, AC7, AC9): engine/drag.py against closed-form references."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.projectile import Engine  # noqa: E402
from engine.drag import (  # noqa: E402
    drag_trajectory, readouts_with_and_without_air, predict_direction, validate_drag_k,
)

E = Engine()
G = 9.8


def ref_T(v, a, h):
    vy = v * math.sin(math.radians(a))
    if h == 0:
        return 2 * vy / G
    return (vy + math.sqrt(vy * vy + 2 * G * h)) / G


def ref_R(v, a, h):
    return v * math.cos(math.radians(a)) * ref_T(v, a, h)


def ref_H(v, a, h):
    vy = v * math.sin(math.radians(a))
    return h + vy * vy / (2 * G)


def _slopes_at_height(x, y, level):
    """Return (ascent_slope, descent_slope) magnitudes where the path crosses `level`."""
    ia = int(np.argmax(y))
    i = next(n for n in range(1, ia + 1) if y[n] >= level)
    j = next(n for n in range(ia + 1, len(y)) if y[n] <= level)
    asc = (y[i] - y[i - 1]) / (x[i] - x[i - 1])
    desc = (y[j] - y[j - 1]) / (x[j] - x[j - 1])
    return abs(asc), abs(desc)


class TestDragOracle(unittest.TestCase):
    def test_t_eng_01_k0_matches_closed_form(self):
        """AC1: k=0 range, height, time match closed form within 1e-6 relative."""
        for v, a, h in [(20, 45, 0), (15, 30, 2), (25, 60, 0)]:
            with self.subTest(v=v, a=a, h=h):
                tr = drag_trajectory(v, a, h, 0.0)
                self.assertLessEqual(abs(tr["range_m"] - ref_R(v, a, h)), 1e-6 * ref_R(v, a, h))
                self.assertLessEqual(abs(tr["max_height_m"] - ref_H(v, a, h)), 1e-6 * ref_H(v, a, h))
                self.assertLessEqual(abs(tr["flight_time_s"] - ref_T(v, a, h)), 1e-6 * ref_T(v, a, h))

    def test_t_eng_02_decrease_with_k(self):
        """AC2: range, height, time strictly below ideal and strictly decreasing in k."""
        v, a, h = 20, 45, 0
        R0, H0, T0 = ref_R(v, a, h), ref_H(v, a, h), ref_T(v, a, h)
        prev = None
        for k in [0.005, 0.01, 0.02, 0.05]:
            with self.subTest(k=k):
                tr = drag_trajectory(v, a, h, k)
                self.assertLess(tr["range_m"], R0 * (1 - 1e-6))
                self.assertLess(tr["max_height_m"], H0 * (1 - 1e-6))
                self.assertLess(tr["flight_time_s"], T0 * (1 - 1e-6))
                if prev is not None:
                    self.assertLess(tr["range_m"], prev["range_m"])
                    self.assertLess(tr["max_height_m"], prev["max_height_m"])
                    self.assertLess(tr["flight_time_s"], prev["flight_time_s"])
                prev = tr

    def test_t_eng_03_gap_grows_with_k(self):
        """AC2: gap at the drag landing x grows with k."""
        v, a, h = 20, 45, 0
        gaps = []
        for k in [0.01, 0.02, 0.05]:
            tr = drag_trajectory(v, a, h, k)
            xl = tr["range_m"]
            t, x, y = E.trajectory(v, a, h, n=2000)
            yi = np.interp(xl, x, y)
            gaps.append(yi)
        self.assertLess(gaps[0], gaps[1] + 1e-9)
        self.assertLess(gaps[1], gaps[2] + 1e-9)

    def test_t_eng_04_strong_drag_below_ideal(self):
        """AC2: v=25, 60 deg, k=0.03 lies below the ideal parabola at shared x."""
        v, a, h = 25, 60, 0
        tr = drag_trajectory(v, a, h, 0.03)
        t, xi, yi = E.trajectory(v, a, h, n=2000)
        x = np.asarray(tr["x"])
        y = np.asarray(tr["y"])
        m = (x > 0) & (x < min(xi[-1], x[-1]))
        ideal_y = np.interp(x[m], xi, yi)
        self.assertTrue(np.all(y[m] <= ideal_y + 1e-6))
        self.assertLess(tr["range_m"], E.range_m(v, a, h))

    def test_t_eng_05_descent_steeper_than_mirror(self):
        """AC1/AC2: k=0 mirror coincides with descent; k>0 descent steeper at matched height."""
        tr0 = drag_trajectory(20, 45, 0, 0.0)
        x0 = np.asarray(tr0["x"]); y0 = np.asarray(tr0["y"])
        mx0 = np.asarray(tr0["mirror_x"]); my0 = np.asarray(tr0["mirror_y"])
        desc = np.interp(mx0, x0[np.argmax(y0):], y0[np.argmax(y0):])
        self.assertLess(np.max(np.abs(desc - my0)), 1e-3)
        # Compare slopes where the path crosses 2 m, below every apex tested.
        for k in (0.01, 0.02):
            with self.subTest(k=k):
                tr = drag_trajectory(20, 45, 0, k)
                asc, dsc = _slopes_at_height(np.asarray(tr["x"]), np.asarray(tr["y"]), 2.0)
                self.assertGreater(dsc / asc, 1.0)
                self.assertLess(dsc / asc, 3.0)

    def test_t_eng_06_landing_speed_below_ideal(self):
        """AC2: landing speed with drag is below ideal landing speed."""
        v, a, h = 20, 45, 0
        vi = math.hypot(v * math.cos(math.radians(a)), v * math.sin(math.radians(a)))
        for k in [0.01, 0.02, 0.05]:
            with self.subTest(k=k):
                self.assertLess(drag_trajectory(v, a, h, k)["landing_speed"], vi)

    def test_t_eng_07_terminal_velocity(self):
        """AC2: vertical drop approaches sqrt(g/k) within 1%."""
        k = 0.01
        from engine.drag import _solve
        sol, _ = _solve(0.0, -90.0, 500.0, k)
        tail = sol.sol(np.linspace(sol.t[-1] * 0.8, sol.t[-1], 50))
        vy_end = abs(tail[3, -1])
        target = math.sqrt(G / k)
        self.assertLessEqual(abs(vy_end - target) / target, 0.01)

    def test_t_eng_08_no_apex_reports_start(self):
        """AC2: h0>0 with downward angle has no apex; max height is the start height."""
        tr = drag_trajectory(10, -20, 5, 0.01)
        self.assertAlmostEqual(tr["max_height_m"], 5.0, places=9)
        self.assertAlmostEqual(tr["apex_x"], 0.0, places=9)

    def test_t_eng_09_no_landing_raises(self):
        """AC2: a time cap too short to land raises instead of returning partial data."""
        from engine import drag as dmod
        old_cap = dmod.solve_ivp
        def short(fun, span, y0, **kw):
            return old_cap(fun, (0.0, 1e-3), y0, **kw)
        dmod.solve_ivp = short
        try:
            with self.assertRaises(RuntimeError):
                drag_trajectory(20, 45, 0, 0.01)
        finally:
            dmod.solve_ivp = old_cap

    def test_t_eng_10_samples_finite_and_fast(self):
        """AC2: about 300 finite samples; a solve is fast."""
        import time
        t0 = time.time()
        tr = drag_trajectory(20, 45, 0, 0.02)
        self.assertLess(time.time() - t0, 1.0)
        self.assertEqual(len(tr["x"]), 300)
        self.assertTrue(np.all(np.isfinite(tr["x"])))
        self.assertTrue(np.all(np.isfinite(tr["y"])))

    def test_t_unit_01_readouts_k0(self):
        """AC5: at k=0 differences are zero and no-air values equal closed form."""
        r = readouts_with_and_without_air(20, 45, 0, 0.0)
        for q in ("range", "height", "time"):
            self.assertLessEqual(abs(r[f"{q}_diff"]), 1e-6 * max(abs(r[f"{q}_no_air"]), 1.0))
        self.assertLessEqual(abs(r["range_no_air"] - ref_R(20, 45, 0)), 1e-6 * ref_R(20, 45, 0))

    def test_t_unit_02_readouts_negative_diffs(self):
        """AC5: k=0.02 differences are negative and equal with-air minus no-air."""
        r = readouts_with_and_without_air(20, 45, 0, 0.02)
        for q in ("range", "height", "time"):
            self.assertLess(r[f"{q}_diff"], 0)
            self.assertAlmostEqual(r[f"{q}_diff"], r[f"{q}_air"] - r[f"{q}_no_air"], places=9)

    def test_t_unit_03_predict_same_at_k0(self):
        """AC7: k=0 gives 'same' for range, height, time."""
        p = predict_direction(20, 45, 0, 0.0)
        self.assertEqual(p, {"range": "same", "height": "same", "time": "same"})

    def test_t_unit_04_predict_down_with_drag(self):
        """AC7: k=0.02 gives 'down' for range, height, time."""
        p = predict_direction(20, 45, 0, 0.02)
        self.assertEqual(p, {"range": "down", "height": "down", "time": "down"})

    def test_t_unit_05_validate_k(self):
        """AC8: rejects negative, >0.05, NaN, inf; accepts 0 and 0.05."""
        for bad in (-0.001, 0.06, float("nan"), float("inf")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_drag_k(bad)
        self.assertEqual(validate_drag_k(0), 0.0)
        self.assertEqual(validate_drag_k(0.05), 0.05)

    def test_t_unit_07_projectile_unchanged(self):
        """AC9: closed-form outputs equal stored values for a fixed input set."""
        self.assertAlmostEqual(E.flight_time(20, 45, 0), 2 * 20 * math.sin(math.radians(45)) / G, places=9)
        self.assertAlmostEqual(E.range_m(20, 45, 0), 40.8163265306, places=6)
        self.assertAlmostEqual(E.peak_height(20, 45, 0), 10.2040816327, places=6)

    def test_t_eng_07_size_range_closed_form(self):
        """Plot size: ideal range at v=20, 45 deg, h=0 about 40.8 m."""
        self.assertLess(abs(E.range_m(20, 45, 0) - 40.8) / 40.8, 0.05)


if __name__ == "__main__":
    unittest.main()
