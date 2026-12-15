"""Offline checks of the additional paper statements. No images or OCR needed."""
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


class FieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "field.json").read_text())
        cls.refs = references(cls.data)

    def figures(self, key):
        case = self.refs[key]
        for row in case["cells"][case["headerRows"]:]:
            cells = row[case["labelColumns"]:]
            if any(cell not in ("", "—") for cell in cells):
                # The two printed (.6) cells count as text in the fixed-grid scorer.
                # Blanks and dashes contribute nothing to sums. Retain them in the scored grid.
                yield [0 if cell in ("", "—") else amount(cell.replace("(.", "(0."))[0] for cell in cells]

    def test_selection_and_signed_figures(self):
        plan = json.loads((HERE / "field-selection.json").read_text())
        slugs = {key: slug for key, slug, _ in plan["order"]}
        reports = self.data["reports"]
        self.assertEqual(len(reports), plan["issuerCount"])
        self.assertEqual(set(self.refs), {key + "-" + kind for key in reports for kind in ("income", "cash")})
        self.assertEqual(len({t["pngSha256"] for t in self.data["tables"].values()}), 16)
        earlier = json.loads((HERE / "scans.json").read_text())
        self.assertTrue({r["sha256"] for r in reports.values()}.isdisjoint(
            r["sha256"] for r in earlier["reports"].values()))
        for key, report in reports.items():
            self.assertTrue(report["url"].startswith("https://archive.org/download/" + slugs[key[:-4]] + "/"))
            self.assertRegex(report["sha256"], "^[0-9a-f]{64}$")
        stats = Counter()
        negatives = 0
        for key, spec in self.data["tables"].items():
            x, y, w, h = spec["crop"]
            width, height = spec["native"]
            self.assertTrue(0 <= x < x+w <= width and 0 <= y < y+h <= height)
            self.assertRegex(spec["pngSha256"], "^[0-9a-f]{64}$")
            stats.update(evaluate(self.refs[key], {}))
            rows = list(self.figures(key))
            self.assertEqual(len(rows), 8 if key.endswith("-cash") else 6)
            negatives += sum(n < 0 for row in rows for n in row)
        self.assertEqual(negatives, 93)
        self.assertEqual([stats[k] for k in ("headers", "labels", "amounts", "other")], [155, 163, 354, 109])

    def test_income(self):
        for key in ("drpepper1981", "gap1989", "walgreens1992", "dollar1996", "limited1991", "tandy1994"):
            # Dollar General and Tandy alternate amounts with percentages.
            step = 2 if key in ("dollar1996", "tandy1994") else 1
            for sales, cost, gross, expense, profit, _ in list(zip(*self.figures(key + "-income")))[::step]:
                self.assertEqual(sales + (cost if key == "walgreens1992" else -cost), gross, key)
                if key != "tandy1994":
                    signed = key in ("gap1989", "walgreens1992")
                    self.assertEqual(gross + (expense if signed else -expense), profit, key)

        # Reconcile the other two issuers to net income on the cash flow statement.
        # These expenses appear immediately below the fixed income excerpts.
        for key, adjustments in (("borden1988", [232700, 206200, 166900]),
                                 ("woolworth1995", [241 - 69, 30 + 49, 168 + 558 - 303])):
            earnings = next(self.figures(key + "-cash"))
            for i, (sales, *costs) in enumerate(zip(*self.figures(key + "-income"))):
                self.assertEqual(sales - sum(costs) - adjustments[i], earnings[i], key)

    def test_cash_flows(self):
        def columns(key):
            return list(zip(*self.figures(key + "-cash")))

        for column in columns("drpepper1981"):
            self.assertEqual(sum(column[:4]), column[4])
        for column in columns("limited1991"):
            self.assertEqual(sum(column[:7]), column[7])
        boots = columns("walgreens1992")
        for detail, total in ((0, 1), (2, 3)):
            self.assertEqual(sum(boots[detail][1:6]), boots[total][6])
        # Reconcile with totals and any intervening amounts below the crop.
        self.assertEqual(list(map(sum, columns("borden1988"))), [120413, 318945, 372801])
        self.assertEqual(list(map(sum, columns("dollar1996"))), [-17769, 43257, 36196])
        self.assertEqual(list(map(sum, columns("gap1989"))),
                         [317877 + 2890 - 31572 + 12078, 236395 + 16166 - 23277 + 1586,
                          251543 + 14084 - 19807 + 18313])
        self.assertEqual(list(map(sum, columns("woolworth1995"))),
                         [520 + 45 + 63 - 159, -340 + 506 + 185 - 40, 105 + 70 + 188 + 304 + 124])
        self.assertEqual(list(map(sum, columns("tandy1994"))),
                         [268938 - 49344 - 85764 + 230938 + 220094 + 8504 - 218358,
                          322294 - 57491 - 30133 + 63965 - 16158 - 34341,
                          13680 - 41483 + 107295 + 81069 + 11882 - 56732,
                          146782 - 67388 + 18987 + 121719 + 89441 + 2955 - 16066])


if __name__ == "__main__":
    unittest.main()
