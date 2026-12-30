"""Verify the collection 47 public paper scans without running OCR."""
import argparse
from collections import Counter
from itertools import combinations, pairwise
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "archival"), str(HERE.parent)]
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import digest, references
from independent import evaluate
from history43 import test_history43
from history44 import test_history44


class PaperTests(unittest.TestCase):
    prior_root = sources = None
    rows = test_history44.PaperTests.rows
    test_header_spans = test_history44.PaperTests.test_header_spans

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "4d5add1053d4d8939e8a7d4d87eaa8e8060eafc799f6c9a4b144b56961a4b5be",
            "history-test.json": "02dba91df9939c369019240612902732af0c9f116c316776eaa2d3938e7119f5",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        self.assertEqual(len({case["source"] for case in self.cases.values()}), 8)
        check_distinct(self, self.data, "history47-test")
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=47)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        for line, name in zip(pages, self.cases, strict=True):
            with self.subTest(name=name):
                key, page, suffix, *bounds = line.split()
                self.assertEqual(name, key + "-" + suffix)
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
                    self.assertEqual(digest(pdf), self.data["reports"][key]["sha256"])
                    check = (test_history43.RuledScanTests if key.endswith("acc")
                             else test_history44.PaperTests)
                    check.check_source(self, pdf, page, spec)

    def test_targets(self):
        totals = Counter()
        for name, case in self.cases.items():
            totals.update(evaluate(case, {}))
            totals["numericRows"] += len(list(self.rows(name)))
            self.assertIn(case["headerRows"], (1, 2, 3))
            self.assertGreaterEqual(len(case["cells"][0]) - case["labelColumns"], 2)
        expected = dict(images=8, amounts=279, negatives=3, headers=76, numericRows=74, labels=75)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def test_census(self):
        for row in zip(*self.rows("c1985976-counties"), strict=True):
            total, growing, percent, slower, share, new, losses, change = row
            self.assertEqual(round(100 * growing / total, 1), percent)
            self.assertEqual(round(100 * slower / growing, 1), share)
            self.assertEqual(growing - total + new - losses, change)
        for previous, current in pairwise(self.rows("c1985974-households")):
            self.assertGreaterEqual(previous[0], current[0])

    def test_health(self):
        total, *parts = self.rows("sr019-ages")
        self.assertEqual(total[0], sum(n for n, _ in parts))
        for column in zip(*self.rows("sr022-deciles"), strict=True):
            self.assertTrue(all(a < b for a, b in pairwise(column)))
        self.assertEqual(sum(row.count(None) for row in self.rows("sr031acc-hearing")), 12)

    def test_discharge(self):
        for name in ("wsp0564-menominee", "wsp0565-canal"):
            *months, total = self.rows(name)
            for high, low, mean, *_ in months:
                self.assertLessEqual(low, mean)
                self.assertLessEqual(mean, high)
            if name == "wsp0564-menominee":
                self.assertEqual(total[0], max(r[0] for r in months))
                self.assertEqual(total[1], min(r[1] for r in months))
                self.assertEqual(total[-1], sum(r[-1] for r in months))
            else:
                self.assertEqual(total[:3], [None] * 3)
                self.assertEqual(round(sum(r[-1] for r in months), -2), total[-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperTests.prior_root = args.prior
    PaperTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
