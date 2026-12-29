"""Check the historic Census paper scans without running OCR."""
import argparse
from collections import Counter
from decimal import Decimal
from itertools import combinations
import json
from pathlib import Path
import re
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
            "selection.txt": "ff6bdf327d658a305bd32e9f4189bc0617d992ceaa333963d7ae4056d1ecb6ab",
            "history-test.json": "8c1fabdeac30648f77aaffd6c87dfe3f8792dca45db38a2c31d6557d82e2f122",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history40-test")

    def test_no_reprints(self):
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=40)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        self.assertEqual(len(pages), 7)
        self.assertEqual(len(self.data["reports"]), 7)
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
        self.assertEqual(marks, {"": 31, "(NA)": 10, "(X)": 4, "[²]": 5})
        expected = dict(images=7, amounts=361, negatives=9, currency=19, headers=206, numericRows=62, labels=74)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def rows(self, name):
        case = self.cases["census" + name]
        return [[a[0] if (a := amount(v)) else None for v in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_header_spans(self):
        def index(address):
            match = re.fullmatch(r"([A-Z])([1-9][0-9]*)", address)
            self.assertIsNotNone(match)
            return int(match[2]) - 1, ord(match[1]) - ord("A")

        for table in self.data["tables"].values():
            header = table["cells"][:table["headerRows"]]
            anchors = {(r, c) for r, row in enumerate(header) for c, text in enumerate(row) if text}
            covered = set(anchors)
            for span in table["headerSpans"]:
                (r, c), (last, right) = map(index, span.split(":"))
                self.assertIn((r, c), anchors)
                area = {(i, j) for i in range(r, last + 1) for j in range(c, right + 1)}
                self.assertGreater(len(area), 1)
                self.assertEqual(area & covered, {(r, c)})
                covered.update(area)
            self.assertEqual(covered, {(r, c) for r, row in enumerate(header) for c in range(len(row))})

    def test_income_changes(self):
        for new, old, early, total, prior, first, second, change in self.rows("033-e"):
            self.assertEqual(round(100 * (total - prior) / prior, 1), change)
            if new is not None:
                self.assertEqual(round(100 * (new - old) / old, 1), first)
                self.assertEqual(round(100 * (old - early) / early, 1), second)
            else:
                self.assertEqual((old, early, first, second), (None,) * 4)

    def test_rounded_distributions(self):
        # The six printed shares for $3,000 to $4,999 add to 98.
        residuals = [sum(shares) - total for total, *shares in self.rows("039-d")]
        self.assertEqual(residuals, [1, 0, -2, -1, 0, -1, -1])
        for total, male, married, paid, unpaid, other, female, base, *counts in zip(*self.rows("090-b"), strict=True):
            self.assertEqual(male + female, total)
            for delta in (male - married - other, married - paid - unpaid, base - sum(counts)):
                self.assertLessEqual(abs(delta), Decimal("0.1"))

    def test_poverty(self):
        people = self.rows("061-d")
        for new, below, rate, old, prior, base, change, growth in people:
            if rate is not None:
                self.assertEqual(round(100 * below / new, 1), rate)
                self.assertEqual(round(100 * prior / old, 1), base)
                self.assertEqual(round(100 * (new - old) / old, 1), change)
                self.assertEqual(round(100 * (below - prior) / prior, 1), growth)
        for total, children, share in zip(*people[:3], strict=True):
            if share is not None:
                self.assertEqual(round(100 * children / total, 1), share)
        metro = self.rows("071-5")
        for row in metro:
            for c in (0, 3, 6):
                total, below, percent = row[c:c + 3]
                self.assertEqual(round(100 * below / total, 1), percent)
        # Counts in thousands may differ by one due to rounding.
        for c in (0, 1, 3, 4, 6, 7):
            total, family, head, kids, _, other, unrelated, young, old = [row[c] for row in metro]
            self.assertEqual(family + unrelated, total)
            self.assertLessEqual(abs(family - head - kids - other), 1)
            self.assertLessEqual(abs(total - young - old), 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    CensusTests.prior_root = args.prior
    if args.sources:
        CensusTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
