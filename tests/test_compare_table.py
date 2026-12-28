"""Unit tests for compare_table and planet lookup (AC5, AC8)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from engine.compare_metrics import compare_table  # noqa: E402
from engine.projectile import planet_gravity  # noqa: E402


class TestCompareTable(unittest.TestCase):
    def test_t_eng_06_planet_gravity(self):
        """AC3/AC8: planet_gravity gives 9.8, 1.62, 3.71 and rejects unknown names."""
        self.assertEqual(planet_gravity("Earth"), 9.8)
        self.assertEqual(planet_gravity("Moon"), 1.62)
        self.assertEqual(planet_gravity("Mars"), 3.71)
        for bad in ("Venus", ""):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    planet_gravity(bad)

    def test_t_eng_03_ratio_equals_inverse_g(self):
        """AC5: ratio B/A equals g_A/g_B for equal speed and angle at h=0."""
        names = ["Earth", "Moon", "Mars"]
        for pa in names:
            for pb in names:
                with self.subTest(pa=pa, pb=pb):
                    rows, ratio = compare_table(20, 0, 45, pa, 45, pb)
                    g_a = planet_gravity(pa)
                    g_b = planet_gravity(pb)
                    want = g_a / g_b
                    for key in ("range", "max_height", "flight_time"):
                        self.assertLessEqual(abs(ratio[key] - want), 1e-6 * want)

    def test_t_eng_03_moon_over_earth_ratio(self):
        """AC5: Moon/Earth ratio at equal speed and angle is 6.049."""
        rows, ratio = compare_table(20, 0, 45, "Earth", 45, "Moon")
        self.assertLess(abs(ratio["range"] - 9.8 / 1.62), 1e-6 * 6.05)

    def test_t_eng_03_same_planet_ratio_one(self):
        """AC5: same planet, same angle gives ratio 1."""
        rows, ratio = compare_table(20, 0, 45, "Moon", 45, "Moon")
        self.assertAlmostEqual(ratio["range"], 1.0, places=12)

    def test_t_eng_07_ratio_none_when_a_zero(self):
        """AC4/AC5: ratio is None when the A value is 0, no exception."""
        rows, ratio = compare_table(20, 0, 0, "Earth", 45, "Moon")
        self.assertIsNone(ratio["range"])
        self.assertIsNone(ratio["flight_time"])

    def test_t_inp_01_bad_input_raises(self):
        """AC8: invalid speed or unknown planet raises ValueError."""
        with self.assertRaises(ValueError):
            compare_table(float("nan"), 0, 45, "Earth", 45, "Moon")
        with self.assertRaises(ValueError):
            compare_table(-1, 0, 45, "Earth", 45, "Moon")
        with self.assertRaises(ValueError):
            compare_table(20, 0, 45, "Venus", 45, "Moon")


if __name__ == "__main__":
    unittest.main()
