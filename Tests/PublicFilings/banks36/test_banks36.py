"""Verify the locked historical bank scans without downloading or running OCR."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class BankScanTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["banks36-test"].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        for name, expected in {
            "selection.md": "5f6e62ca0079e986d20ba2baf6e9d40f4b5670cbef009435cf65587fa927ad69",
            "order.txt": "22d952a9c69132d4d9f9d23665ac021c903ef48451247e199a56dddda27b3978",
            "banks-test.json": "6ecc81016aca06885fc14b823946bd4e8b0bcc84625c102b5c34dce0bb672e56",
        }.items():
            self.assertEqual(digest(HERE / name), expected, name)
        check_lock(self, self.data, self.cases)

    def test_distinct_inputs(self):
        check_distinct(self, self.data, "banks36-test")
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=36)

    def test_selection_and_pages(self):
        order = (HERE / "order.txt").read_text().splitlines()
        previous = (HERE.parent / "banks35" / "order.txt").read_text().splitlines()
        self.assertEqual(order[:5], previous[8:] + [previous[5]])
        reports = self.data["reports"]
        selected = [1, 4, 5, 6, 7, 8, 9]
        self.assertEqual(list(reports), [order[i].split()[0] for i in selected])
        self.assertEqual(len({r["issuer"] for r in reports.values()}), 7)
        for i in selected:
            key, city, path = order[i].split()
            report = reports[key]
            self.assertEqual(report["index"], i)
            self.assertEqual(report["issuer"], "Federal Reserve Bank of " + city.replace("_", " "))
            self.assertEqual(report["archiveYear"], int(key[-4:]))
            self.assertEqual(report["url"], "https://fraser.stlouisfed.org/files/docs/historical/" + path)
        pages = set()
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            pages.add((key, spec["page"]))
            x, y, width, height = spec["crop"]
            self.assertGreater(min(x, y, width, height, spec["page"]), 0)
            self.assertLessEqual(x + width, spec["native"][0])
            self.assertLessEqual(y + height, spec["native"][1])
            self.assertEqual("matrixPoints" in spec, key == "kc1938")
            self.assertNotIn("dpi", spec)
        self.assertEqual(Counter(key for key, _ in pages), {key: 2 for key in reports})

    def figures(self, name):
        case = self.cases[name]
        # Dashes and empty positions only stand for zero in arithmetic checks.
        return [[0 if c in ("", "—") else amount(c)[0] for c in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_numeric_coverage(self):
        counts, widths, headers = Counter(), Counter(), Counter()
        for name, case in self.cases.items():
            counts.update(evaluate(case, {}))
            self.assertEqual(case["labelColumns"], 1)
            widths[len(case["cells"][0]) - 1] += 1
            headers[case["headerRows"]] += 1
            self.assertIn(len(self.figures(name)), range(3, 10), name)
        self.assertEqual((counts["images"], counts["amounts"], counts["negatives"]), (14, 168, 0))
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 90)
        self.assertEqual(widths, {2: 13, 3: 1})
        self.assertEqual(headers, {1: 1, 2: 7, 3: 6})

    def test_totals_and_deductions(self):
        for (start, end), names in {
            (0, 2): ("ric1962-assets", "min1949-assets"),
            (0, 4): ("ric1962-earnings", "min1949-earnings", "ny1958-assets",
                     "sf1934-assets", "sf1934-earnings"),
            (0, 5): ("bos1957-earnings", "kc1938-assets"),
            (0, 6): ("kc1938-earnings",),
            (3, 6): ("ny1958-earnings",),
            (5, 8): ("ny1958-assets",),
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(sum(column[start:end]), column[end], name)
        for name, start in (("ny1958-earnings", 0), ("bos1957-earnings", 5)):
            for column in zip(*self.figures(name), strict=True):
                self.assertEqual(column[start] - column[start+1], column[start+2], name)

    def test_sparse_amounts(self):
        assets = self.figures("atl1943-assets")
        self.assertEqual(sum(row[0] for row in assets[:3]), assets[3][1])
        earnings = self.figures("atl1943-earnings")
        self.assertEqual(earnings[2][0] + earnings[3][0], earnings[3][1])
        self.assertEqual(earnings[1][1] + earnings[3][1], earnings[4][2])
        self.assertEqual(earnings[0][2] - earnings[4][2], earnings[5][2])
        self.assertEqual(self.cases["ric1962-earnings"]["cells"][4][2], "—")
        self.assertEqual(self.cases["sf1934-assets"]["cells"][5][1], "")
        self.assertEqual(self.cases["min1949-assets"]["cells"][-1][2], "0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    BankScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
