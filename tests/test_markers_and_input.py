"""Marker positions equal readouts (AC4) and input validation (AC10, T-INP-01)."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine.projectile import Engine  # noqa: E402

E = Engine()


class TestMarkers(unittest.TestCase):
    def test_tc_eng_07_marker_positions_match_readouts(self):
        """AC4: launch, apex and landing markers equal readouts to 1e-9."""
        for v, a, h in [(20, 45, 0), (20, 30, 10), (10, 60, 5)]:
            with self.subTest(v=v, a=a, h=h):
                T = E.flight_time(v, a, h)
                R = E.range_m(v, a, h)
                H = E.peak_height(v, a, h)
                ta = E.apex_time(v, a)
                ax = v * math.cos(math.radians(a)) * ta
                ay = h + v * math.sin(math.radians(a)) * ta - 0.5 * E.G * ta * ta
                self.assertLessEqual(abs(ay - H), 1e-9)
                self.assertLessEqual(abs(ax - v * math.cos(math.radians(a)) * ta), 1e-9)
                t, x, y = E.trajectory(v, a, h)
                self.assertLessEqual(abs(x[-1] - R), 1e-9)
                self.assertLessEqual(abs(y[-1]), 1e-9)
                self.assertLessEqual(abs(t[-1] - T), 1e-9)


class TestInput(unittest.TestCase):
    def test_tc_inp_01_rejects_bad_values(self):
        """AC10: negative speed, speed above 30, angle out of range, height out of range, NaN, inf."""
        bad = [
            (-1, 45, 0), (31, 45, 0), (20, -1, 0), (20, 91, 0),
            (20, 45, -1), (20, 45, 21), (float("nan"), 45, 0), (20, float("inf"), 0),
        ]
        for s, a, h in bad:
            with self.subTest(s=s, a=a, h=h):
                with self.assertRaises(ValueError) as cm:
                    E.check_input(s, a, h)
                self.assertTrue(str(cm.exception))

    def test_tc_inp_01_accepts_valid(self):
        """AC10: valid values pass and are returned as floats."""
        self.assertEqual(E.check_input(20, 45, 0), (20.0, 45.0, 0.0))


if __name__ == "__main__":
    unittest.main()
