"""Regression tests: Explore default gravity is unchanged (AC9, T-ENG-05) and the existing
Compare/Explore UI and oracle suites still pass unchanged (AC9, T-REG-01)."""
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.projectile import Engine  # noqa: E402
import tests.test_ui_contract as ui_contract  # noqa: E402
import tests.test_engine_oracle as engine_oracle  # noqa: E402
import tests.test_compare_feature as compare_feature  # noqa: E402

E = Engine()

# Reference (v, angle_deg, h) set used to pin the Explore-path default g=9.8 output.
REFERENCE_SET = [
    (20.0, 45.0, 0.0),
    (20.0, 30.0, 10.0),
    (10.0, 60.0, 5.0),
    (30.0, 15.0, 20.0),
    (5.0, 75.0, 0.0),
]


def _explicit_default_values(v, a, h):
    """Values computed by the same closed form with g passed explicitly as 9.8."""
    return (
        E.flight_time(v, a, h, g=9.8),
        E.range_m(v, a, h, g=9.8),
        E.peak_height(v, a, h, g=9.8),
    )


class TestExploreDefaultGravity(unittest.TestCase):
    def test_t_eng_05_default_g_is_bitwise_identical(self):
        """AC9: default-g call returns bitwise the same values as an explicit g=9.8 call.

        Guards that the Explore path (which calls without g) keeps g=9.8 exactly.
        """
        for v, a, h in REFERENCE_SET:
            with self.subTest(v=v, a=a, h=h):
                got = (E.flight_time(v, a, h), E.range_m(v, a, h), E.peak_height(v, a, h))
                want = _explicit_default_values(v, a, h)
                self.assertEqual(got, want)

    def test_t_eng_05_default_g_equals_module_constant(self):
        """AC9: the module default G is 9.8, the value Explore uses."""
        self.assertEqual(E.G, 9.8)
        for v, a, h in REFERENCE_SET:
            with self.subTest(v=v, a=a, h=h):
                self.assertEqual(E.range_m(v, a, h), E.range_m(v, a, h, g=9.8))

    def test_t_eng_05_reference_values_stable(self):
        """AC9: closed-form values at the reference set match the independent formula."""
        G = 9.8
        for v, a, h in REFERENCE_SET:
            with self.subTest(v=v, a=a, h=h):
                vy = v * math.sin(math.radians(a))
                T = (vy + math.sqrt(vy * vy + 2 * G * h)) / G
                R = v * math.cos(math.radians(a)) * T
                H = h + vy * vy / (2 * G)
                self.assertAlmostEqual(E.flight_time(v, a, h), T, places=12)
                self.assertAlmostEqual(E.range_m(v, a, h), R, places=12)
                self.assertAlmostEqual(E.peak_height(v, a, h), H, places=12)


class TestExistingSuitesUnchanged(unittest.TestCase):
    """AC9: existing Compare and Explore UI contract tests and engine oracle tests pass.

    The test classes are imported and run through unittest, so their own assertions
    (not copies) decide the result.
    """

    def _run_module(self, module):
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        result = unittest.TestResult()
        suite.run(result)
        failures = [str(t) for t, _ in result.failures + result.errors]
        self.assertEqual(failures, [], f"failing cases in {module.__name__}")
        self.assertGreater(result.testsRun, 0)

    def test_t_reg_01_ui_contract_unchanged(self):
        """AC9: existing Explore and Compare ui_contract tests pass unchanged."""
        self._run_module(ui_contract)

    def test_t_reg_01_engine_oracle_unchanged(self):
        """AC9: existing engine oracle tests pass unchanged."""
        self._run_module(engine_oracle)

    def test_t_reg_01_compare_feature_unchanged(self):
        """AC9: existing Compare planet feature tests pass unchanged."""
        self._run_module(compare_feature)


if __name__ == "__main__":
    unittest.main()
