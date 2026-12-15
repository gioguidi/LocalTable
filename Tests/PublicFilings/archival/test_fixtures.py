"""Offline integrity and arithmetic checks. No reader or report files required."""
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rebuild import references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class ArchivalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "scans.json").read_text())
        cls.refs = references(cls.data)

    def test_selection_and_coverage(self):
        selection = json.loads((HERE / "selection.json").read_text())
        reports = self.data["reports"]
        self.assertEqual(len(reports), selection["issuerCount"])
        self.assertEqual(set(self.refs), {key + "-" + kind for key in reports
                                         for kind in selection["statements"]})
        self.assertEqual(len({spec["pngSha256"] for spec in self.data["tables"].values()}), 22)
        expected = dict(selection["order"])
        for key, report in reports.items():
            self.assertIn(int(key[-4:]), selection["yearsInOrder"])
            self.assertTrue(report["url"].startswith("https://archive.org/download/" + expected[key[:-4]] + "/"))
            self.assertRegex(report["sha256"], "^[0-9a-f]{64}$")
        stats = Counter()
        dashes = 0
        for name, ref in self.refs.items():
            spec = self.data["tables"][name]
            width, height = spec["native"]
            x, y, w, h = spec["crop"]
            self.assertTrue(0 <= x < x+w <= width and 0 <= y < y+h <= height)
            self.assertRegex(spec["pngSha256"], "^[0-9a-f]{64}$")
            self.assertTrue(all(isinstance(cell, str) for row in ref["cells"] for cell in row))
            dashes += sum(cell == "—" for row in ref["cells"][ref["headerRows"]:] for cell in row[1:])
            stats.update(evaluate(ref, {}))
            self.assertEqual(len(self.figures(name)), selection["amountRows"])
        self.assertEqual(dashes, 5)
        self.assertEqual([stats[k] for k in ("amounts", "headers", "labels", "other")], [226, 113, 159, 93])

    def figures(self, name):
        ref = self.refs[name]
        result = []
        for row in ref["cells"][ref["headerRows"]:]:
            numbers = []
            for cell in row[ref["labelColumns"]:]:
                if cell in ("", "—"):
                    numbers.append(0)  # Arithmetic only. Scoring still distinguishes blanks and dashes.
                else:
                    target = amount(cell)
                    self.assertIsNotNone(target, (name, cell))
                    self.assertGreater(target[0], 0)
                    numbers.append(target[0])
            if any(numbers):
                result.append(numbers)
        return result

    def test_single_period_subtotals(self):
        def totals(key):
            return [sum(row) for row in self.figures(key)]

        assets = totals("hershey1960-assets")
        self.assertEqual(sum(assets[:4]), assets[4])
        profit = self.figures("hershey1960-income")
        self.assertEqual(profit[0][1] - profit[1][1], profit[2][1])
        self.assertEqual(profit[3][0] + profit[4][0], profit[4][1])
        self.assertEqual(profit[2][1] - profit[4][1], profit[5][1])
        for key in ("hormel1960", "boeing1960"):
            assets = totals(key + "-assets")
            self.assertEqual(sum(assets[:5]), assets[5])
            profit = totals(key + "-income")
            self.assertEqual(profit[0] + profit[1], profit[2])
        expenses = self.figures("boeing1960-income")
        self.assertEqual(sum(row[0] for row in expenses[3:]), expenses[5][1])

    def test_comparative_statements(self):
        for c in (0, 1):
            def column(key):
                return [row[c] for row in self.figures(key)]

            for key, count in [("american1970-assets", 5), ("american1970-income", 5), ("sears1960-income", 3),
                               ("mills1960-assets", 3), ("penney1960-assets", 4), ("safeway1960-assets", 5)]:
                values = column(key)
                self.assertEqual(sum(values[:count]), values[count], (key, c))
            assets = column("sears1960-assets")
            self.assertEqual(assets[3] - assets[4], assets[5])
            assets = column("heinz1970-assets")
            self.assertEqual(assets[1] + assets[2], assets[3])
            for key in ("safeway1960-income", "heinz1970-income", "busch1960-income"):
                values = column(key)
                self.assertEqual(values[0] - values[1], values[2], (key, c))
                self.assertEqual(values[2] - values[3], values[4], (key, c))
            profit = column("kroger1960-income")
            self.assertEqual(profit[1] + profit[2], profit[3])
            self.assertEqual(profit[0] - profit[3], profit[4])

            # Additional totals or components printed directly below the crop.
            self.assertEqual(sum(column("kroger1960-assets")), [188197047, 197628567][c])
            self.assertEqual(sum(column("busch1960-assets")), [63404238, 58335582][c])
            self.assertEqual(sum(column("penney1960-income")[1:]), [1374475653, 1330166185][c])
            tax = [11459000, 10847000][c]
            self.assertEqual(sum(column("mills1960-income")[1:]) + tax, [562679949, 526302900][c])


if __name__ == "__main__":
    unittest.main()
