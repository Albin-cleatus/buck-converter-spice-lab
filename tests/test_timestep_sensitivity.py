import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare_timesteps import CASE_FIELDS, compare_sweeps, read_sweep
from regulate import KEYS, regulated_cases


class TimestepSensitivityTest(unittest.TestCase):
    def setUp(self):
        self.root = TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.coarse = Path(self.root.name) / "coarse.csv"
        self.fine = Path(self.root.name) / "fine.csv"
        self.rows = [dict(zip(CASE_FIELDS, (f"{value:.9g}" for value in case))) |
                     dict.fromkeys(KEYS, 1.0) for case in regulated_cases()]

    def write_rows(self, path, rows):
        with path.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=(*CASE_FIELDS, *KEYS))
            writer.writeheader()
            writer.writerows(rows)

    def test_matches_case_keys_not_row_order(self):
        self.write_rows(self.coarse, self.rows)
        changed = [row.copy() for row in self.rows]
        changed[3]["peak_current"] = 1.5
        self.write_rows(self.fine, reversed(changed))
        result = compare_sweeps(self.coarse, self.fine)
        self.assertEqual(result["matched_cases"], 27)
        self.assertAlmostEqual(result["fine_peak"]["margin_to_model_limit_A"], 0.7)
        difference = result["largest_case_specific_differences"]["peak_current"]
        self.assertEqual(difference["absolute_difference"], 0.5)
        self.assertEqual(difference["case"], {field: float(changed[3][field]) for field in CASE_FIELDS})

    def test_rejects_invalid_case_sets_and_nonfinite_values(self):
        bad_case = self.rows[0] | {"vin_V": 42}
        nonfinite = self.rows[0] | {"peak_current": float("nan")}
        for rows in (self.rows[:-1], self.rows + self.rows[:1],
                     [bad_case] + self.rows[1:], [nonfinite] + self.rows[1:]):
            self.write_rows(self.coarse, rows)
            with self.assertRaises(ValueError):
                read_sweep(self.coarse)


if __name__ == "__main__":
    unittest.main()
