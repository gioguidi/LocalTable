"""Check 40 government scan excerpts and their printed references, without OCR."""
import argparse
from collections import Counter
from decimal import Decimal
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "archival"), str(HERE.parent)]
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import digest, references
from independent import amount, evaluate
from history40 import test_history40


class PaperTests(unittest.TestCase):
    prior_root = sources = None
    test_header_spans = test_history40.CensusTests.test_header_spans

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "history-test.json").read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, pin in {
            "selection.txt": "dffedfbb1c422a334187980067c8fe3ab8dcce49ed1856f44d7467cb8444bea4",
            "history-test.json": "ef3ed784fbb6f3803b3414e9218432de2101c9b5c85002f4ae4488cee96eba76",
        }.items():
            self.assertEqual(digest(HERE / filename), pin)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history44-test")

    def test_no_reprints(self):
        pages = {(case["source"], case["page"]) for case in self.cases.values()}
        self.assertEqual(len(pages), 40)
        reports = Counter(url for url, page in pages)
        self.assertEqual(Counter(reports.values()), {1: 18, 2: 11})
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertNotEqual(seq, other_seq)
            self.assertFalse(rows & other_rows)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=44)

    def test_source_geometry(self):
        pages = (HERE / "selection.txt").read_text().splitlines()
        for line, name in zip(pages, self.cases, strict=True):
            with self.subTest(name=name):
                key, page, suffix, *bounds = line.split()
                self.assertEqual(name, key + "-" + suffix)
                report = self.data["reports"][key]
                if key.startswith("sr"):
                    url = f"https://www.cdc.gov/nchs/data/series/sr_11/sr11_{key[2:]}.pdf"
                elif key.startswith("c"):
                    url = f"https://www2.census.gov/library/publications/{key[1:5]}/demographics/P25-{key[5:]}.pdf"
                else:
                    self.assertTrue(key.startswith("wsp"))
                    url = f"https://pubs.usgs.gov/wsp/{key[3:]}/report.pdf"
                self.assertEqual(report["url"], url)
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
                    self.check_source(pdf, page, spec)

    def check_source(self, pdf, page, spec):
        args = ["-f", page, "-l", page, pdf]
        images = subprocess.check_output(["pdfimages", "-list", *args], text=True, timeout=60)
        # One page scan, sometimes followed by Census one-pixel inline stencils.
        scan, *extra = [line.split() for line in images.splitlines()[2:]]
        self.assertEqual(scan[2], "image")
        self.assertEqual(scan[5:8], ["gray", "1", "1"])
        self.assertEqual([int(scan[i]) for i in (3, 4, 12, 13)], spec["scan"])
        self.assertEqual(spec["scanStrips"], 1)
        for row in extra:
            self.assertTrue(pdf.stem.startswith("c"))
            self.assertEqual(row[2:5], ["stencil", "1", "1"])
        info = subprocess.check_output(["pdfinfo", "-box", *args], text=True, timeout=60)
        # pdftoppm renders the MediaBox. Some Census CropBoxes cut off page margins.
        size = re.search(r"MediaBox:\s+0\.00\s+0\.00\s+([0-9.]+)\s+([0-9.]+)", info)
        self.assertIsNotNone(size)
        w, h, dx, dy = spec["scan"]
        self.assertAlmostEqual(w * 72 / dx / float(size[1]), 1, delta=0.01)
        self.assertAlmostEqual(h * 72 / dy / float(size[2]), 1, delta=0.01)

    def rows(self, name):
        case = self.cases[name]
        for row in case["cells"][case["headerRows"]:]:
            self.assertTrue(row[0])
            values = row[case["labelColumns"]:]
            if any(values):
                self.assertTrue(all(amount(v) or v in ("-", "(NA)", "*") for v in values))
                numbers = [a[0] if (a := amount(v)) else None for v in values]
                if any(n is not None for n in numbers):
                    yield numbers

    def test_targets(self):
        totals = Counter()
        for name, case in self.cases.items():
            totals.update(evaluate(case, {}))
            totals["numericRows"] += len(list(self.rows(name)))
        expected = dict(images=40, amounts=1034, negatives=17, headers=429, numericRows=231, labels=271)
        self.assertEqual({k: totals[k] for k in expected}, expected)

    def test_health_totals(self):
        for total, *parts in zip(*self.rows("sr006-diagnosis"), strict=True):
            self.assertEqual(total, sum(parts))
        for total, men, women in self.rows("sr009-tests"):
            self.assertEqual(total, men + (women or 0))
        for total, *parts in self.rows("sr012-periodontal"):
            self.assertLessEqual(abs(total - sum(parts)), Decimal("0.1"))
        for total, mild, a, b, c, severe, x, y, z in self.rows("sr015-severity"):
            self.assertEqual(total, mild + (severe or 0))
            self.assertEqual(mild, a + b + (c or 0))
            self.assertEqual(severe or 0, (x or 0) + (y or 0) + (z or 0))
        for name in ("sr018-regions", "sr018-income"):
            for actual, expected, diff, actual2, expected2, diff2 in self.rows(name):
                self.assertEqual(actual - expected, diff)
                self.assertEqual(actual2 - expected2, diff2)

    def test_census_totals(self):
        for total, *parts in zip(*self.rows("c1968387-projections"), strict=True):
            self.assertLessEqual(abs(total - sum(parts)), 1_000)
        # Five mutually exclusive age bands and a total, each rounded to a thousand.
        for table, unit in (("c1968384-stateage", 1_000), ("c1975539-pacific", 1)):
            for total, *columns in self.rows(table):
                self.assertLessEqual(abs(total - sum(columns[:5])), 3 * unit)
                self.assertLessEqual(abs(columns[6] - sum(columns[2:5])), 2 * unit)
        # Both the 1974 estimate and its change from 1970 are rounded to thousands.
        for now, _, base, _, change, _ in self.rows("c1975544-northeast"):
            self.assertLessEqual(abs(now - base - change), 1_000)
        for *_, a, b, c in self.rows("c1985963-accuracy"):
            self.assertEqual(a + b + c, 100)
        for a, b, c, d, x, y, z, t in self.rows("c1975544-households"):
            self.assertEqual(a - b, x or 0)
            self.assertEqual(c - d, z or 0)
            self.assertEqual(round(100 * (a - b) / b, 1), y or 0)
            self.assertEqual(round(100 * (c - d) / d, 1), t or 0)

    def test_flow_ranges(self):
        for name in self.cases:
            if name.startswith("wsp"):
                for high, low, mean, *_ in self.rows(name):
                    if high is not None:
                        self.assertGreaterEqual(high, mean)
                    if low is not None:
                        self.assertLessEqual(low, mean)
        for name, area in (("wsp0584-blackriver", 82), ("wsp0585-canyon", 7)):
            for _, _, mean, per_mile, *_ in self.rows(name):
                self.assertLessEqual(abs(mean / area - per_mile), Decimal("0.005"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperTests.prior_root = args.prior
    PaperTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
