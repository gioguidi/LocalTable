"""Audit bank collection 34 and its transcriptions offline without any OCR."""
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
        cls.data = json.loads(MANIFESTS["banks34-test"].read_text())
        cls.cases = references(cls.data)

    def test_pinned_inputs_and_dataset_lock(self):
        for filename, expected in {
            "selection.md": "eaee30ca6d1f7edeecef55bd85378739d3e7f229c91da3089adb6ddc182e9965",
            "order.txt": "6cc701b1c429e669ed27f56c98142357a1c2191e3b394d1bf4c7c5b7831ed9da",
            "banks-test.json": "801c202308e0efb19eb1c0af19cb21f137a1e4a97b0d76b705e8e5d35b8605f4",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)

        check_lock(self, self.data, self.cases)

    def test_disjoint_from_earlier_paper_sets(self):
        check_distinct(self, self.data, "banks34-test")
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root)

    def test_selection_and_distinct_pages(self):
        reports = self.data["reports"]
        order = [line.split() for line in (HERE / "order.txt").read_text().splitlines()]
        self.assertEqual(len({entry[0] for entry in order}), 20)
        self.assertEqual(list(reports), [key for key, _, _ in order[:14]])
        self.assertEqual(len({city for _, city, _ in order[:12]}), 12)
        for index, (key, city, path) in enumerate(order[:14]):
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
            self.assertEqual("matrixPoints" in spec, name.startswith("kc1953-"))
        self.assertEqual(Counter(key for key, _ in pages), {key: 2 for key in reports})

    def test_scoreable_cells(self):
        stats, widths, headers = Counter(), Counter(), Counter()
        for name, case in self.cases.items():
            stats.update(evaluate(case, {}))
            self.assertEqual(case["labelColumns"], 1)
            widths[len(case["cells"][0]) - 1] += 1
            headers[case["headerRows"]] += 1
            self.assertIn(len(self.figures(name)), range(3, 11), name)
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (28, 447, 15))
        self.assertEqual(sum(len(self.figures(name)) for name in self.cases), 187)
        self.assertEqual(widths, {2: 23, 3: 3, 5: 2})
        self.assertEqual(headers, {1: 1, 2: 16, 3: 5, 4: 6})

    def figures(self, name):
        case = self.cases[name]
        rows = []
        for label, *cells in case["cells"][case["headerRows"]:]:
            self.assertTrue(label)
            if any(cells):
                # A printed dash acts as zero only in arithmetic checks.
                rows.append([0 if v == "—" else amount(v)[0] for v in cells])
        return rows

    def test_subtotals_and_deductions(self):
        # Each tuple is (first summand, exclusive stop, printed subtotal).
        # Indices start at zero and count only rows containing amounts.
        sums = {
            (0, 2, 2): ("ny1949-assets", "phi1955-assets", "phi1955-earnings", "cle1957-assets",
                        "ric1954-assets", "atl1951-assets", "chi1954-assets", "min1952-assets",
                        "dal1961-assets"),
            (0, 3, 3): ("chi1954-earnings", "dal1961-earnings"),
            (0, 4, 4): ("bos1953-earnings", "atl1951-earnings", "min1952-earnings"),
            (0, 5, 5): ("ric1954-earnings",),
            (0, 6, 6): ("kc1929-income",),
            (0, 8, 8): ("bos1953-assets",),
            (1, 4, 4): ("sf1926-liabilities",),
            (1, 6, 0): ("stl1956-volume",),
            (2, 4, 4): ("atl1951-assets", "stl1956-earnings"),
            (2, 5, 5): ("cle1957-assets", "chi1954-assets", "kc1929-liabilities"),
            (3, 5, 5): ("ny1949-earnings",),
            (3, 6, 6): ("phi1955-earnings",),
            (5, 8, 8): ("phi1955-assets",),
            (5, 8, 4): ("stl1956-earnings",),
            (6, 8, 8): ("bos1953-earnings",),
        }
        for (start, stop, total), names in sums.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(sum(column[start:stop]), column[total], name)
        for (gross, cost, net), names in {
            (0, 1, 2): ("ny1949-earnings", "cle1957-earnings", "stl1956-earnings"),
            (4, 5, 6): ("bos1953-earnings", "atl1951-earnings"),
            (2, 6, 7): ("phi1955-earnings",),
        }.items():
            for name in names:
                for column in zip(*self.figures(name), strict=True):
                    self.assertEqual(column[gross] - column[cost], column[net], name)
        for column in zip(*self.figures("atl1951-earnings"), strict=True):
            self.assertEqual(column[6] + column[7] - column[8], column[9])
        for column in zip(*self.figures("kc1953-assets"), strict=True):
            self.assertEqual(column[2] + column[7], column[8])

    def test_printed_totals_disagree_with_components(self):
        # The 1926 total on PDF page 22 is 10,000 below the printed components.
        # Keep every number as printed, including the total. The 1925 column adds up.
        current, previous = zip(*self.figures("sf1926-earnings"), strict=True)
        self.assertEqual(sum(current[:4]) - current[4], 10_000)
        self.assertEqual(sum(previous[:4]), previous[4])

        # Kansas City, PDF page 36. The 1953 securities subtotal is 40,000 too high.
        current, previous = zip(*self.figures("kc1953-assets"), strict=True)
        self.assertEqual(current[7] - sum(current[3:7]), 40_000)
        self.assertEqual(sum(previous[3:7]), previous[7])

    def test_signed_changes_and_shares(self):
        for current, previous, change in self.figures("stl1956-earnings"):
            self.assertEqual(current - previous, change)
        holdings = self.figures("dal1947-holdings")
        for current, _, previous, _, change in holdings:
            self.assertEqual(current - previous, change)
        for column in zip(*holdings, strict=True):
            self.assertEqual(column[1] + column[2], column[0])
            self.assertEqual(column[0] + sum(column[3:6]), column[6])
        # Section headings give the units. The cells show 100.0 without %.
        self.assertEqual((holdings[-1][1], holdings[-1][3]), (100, 100))
        banks = self.figures("dal1947-banks")
        for current, previous, change, district_rate, _ in banks:
            self.assertEqual(current - previous, change)
            self.assertGreater(change * district_rate, 0)
        # Only the first three columns are additive.
        for column in zip(*(row[:3] for row in banks), strict=True):
            self.assertEqual(sum(column[1:5]), column[0])
            self.assertEqual(column[7] + column[8], column[6])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    BankScanTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
