import unittest
from simulator import extract_measurements


class MeasurementParserTest(unittest.TestCase):
    def test_regular_scientific_values(self):
        self.assertEqual(
            extract_measurements("ngspice log\n  vavg = 4.9e+00 from=5m to=6m\nimin = -1e-02\n", ("vavg", "imin")),
            {"vavg": 4.9, "imin": -0.01},
        )

    def test_missing_and_nonfinite_values_fail(self):
        for log in ("", "vavg = nan", "vavg = inf", "vavg = failed"):
            with self.subTest(log=log), self.assertRaises(ValueError):
                extract_measurements(log, ("vavg",))


if __name__ == "__main__":
    unittest.main()
