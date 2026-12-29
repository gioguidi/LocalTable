"""Verify the seventh follow-up sample of U.S. Census paper scans without OCR."""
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
from history40 import test_history40


class CensusTests(unittest.TestCase):
    prior_root = sources = None
    check_source = test_history40.CensusTests.check_source
    test_header_spans = test_history40.CensusTests.test_header_spans
    rows = test_history40.CensusTests.rows

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "959ece2470362dcf492005547d96c6d2432cca8bb5c5d3567a3d74ca9ba99708",
            "history-test.json": "d2831872b94ef37489f3d2b6ae12c9186ae9e28a4205cd59dd2c587e255ae30c",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history41-test")

    def test_no_reprints(self):
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=41)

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
        self.assertEqual(marks, {"": 23, "...": 4})
        expected = dict(images=7, amounts=284, negatives=16, headers=187, numericRows=54, labels=58)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def test_changes_and_rates(self):
        for population, below, _, share in self.rows("098-h"):
            self.assertEqual(round(100 * below / population, 1), share)
        for current, prior, difference, change in self.rows("115-a"):
            self.assertEqual(current - prior, difference)
            self.assertEqual(round(100 * difference / prior, 1), change)
        for current, prior, difference, rate, old_rate, delta in self.rows("138-a"):
            self.assertEqual(current - prior, difference)
            self.assertEqual(rate - old_rate, delta)

    def test_renters(self):
        renters = self.rows("119-b")
        for i, (total, pct, rest, below, share, above, other) in enumerate(renters):
            base = renters[i // 3 * 3]
            self.assertEqual(below + above, total)
            self.assertEqual(pct + rest, 100)
            self.assertEqual(round(100 * below / total, 1), pct)
            self.assertEqual(round(100 * below / base[3], 1), share)
            self.assertEqual(round(100 * above / base[5], 1), other)

    def test_rounded_subtotals(self):
        # The published count is one thousand above the sum of the printed bands.
        households = self.rows("109-b")
        counts, pct, _, income, shares = zip(*households, strict=True)
        self.assertEqual(counts[0] - sum(counts[1:]), 1)
        for column in (pct, income, shares):
            self.assertEqual(column[0], sum(column[1:]))
        families = self.rows("124-b")
        for row in families[1:-1]:
            for i in range(4):
                self.assertEqual(round(100 * row[i] / families[0][i], 1), row[i + 4])
        residuals = [sum(parts) - total for total, *parts in zip(*families[:-1], strict=True)]
        self.assertEqual(residuals[:4], [0, 1, -1, -2])
        self.assertTrue(all(abs(value) <= Decimal("0.1") for value in residuals[4:]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    CensusTests.prior_root = args.prior
    if args.sources:
        CensusTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
