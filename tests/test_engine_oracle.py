"""Engine oracle tests: closed-form checks against independent formulas (AC1, AC5, AC6, AC7, AC9)."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine.projectile import Engine  # noqa: E402

E = Engine()
G = 9.8
SPEEDS = [5, 10, 20, 30]
ANGLES = [0, 15, 30, 45, 60, 75, 90]
HEIGHTS = [0, 5, 10, 20]


def ref_T(v, a, h):
    """Independent reference flight time: positive root of y(t)=0."""
    vy = v * math.sin(math.radians(a))
    if h == 0:
        return 2 * vy / G
    return (vy + math.sqrt(vy * vy + 2 * G * h)) / G


def ref_R(v, a, h):
    """Independent reference range."""
    return v * math.cos(math.radians(a)) * ref_T(v, a, h)


def ref_H(v, a, h):
    """Independent reference peak height."""
    vy = v * math.sin(math.radians(a))
    return h + vy * vy / (2 * G)


def close(got, want):
    """Relative 1e-6, absolute 1e-9 when the true value is 0."""
    if abs(want) < 1e-12:
        return abs(got) <= 1e-9
    return abs(got - want) <= 1e-6 * abs(want)


class TestEngineOracle(unittest.TestCase):
    def test_tc_eng_01_closed_form_grid(self):
        """AC1: range, height and flight time match closed-form reference over the grid."""
        for v in SPEEDS:
            for a in ANGLES:
                for h in HEIGHTS:
                    with self.subTest(v=v, a=a, h=h):
                        self.assertTrue(close(E.range_m(v, a, h), ref_R(v, a, h)))
                        self.assertTrue(close(E.peak_height(v, a, h), ref_H(v, a, h)))
                        self.assertTrue(close(E.flight_time(v, a, h), ref_T(v, a, h)))

    def test_tc_eng_01_plot_sizes(self):
        """AC1: apex height and range at v=20, 45 deg, h=0 are about 10.2 and 40.8."""
        H = E.peak_height(20, 45, 0)
        R = E.range_m(20, 45, 0)
        self.assertLess(abs(H - 10.2) / 10.2, 0.2)
        self.assertLess(abs(R - 40.8) / 40.8, 0.2)

    def test_tc_eng_02_degenerate_inputs(self):
        """AC1: 90 deg gives zero range; 0 deg at h=0 gives zero time and one point."""
        self.assertLess(abs(E.range_m(20, 90, 0)), 1e-9)
        self.assertEqual(E.flight_time(20, 0, 0), 0.0)
        t, x, y = E.trajectory(20, 0, 0)
        self.assertEqual(len(t), 1)
        with self.assertRaises(ValueError):
            E.check_input(0, 45, 0)

    def test_tc_eng_03_trajectory_shape(self):
        """AC1: t strictly increasing 0..T with 200 points; y reaches 0 at landing."""
        t, x, y = E.trajectory(20, 45, 10)
        self.assertEqual(len(t), 200)
        self.assertTrue(np.all(np.diff(t) > 0))
        self.assertAlmostEqual(t[-1], E.flight_time(20, 45, 10), places=9)
        self.assertAlmostEqual(y[-1], 0.0, places=9)

    def test_tc_eng_04_velocity_linearity(self):
        """AC5: vx constant at v cos(theta); vy slope -9.8."""
        t = np.linspace(0, 2.0, 50)
        vx, vy = E.velocity_at(20, 40, t)
        self.assertTrue(np.allclose(vx, 20 * math.cos(math.radians(40))))
        slope = np.polyfit(t, vy, 1)[0]
        self.assertLess(abs(slope + 9.8), 1e-6)

    def test_tc_eng_05_best_angle(self):
        """AC7: sweep best within 0.5 deg of analytic and of scipy; known cases hold."""
        for v, h in [(20, 0), (20, 10), (10, 20), (30, 5)]:
            with self.subTest(v=v, h=h):
                angles, ranges = E.range_sweep(v, h)
                grid_best = angles[np.argmax(ranges)]
                analytic = math.degrees(math.atan(v / math.sqrt(v * v + 2 * G * h)))
                self.assertLessEqual(abs(grid_best - analytic), 0.5)
                res = minimize_scalar(lambda a: -E.range_m(v, a, h), bounds=(0, 90), method="bounded")
                self.assertLessEqual(abs(grid_best - res.x), 0.5)
                self.assertLessEqual(abs(E.best_angle(v, h) - analytic), 1e-9)
        self.assertLessEqual(abs(E.best_angle(20, 0) - 45.0), 1e-9)
        # Analytic maximiser atan(v/sqrt(v^2+2gh)) at v=20, h=10 is about 29.0 deg (the
        # 35.6 in the earlier draft was wrong); check against the formula itself.
        self.assertLessEqual(abs(E.best_angle(20, 10) - math.degrees(math.atan(20 / math.sqrt(400 + 2 * G * 10)))), 1e-9)
        self.assertLessEqual(abs(E.best_angle(10, 20) - math.degrees(math.atan(10 / math.sqrt(100 + 2 * G * 20)))), 1e-9)

    def test_tc_eng_05_best_below_45_when_raised(self):
        """AC7: at h=10 the best angle is below 45 degrees."""
        self.assertLess(E.best_angle(20, 10), 45.0)
        self.assertTrue(abs(E.best_angle(20, 10) - 45.0) > 1.0)

    def test_tc_eng_06_equal_time_dots(self):
        """AC9: dots at t=k*dt up to T, landing included; speed smallest near apex."""
        dt = 0.5
        t, x, y = E.equal_time_dots(20, 45, 0, dt)
        T = E.flight_time(20, 45, 0)
        self.assertTrue(np.allclose(t[:-1], np.arange(len(t) - 1) * dt))
        self.assertAlmostEqual(t[-1], T, places=9)
        dist = np.hypot(np.diff(x), np.diff(y))
        speed = dist / np.diff(t)
        apex_idx = int(np.argmin(np.abs(t - E.apex_time(20, 45))))
        k = max(0, min(len(speed) - 1, apex_idx))
        self.assertLess(speed[k], speed[0])
        self.assertLess(speed[k], speed[-1])

    def test_tc_eng_08_complementary_equal_at_zero(self):
        """AC6: at h=0 complementary ranges agree to relative 1e-6."""
        for a1, a2 in [(30, 60), (15, 75)]:
            with self.subTest(a1=a1):
                r1 = E.range_m(20, a1, 0)
                r2 = E.range_m(20, a2, 0)
                self.assertLessEqual(abs(r1 - r2), 1e-6 * r1)

    def test_tc_eng_09_complementary_differ_when_raised(self):
        """AC6/AC8: at h=10 complementary ranges differ."""
        r1 = E.range_m(20, 30, 10)
        r2 = E.range_m(20, 60, 10)
        self.assertGreater(abs(r1 - r2), 1e-6 * max(r1, r2))

    def test_tc_eng_01_range_plot_size(self):
        """Plot size: peak range value at v=20, h=0 about 40.8."""
        angles, ranges = E.range_sweep(20, 0)
        self.assertLess(abs(ranges.max() - 40.8) / 40.8, 0.2)

    def test_tc_ui_03_two_path_range_size(self):
        """Plot size: range at v=20, angle 30, h=0 about 35.3."""
        R = E.range_m(20, 30, 0)
        self.assertLess(abs(R - 35.3) / 35.3, 0.2)


if __name__ == "__main__":
    unittest.main()
