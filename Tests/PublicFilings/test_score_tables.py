"""Offline whole-table checks, including changes that the amount score cannot see."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import HERE, evaluate
from score_tables import check_table


class TableScoringTests(unittest.TestCase):
    def setUp(self):
        self.case = {"columns": [2024, 2023], "amounts": [[12, -3], [4, None]]}
        self.ref = {"units": "(In millions)", "period": "Years ended",
                    "dates": ["March 31,", "March 30,"], "sections": {"1": ["Operations:"]},
                    "dollars": [1], "labels": ["Net sales", "Other"]}
        self.values = [["(in millions)", "", ""], ["Years ended", "", ""],
                       ["", "March 31,", "March 30,"], ["", 2024, 2023], ["Operations:", "", ""],
                       ["Net sales", 12, -3], ["Other", 4, "—"]]
        self.raw = [[str(value) for value in row] for row in self.values]
        self.raw[5][1:] = ["$ 12", "$ (3)"]
        self.map = {"shape": [7, 3], "blocks": [[7, 3]], "rows": [6, 7], "columns": [2, 3]}
        self.payload = {"values": self.values, "percent": [[False] * 3 for _ in self.values]}
        self.record = {"result": {"tables": [{"cells": self.raw}]},
                       "automatic": {"writes": 1, "request": {"cells": self.raw}, "payload": self.payload}}

    def check(self):
        amounts = evaluate(self.case, self.map, self.record, "automatic")
        return {**amounts, **check_table(self.ref, self.case, self.map, self.record, "automatic", amounts)}

    def test_clean_table_and_amount_regression(self):
        self.assertEqual(self.check()["fullTables"], 1)
        self.values[5][2] = 3
        stats = self.check()
        self.assertEqual((stats["fullTables"], stats["attemptsWithMisses"], stats["attemptsWithTableErrors"]),
                         (0, 1, 1))

    def test_correct_numbers_are_insufficient(self):
        for r, c, value, category in [
                (0, 0, "(In thousands)", "unit"), (1, 0, "", "period"), (2, 2, "March 31,", "date"),
                (3, 1, 2023, "year"), (4, 0, "Financing:", "section"), (5, 0, "Other", "label"),
                (6, 2, "", "dash"), (6, 2, 0, "dash"), (0, 2, 99, "layout")]:
            with self.subTest(category=category, value=value):
                original = self.values[r][c]
                self.values[r][c] = value
                stats = self.check()
                self.assertEqual((stats["complete"], stats["attemptsWithMisses"]), (1, 0))
                self.assertEqual((stats["fullTables"], stats["attemptsWithTableErrors"]), (0, 1))
                self.assertGreater(stats[category + "Errors"], 0)
                self.values[r][c] = original

    def test_currency_mark_is_separate_from_amount_conversion(self):
        for value in ("12", "€ 12", "$ 12 $"):
            with self.subTest(value=value):
                self.raw[5][1] = value
                self.assertEqual(self.check()["currencyErrors"], 1)
        self.record["automatic"]["writes"] = 0
        self.assertEqual(self.check()["attemptsWithTableErrors"], 0)

    def test_inserted_currency_column_does_not_excuse_misaligned_year(self):
        self.map.update({"shape": [7, 4], "blocks": [[7, 4]], "columns": [3, 4]})
        for i, (raw, values, percent) in enumerate(zip(self.raw, self.values, self.payload["percent"])):
            raw.insert(1, "$" if i == 5 else "")
            values.insert(1, raw[1])
            percent.insert(1, False)
        self.raw[5][2] = "12"
        self.assertEqual(self.check()["fullTables"], 1)
        self.values[3][1:3] = [2024, ""]
        self.assertEqual(self.check()["yearErrors"], 1)
        self.assertEqual(self.check()["layoutErrors"], 1)

    def test_wrapped_label_requires_text_on_the_amount_row(self):
        self.ref["sections"] = {}
        self.values[4][0], self.values[5][0] = "Net", "sales"
        self.assertEqual(self.check()["fullTables"], 1)
        self.values[4][0], self.values[5][0] = "Net sales", ""
        self.assertEqual(self.check()["fullTables"], 0)

    def test_failed_read_or_missing_column_cannot_pass(self):
        self.map["columns"][1] = None
        self.assertEqual(self.check()["fullTables"], 0)
        self.record = {"result": {"error": "timeout"}}
        stats = self.check()
        self.assertEqual((stats["readFailures"], stats["fullTables"], stats["attemptsWithTableErrors"]),
                         (1, 0, 0))

    def test_public_references_and_archived_maps(self):
        images = 0
        for base in [HERE, HERE / "issuers", HERE / "holdout"]:
            cases = json.loads((base / "cases.json").read_text())
            refs = json.loads((base / "references.json").read_text())
            before = json.loads((base / "layout-1.9.0.json").read_text())
            after = json.loads((base / "layout.json").read_text())
            self.assertEqual(refs.keys(), cases.keys())
            self.assertEqual(before.keys(), after.keys())
            images += len(after)
            for slug, mapping in after.items():
                name = slug.removeprefix("low-")
                case, ref = cases[name], refs[name]
                count = len(case["amounts"])
                self.assertEqual(len(ref["labels"]), count)
                self.assertEqual(len(ref.get("notes", ref["labels"])), count)
                self.assertEqual(len(ref.get("dates", case["columns"])), len(case["columns"]))
                for index in ref["dollars"] + list(map(int, ref.get("sections", {}))):
                    self.assertIn(index, range(1, count+1))
                self.assertEqual(len(mapping["rows"]), count)
                self.assertEqual(len(mapping["columns"]), len(case["columns"]))
                for layout in (mapping, before[slug]):
                    blocks = layout["blocks"]
                    self.assertEqual(layout["shape"], [sum(h for h, w in blocks) + len(blocks)-1,
                                                       max(w for h, w in blocks)])
                    self.assertLessEqual(max(layout["rows"]), layout["shape"][0])
        self.assertEqual(images, 41)


if __name__ == "__main__":
    unittest.main()
