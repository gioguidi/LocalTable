"""Offline scoring checks. No model, download, worksheet, or clipboard access."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import classify, evaluate


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.case = {"columns": [2024, 2023], "amounts": [[1200, -300], [14, None]]}
        self.mapping = {"shape": [2, 3], "blocks": [[2, 3]], "rows": [1, 2], "columns": [2, 3]}
        cells = [["Sales", "1,200", "(300)"], ["Other", "14", "—"]]
        self.run_data = {
            "result": {"tables": [{"cells": cells}]},
            "automatic": {"writes": 1, "request": {"cells": cells},
                          "payload": {"values": [["Sales", "1,200", -300], ["Other", 14000, "—"]],
                                      "percent": [[False] * 3] * 2}}}

    def score(self):
        return evaluate(self.case, self.mapping, self.run_data, "automatic")

    def test_text_is_not_a_number_and_dashes_are_excluded(self):
        result = self.score()
        self.assertEqual(result["amounts"], 3)
        self.assertEqual(result["typed"], 1)
        self.assertEqual(result["rightText"], 1)
        self.assertEqual(result["wrongNumber"], 1)
        self.assertEqual(result["attemptsWithMisses"], 1)
        self.assertEqual(classify("(1,200)", False, -1200), "rightText")
        self.assertEqual(classify("1 2", False, 12), "otherText")
        self.assertEqual(classify(-300, True, -300), "wrongNumber")

    def test_absence_stays_in_denominator(self):
        self.run_data["result"]["tables"][0]["fallback"] = True
        self.assertEqual(self.score()["fallbackImages"], 1)
        self.mapping["columns"] = [2, None]
        self.assertEqual(self.score()["missing"], 1)
        self.run_data = {"result": {"error": "timeout"}}
        self.assertEqual(self.score()["missing"], 3)
        self.assertEqual(self.score()["readFailures"], 1)

    def test_changed_or_duplicate_coordinates_require_review(self):
        for key, bad in [("rows", [2, 1]), ("rows", [1, 1]), ("columns", [1, 4]),
                         ("columns", [2, 2]), ("shape", [3, 3]), ("blocks", [[1, 3], [1, 3]])]:
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                evaluate(self.case, {**self.mapping, key: bad}, self.run_data, "automatic")


if __name__ == "__main__":
    unittest.main()
