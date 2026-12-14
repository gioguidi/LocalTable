"""Offline scoring checks. No model, download, worksheet, or clipboard access."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import HERE, classify, evaluate, score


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

    def test_only_correct_typed_amounts_count_toward_false_alarms(self):
        self.assertNotIn("orange",self.score())
        # A label, exact text, a correct number, a wrong number, and a dash.
        self.run_data["automatic"]["orange"]=[[0,0],[0,1],[0,2],[1,1],[1,2]]
        result=self.score()
        self.assertEqual((result["orange"],result["typedOrange"],result["otherOrange"]),(5,1,2))
        for points in (None, [[0,1],[0,1]], [[1,3]], [[-1,2]], [[True,1]], [1]):
            with self.subTest(points=points), self.assertRaises(ValueError):
                self.run_data["automatic"]["orange"]=points
                self.score()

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

    def test_holdout_is_separate_and_uses_the_shared_source_list(self):
        extra = HERE / "holdout"
        cases = json.loads((extra / "cases.json").read_text())
        sources = json.loads((HERE / "sources.json").read_text())
        self.assertTrue(cases.keys().isdisjoint(json.loads((HERE / "cases.json").read_text())))
        self.assertEqual(len(cases), 5)
        self.assertEqual(len({case["pdf"] for case in cases.values()}), 4)
        self.assertTrue(all(case["pdf"] in sources for case in cases.values()))
        amounts = [v for case in cases.values() for row in case["amounts"] for v in row if v is not None]
        self.assertEqual(len(amounts), 102)

    def test_additional_sets_have_separate_images_and_denominators(self):
        for name, count, groups in [
            ("holdout", 7, {"scan": 47, "150dpi": 55, "85dpi": 55}),
            ("issuers", 8, {"150dpi": 122, "85dpi": 122}),
        ]:
            with self.subTest(name=name), TemporaryDirectory() as folder:
                work = Path(folder)
                (work / "outputs").mkdir()
                hashes = (HERE / name / "image-hashes.json").read_text()
                (work / "images.json").write_text(hashes)
                for image, digest in json.loads(hashes).items():
                    record = {"image": image, "sha256": digest, "run": "test", "readSeconds": 0,
                              "result": {"error": "no table"}}
                    target = work / "outputs" / Path(image).with_suffix(".json")
                    target.write_text(json.dumps(record))
                with self.assertRaisesRegex(ValueError, "--" + name):
                    score(work)
                with self.assertRaisesRegex(ValueError, "Choose one"):
                    score(work, holdout=True, issuers=True)
                results = score(work, **{name: True})
                self.assertEqual(len(results), count)
                for group, expected in groups.items():
                    actual = sum(v["automatic"]["missing"] for v in results.values() if v["group"] == group)
                    self.assertEqual(actual, expected)

    def test_issuers_use_distinct_reports(self):
        extra = HERE / "issuers"
        cases = json.loads((extra / "cases.json").read_text())
        reports = {case["pdf"] for case in cases.values()}
        self.assertEqual(reports, {"amzn.pdf", "msft.pdf"})
        self.assertTrue(reports.issubset(json.loads((HERE / "sources.json").read_text())))
        for other in (HERE, HERE / "holdout"):
            existing = json.loads((other / "cases.json").read_text())
            self.assertTrue(reports.isdisjoint(case["pdf"] for case in existing.values()))


if __name__ == "__main__":
    unittest.main()
