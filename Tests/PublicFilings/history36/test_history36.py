"""Verify the third historical Census sample offline, without OCR."""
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
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, digest, references
from check_scans import check_lock, check_distinct, check_prior_inputs, signature
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class CensusTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["history36-test"].read_text())
        cls.cases = references(cls.data)

    def test_pins(self):
        for filename, expected in {
            "selection.txt": "dbbb270fae90178bb6829d60dab03118f986075f65f9451623af75f3b29637be",
            "history-test.json": "793aa8c3ad7fc9e0a54ee8b13797efd470a341f4d3b7edb5d298af6c754ee6ad",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)
        check_lock(self, self.data, self.cases)

    def test_distinct_reports(self):
        check_distinct(self, self.data, "history36-test")

    def test_no_reprinted_tables(self):
        # Both 20 and 55 begin a distribution with six columns of 100 percent.
        for (seq, rows), (other_seq, other_rows) in combinations(map(signature, self.cases.values()), 2):
            self.assertFalse((rows & other_rows) - {(100,) * 6})
            self.assertNotEqual(seq, other_seq)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=36)

    def test_selected_reports_and_pages(self):
        reports = self.data["reports"]
        resolutions = Counter()
        selected = []
        for line in (HERE / "selection.txt").read_text().splitlines():
            issue, page, suffix, *bounds = line.split()
            key = "census" + issue.zfill(3)
            report = reports[key]
            self.assertEqual(report["url"], f"https://www2.census.gov/prod2/popscan/p60-{issue.zfill(3)}.pdf")
            self.assertEqual(report["issuer"], "U.S. Census Bureau")
            selected.append(key + "-" + suffix)
            spec = self.data["tables"][selected[-1]]
            self.assertEqual((spec["page"], spec["dpi"]), (int(page), 192))
            x, y, right, bottom = (3 * int(v) for v in bounds)
            self.assertEqual(spec["crop"], [x, y, right - x, bottom - y])
            self.assertGreater(min(spec["crop"]), 0)
            width, height, xppi, yppi = spec["scan"]
            self.assertLessEqual(right * xppi, width * spec["dpi"])
            self.assertLessEqual(bottom * yppi, height * spec["dpi"])
            resolutions[xppi, yppi] += 1
            if self.sources:
                pdf = self.sources / (key + ".pdf")
                self.assertEqual(digest(pdf), report["sha256"])
                self.check_source(pdf, page, spec["scan"])
        self.assertEqual(selected, list(self.cases))
        self.assertEqual([name.split("-")[0] for name in selected], list(reports))
        self.assertEqual(resolutions, {(200, 200): 4, (300, 300): 10})

    def check_source(self, pdf, page, scan):
        args = ["-f", page, "-l", page, pdf]
        images = subprocess.check_output(["pdfimages", "-list", *args], text=True, timeout=60)
        rows = images.splitlines()[2:]
        self.assertEqual(len(rows), 1)
        fields = rows[0].split()
        self.assertEqual(fields[2], "image")
        self.assertEqual(fields[5:8], ["gray", "1", "1"])
        self.assertEqual([int(fields[i]) for i in (3, 4, 12, 13)], scan)
        info = subprocess.check_output(["pdfinfo", *args], text=True, timeout=60)
        size = re.search(r"size:\s+([0-9.]+) x ([0-9.]+) pts", info)
        self.assertIsNotNone(size)
        for pixels, ppi, points in zip(scan[:2], scan[2:], size.groups(), strict=True):
            self.assertAlmostEqual(pixels * 72 / ppi / float(points), 1, delta=0.01)

    def test_printed_cells(self):
        stats, widths, marks = Counter(), Counter(), Counter()
        for name, case in self.cases.items():
            counts = evaluate(case, {})
            self.assertGreaterEqual(counts["amounts"], 6)
            stats.update(counts)
            self.assertEqual(case["labelColumns"], 1)
            widths[len(case["cells"][0]) - 1] += 1
            self.assertGreaterEqual(len(self.rows(name)), 3)
            for label, *cells in case["cells"][case["headerRows"]:]:
                self.assertTrue(label)
                marks.update(v for v in cells if not amount(v))
                stats["dollars"] += sum("$" in v for v in cells)
        self.assertEqual(marks, {"": 44, "(X)": 4})
        self.assertEqual(widths, {1: 1, 2: 1, 3: 8, 4: 2, 6: 2})
        self.assertEqual(sum(len(self.rows(name)) for name in self.cases), 141)
        self.assertEqual((stats["headers"], stats["labels"], stats["dollars"]), (338, 154, 40))
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (14, 459, 18))

    def rows(self, name):
        case = self.cases[name]
        return [[value[0] if (value := amount(v)) else None for v in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_income_distributions(self):
        farm = self.rows("census020-e")
        for rows in (self.rows("census014-a"), self.rows("census032-a"), farm[:5], farm[5:]):
            for total, *parts in zip(*rows, strict=True):
                self.assertEqual(total, sum(parts))
        for row in farm[:5]:
            for i in (0, 3):
                self.assertEqual(row[i], row[i + 1] + row[i + 2])
        for count, share in zip(farm[:5], farm[5:], strict=True):
            for value, percent, base in zip(count, share, farm[0], strict=True):
                self.assertLess(abs(100 * value / base - percent), 1)

    def test_printed_rounding(self):
        shares = self.rows("census055-a")[:-1]
        self.assertEqual([sum(parts) - total for total, *parts in zip(*shares, strict=True)],
                         list(map(Decimal, ("0.2", "0", "0", "-0.1", "0.1", "0.1"))))
        (total, base), *parts = self.rows("census065-a")
        self.assertEqual(sum(n for n, _ in parts) - total, -1000)
        self.assertEqual(sum(p for _, p in parts) - base, Decimal("0.1"))
        differences = [(n, p, round(100 * n / total, 1)) for n, p in parts if round(100 * n / total, 1) != p]
        self.assertEqual(differences, [(13_432_000, Decimal("21.8"), Decimal("21.7"))])

    def test_ratios_and_subgroups(self):
        for total, older, ratio in self.rows("census046-a"):
            self.assertEqual(round(older / total, 2), ratio)
        counts = [row[0] for row in self.rows("census058-a")]
        self.assertEqual(counts[0], counts[1] + counts[3])
        # Ages 20–24 are a subset of ages 16–24.
        self.assertEqual(counts[1], counts[4] + sum(counts[6:11]))
        self.assertEqual(counts[1], sum(counts[11:]))

    def test_signed_changes(self):
        rows = self.rows("census067-3")
        for count, change, percent in rows:
            self.assertEqual(round(100 * change / count, 1), percent)
        for values in zip(*(row[:2] for row in rows), strict=True):
            for i in (0, 3, 6):
                self.assertEqual(values[i], values[i + 1] + values[i + 2])
            for i in range(3):
                self.assertEqual(values[i], values[i + 3] + values[i + 6])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    CensusTests.prior_root = args.prior
    if args.sources:
        CensusTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
