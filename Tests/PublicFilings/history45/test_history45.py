"""Verify the collection 45 government paper scans without running OCR."""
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
            "selection.txt": "d1a5bec8275a5e9e099798b35fdef82c3ea0b80a7001c5c58836dd72f12464e8",
            "history-test.json": "0a05261486fd1f56988957cfe417f7db6a68e6613cc1bc1cce60dffbda19fc10",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        self.assertEqual(len({case["source"] for case in self.cases.values()}), 16)
        check_distinct(self, self.data, "history45-test")

    def test_no_reprints(self):
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=45)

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
                    # NCHS accessible editions store each scan in horizontal strips.
                    check = (test_history43.RuledScanTests if key.endswith("acc")
                             else test_history44.PaperTests)
                    check.check_source(self, pdf, page, spec)

    def test_targets(self):
        totals = Counter()
        for name, case in self.cases.items():
            totals.update(evaluate(case, {}))
            totals["numericRows"] += len(list(self.rows(name)))
        expected = dict(images=16, amounts=605, negatives=16, headers=237, numericRows=125, labels=130)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def test_health_totals(self):
        rows = list(self.rows("sr029-height"))
        for total, *parts in zip(*rows, strict=True):
            self.assertEqual(total, sum(parts))
        for row in rows:
            self.assertEqual(row[0], sum(row[1:5]))
            self.assertEqual(row[5], sum(row[6:]))
        for total, men, women, *_ in self.rows("sr010-disease"):
            self.assertLessEqual(abs(total - men - women), 1)
        for total, debris, calculus in self.rows("sr016acc-hygiene"):
            self.assertEqual(total, debris + calculus)
        for name, size in (("sr020acc-rates", 4), ("sr027acc-teeth", 3)):
            for row in self.rows(name):
                for start in (0, size):
                    actual, expected, difference = row[start:start + 3]
                    self.assertEqual(actual - expected, difference or 0)

    def test_rounding(self):
        for total, *shares in zip(*self.rows("c1968390-school"), strict=True):
            self.assertLessEqual(abs(sum(n or 0 for n in shares) - total), Decimal("0.1"))
        for _, natural, births, deaths, _ in self.rows("c1975545-migration"):
            self.assertLessEqual(abs(natural - births + deaths), Decimal("0.1"))
        for shares in zip(*self.rows("sr030-eyes"), strict=True):
            self.assertLessEqual(abs(sum(shares) - 100), Decimal("0.2"))

    def test_discharge(self):
        for name in ("wsp0571-santee", "wsp0572-tacoma", "wsp0575-waimea"):
            rows = list(self.rows(name))
            for high, low, mean, *_ in rows:
                self.assertLessEqual(low, mean)
                self.assertLessEqual(mean, high)
            if name != "wsp0575-waimea":
                *months, year = rows
                self.assertEqual(max(row[0] for row in months), year[0])
                self.assertEqual(min(row[1] for row in months), year[1])
                self.assertLessEqual(abs(sum(row[-1] for row in months) - year[-1]), 100)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperTests.prior_root = args.prior
    PaperTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
