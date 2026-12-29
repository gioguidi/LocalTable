"""Check the historic Census paper scans without running OCR."""
import argparse
from collections import Counter
from decimal import Decimal
from itertools import combinations
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "archival"), str(HERE.parent)]
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import digest, references
from independent import amount, evaluate
from history36 import test_history36


class CensusTests(unittest.TestCase):
    prior_root = sources = None
    check_source = test_history36.CensusTests.check_source

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "1c3b67d8af6f9b45d10567397b8e997c6a25712fecb9787a343de73be26bcee7",
            "history-test.json": "669101c39660a80e52377c8a95c2c076f59da0437f2d1faa1e2ce441e3540c76",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history39-test")

    def test_no_reprints(self):
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=39)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        self.assertEqual(len(pages), 14)
        self.assertEqual(len(self.data["reports"]), 14)
        for line, name in zip(pages, self.cases, strict=True):
            issue, page, suffix, *bounds = line.split()
            key = "census" + issue
            self.assertEqual(name, key + "-" + suffix)
            report = self.data["reports"][key]
            self.assertEqual(report["issuer"], "U.S. Census Bureau")
            self.assertEqual(report["url"], f"https://www2.census.gov/prod2/popscan/p60-{issue}.pdf")
            spec = self.data["tables"][name]
            self.assertEqual((spec["page"], spec["dpi"]), (int(page), 192))
            x, y, right, bottom = (int(s) * 3 for s in bounds)
            self.assertEqual(spec["crop"], [x, y, right - x, bottom - y])
            self.assertGreater(min(spec["crop"]), 0)
            w, h, dx, dy = spec["scan"]
            self.assertLessEqual(right * dx, w * 192)
            self.assertLessEqual(bottom * dy, h * 192)
            if self.sources:
                pdf = self.sources / (key + ".pdf")
                self.assertEqual(digest(pdf), report["sha256"])
                self.check_source(pdf, page, spec["scan"])

    def test_targets(self):
        totals, marks = Counter(), Counter()
        for case in self.cases.values():
            totals.update(evaluate(case, {}))
            self.assertEqual(case["labelColumns"], 1)
            for label, *values in case["cells"][case["headerRows"]:]:
                self.assertTrue(label)
                marks.update(v for v in values if not amount(v))
                totals["numericRows"] += int(any(amount(v) for v in values))
                totals["currency"] += sum("$" in v for v in values)
        self.assertEqual(marks, {"": 73, "(NA)": 2, "(X)": 6, "-": 5, "(Z)": 1, "...": 9})
        expected = dict(images=14, amounts=857, negatives=36, currency=23, headers=348, numericRows=176, labels=192)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def rows(self, name):
        case = self.cases["census" + name]
        return [[a[0] if (a := amount(v)) else None for v in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_signed_changes(self):
        for new, _, old, diff, _ in self.rows("102-b"):
            self.assertEqual(new - old, diff)
        for new, old, diff, new_rate, old_rate, change in self.rows("133-a"):
            self.assertEqual(new - old, diff)
            self.assertEqual(new_rate - old_rate, change)
        for new, old, diff in self.rows("152-b"):
            self.assertEqual(new - old, diff or 0)
        for new, old, change, value, prior, percent, share, base, diff in self.rows("136-d"):
            self.assertEqual(round(100 * (new - old) / old, 1), change)
            self.assertEqual(round(100 * (value - prior) / prior, 1), percent)
            self.assertEqual(share - base, diff)

    def test_rates_and_ratios(self):
        for total, below, rate in self.rows("158-b"):
            self.assertEqual(round(100 * below / total, 1), rate)
        for _, new, old, percent in self.rows("161-b"):
            self.assertEqual(round(100 * (new - old) / old, 1), percent)
        for revised, old, ratio in self.rows("167-b"):
            self.assertEqual(round(revised / old, 3), ratio)

    def test_family_counts(self):
        for row in (0, 6):
            group = self.rows("076-a")[row:row + 6]
            for total, families, head, children, other, unrelated in list(zip(*group, strict=True))[:3]:
                self.assertEqual(families + unrelated, total)
                self.assertEqual(head + children + other, families)
        for column in (0, 2):
            total, family, married, male, female, other, men, women = [
                row[column] for row in self.rows("126-c")[:8]
            ]
            self.assertEqual(family + other, total)
            self.assertEqual(married + male + female, family)
            self.assertEqual(men + women, other)

    def test_printed_rounding(self):
        # The sales row prints -2.5 even though the displayed shares differ by -2.6.
        sales = self.rows("075-c")[5]
        self.assertEqual((sales[5], sales[1] - sales[3]), (Decimal("-2.5"), Decimal("-2.6")))
        # For 1974 to 1975 the report uses the revised 1974 base.
        rows = self.rows("117-a")
        constant = [[current[0], *adjusted[1:]]
                    for current, adjusted in zip(rows[:9], rows[9:18], strict=True)]
        changes = zip((0, 1, 2, 4, 5, 6, 7), rows[18:], strict=True)
        differences = [(i, j, rate, round(100 * (new - old) / old, 1))
                       for i, change in changes
                       for j, (new, old, rate) in enumerate(zip(constant[i], constant[i + 1], change, strict=True))
                       if round(100 * (new - old) / old, 1) != rate]
        self.assertEqual(differences, [(2, 1, Decimal("-1.2"), Decimal("-1.3"))])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    CensusTests.prior_root = args.prior
    if args.sources:
        CensusTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
