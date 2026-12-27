"""Audit bank collection 35 and its transcriptions offline without any OCR."""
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
        cls.data = json.loads(MANIFESTS["banks35-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        for filename, expected in {
            "selection.md": "a64bc35c51f8e5a177ded1d7f5292864c3955e948864d5bdf91c8e1235fff6cc",
            "order.txt": "4c7c539c86a027c68faac810cec6d508d0cec46b918920e9c0c1a2ba47cb2cf1",
            "banks-test.json": "f710e246b54be7715c749cf2e042edf924dc309a6ba1187ff50da45dde4287b8",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)

        check_lock(self, self.data, self.cases)

    def test_disjoint_from_earlier_paper_sets(self):
        check_distinct(self, self.data, "banks35-test")
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=35)

    def test_selection_and_distinct_pages(self):
        order = (HERE / "order.txt").read_text().splitlines()
        earlier = (HERE.parent / "banks34" / "order.txt").read_text().splitlines()
        self.assertEqual(order[:6], earlier[14:])
        # Skip line six because Richmond is already represented by line one.
        reports = self.data["reports"]
        selected = [0, 1, 2, 3, 4, 6, 7]
        self.assertEqual(list(reports), [order[i].split()[0] for i in selected])
        self.assertEqual(len({report["issuer"] for report in reports.values()}), 7)
        for index in selected:
            key, city, path = order[index].split()
            report = reports[key]
            self.assertEqual(report["index"], index)
            self.assertEqual(report["issuer"], "Federal Reserve Bank of " + city.replace("_", " "))
            self.assertEqual(report["archiveYear"], int(key[-4:]))
            self.assertEqual(report["url"], "https://fraser.stlouisfed.org/files/docs/historical/" + path)
        pages = set()
        for name, spec in self.data["tables"].items():
            pages.add((name.split("-")[0], spec["page"]))
            x, y, width, height = spec["crop"]
            self.assertGreater(min(x, y, width, height, spec["page"]), 0)
            self.assertLessEqual(x + width, spec["native"][0])
            self.assertLessEqual(y + height, spec["native"][1])
            self.assertNotIn("matrixPoints", spec)
            self.assertNotIn("dpi", spec)
        self.assertEqual(Counter(key for key, _ in pages), {key: 2 for key in reports})

    def test_scoreable_cells(self):
        stats, widths, headers = Counter(), Counter(), Counter()
        for name, case in self.cases.items():
            stats.update(evaluate(case, {}))
            self.assertEqual(case["labelColumns"], 1)
            widths[len(case["cells"][0]) - 1] += 1
            headers[case["headerRows"]] += 1
            self.assertIn(len(self.figures(name)), range(3, 10), name)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (14, 230, 0))
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 94)
        self.assertEqual(widths, {2: 10, 3: 1, 4: 3})
        self.assertEqual(headers, {2: 8, 3: 4, 4: 1, 5: 1})

    def figures(self, name):
        case = self.cases[name]
        # Blank positions count as zero only in arithmetic checks.
        return [[amount(cell)[0] if cell else 0 for cell in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_subtotals_and_deductions(self):
        # The subtotal immediately follows the slice of numeric rows.
        for (start, stop), names in {
            (0, 2): ("ric1967-assets", "atl1954-assets", "min1955-assets", "dal1930-assets"),
            (0, 3): ("kc1921-assets", "ny1937-assets", "sf1943-assets"),
            (0, 4): ("ric1967-earnings", "min1955-earnings"),
            (0, 5): ("sf1943-earnings",),
            (2, 5): ("dal1930-assets",),
            (3, 5): ("atl1954-earnings", "ny1937-earnings"),
            (4, 6): ("ny1937-assets", "sf1943-assets"),
            (5, 7): ("dal1930-assets",),
            (5, 8): ("atl1954-assets",),
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(sum(column[start:stop]), column[stop], name)
        for name in ("atl1954-earnings", "ny1937-earnings"):
            for column in zip(*self.figures(name), strict=True):
                self.assertEqual(column[0] - column[1], column[2], name)

    def test_literal_amounts_and_blank_positions(self):
        # The 1920 net charge is italicized with no printed minus sign. Its
        # subtractive role in the sum must not alter the literal reference.
        case = self.cases["kc1921-earnings"]
        self.assertEqual(case["cells"][6][3], "1,749.90")
        for year, column in enumerate(zip(*self.figures("kc1921-earnings"), strict=True), 1918):
            adjustment = 2 * column[4] if year == 1920 else 0
            self.assertEqual(sum(column[:-1]) - adjustment, column[-1], year)
        self.assertEqual(sum(row.count("") for row in case["cells"][2:]), 7)
        self.assertEqual(self.cases["kc1921-assets"]["cells"][-1][0], "")
        self.assertEqual(self.cases["atl1954-assets"]["cells"][8][1], "0")
        self.assertEqual([r[1] for r in self.cases["sf1943-assets"]["cells"][7:10]], ["0"] * 3)
        self.assertEqual(self.cases["dal1930-volume"]["cells"][1], ["", "1930", "", "1929", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    BankScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
