"""Check the frozen Census scans, references, and printed arithmetic offline."""
import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, digest, references
from check_scans import check_lock, check_distinct, check_prior_inputs
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class CensusTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS["history34-test"].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_disjoint_inputs(self):
        for filename, expected in {
            "selection.txt": "9dfbdad7df09d1a0af173913a2bd1d1fb6cfe5d339dfcadd08059b9891c33faf",
            "history-test.json": "70106d70659aecd93a51c26fde068629fb2fbb4d64ffc4716744c74d482032b5",
        }.items():
            self.assertEqual(digest(HERE / filename), expected, filename)
        check_lock(self, self.data, self.cases)
        check_distinct(self, self.data, "history34-test")
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root)

    def test_selected_reports_and_pages(self):
        reports = self.data["reports"]
        for key, report in reports.items():
            issue = key.removeprefix("census")
            path = ("library/publications/1952/demographics/p60-09.pdf" if issue == "009"
                    else f"prod2/popscan/p60-{issue}.pdf")
            self.assertEqual(report["url"], "https://www2.census.gov/" + path)
            self.assertEqual(report["issuer"], "U.S. Census Bureau")
            if self.sources:
                self.assertEqual(digest(self.sources / (key + ".pdf")), report["sha256"])

        pages, resolutions = set(), Counter()
        for line in (HERE / "selection.txt").read_text().splitlines():
            issue, page, suffix, *bounds = line.split()
            key = "census" + issue.zfill(3)
            pages.add((key, int(page)))
            spec = self.data["tables"][key + "-" + suffix]
            self.assertEqual((spec["page"], spec["dpi"]), (int(page), 192))
            x, y, right, bottom = (3 * int(v) for v in bounds)
            self.assertEqual(spec["crop"], [x, y, right - x, bottom - y])
            self.assertGreater(min(spec["crop"]), 0)
            width, height, xppi, yppi = spec["scan"]
            self.assertLessEqual(right * xppi, width * spec["dpi"])
            self.assertLessEqual(bottom * yppi, height * spec["dpi"])
            resolutions[xppi, yppi] += 1
            if self.sources:
                self.check_source(self.sources / (key + ".pdf"), page, spec["scan"])
        self.assertEqual(len(pages), 28)
        counts = Counter(key for key, _ in pages)
        self.assertEqual(set(counts), set(reports))
        self.assertEqual(Counter(counts.values()), {1: 10, 2: 9})
        self.assertEqual(resolutions, {(200, 200): 8, (300, 300): 19, (301, 300): 1})

    def check_source(self, pdf, page, scan):
        # A searchable layer is allowed. Check for one full-page raster.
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
        self.assertEqual(marks, {"": 50, "(X)": 4, "...": 2, "-": 2})
        self.assertEqual(widths, {1: 4, 2: 3, 3: 8, 4: 7, 6: 6})
        self.assertEqual(sum(len(self.rows(name)) for name in self.cases), 286)
        self.assertEqual((stats["labels"], stats["dollars"]), (299, 55))
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (28, 979, 23))

    def rows(self, name):
        case = self.cases[name]
        return [[value[0] if (value := amount(v)) else None for v in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_totals_and_displayed_rounding(self):
        for name in ("census009-a", "census048-a", "census051-a", "census057-a"):
            for total, *parts in zip(*self.rows(name), strict=True):
                self.assertEqual(total, sum(parts), name)
        for total, inside, outside, _ in self.rows("census048-a"):
            self.assertEqual(total, inside + outside)
        for total, families, others, base, nonfarm, young, middle, old, farm in zip(
                *self.rows("census012-b"), strict=True):
            self.assertEqual(total, families + others)
            self.assertEqual(base, nonfarm + farm)
            self.assertAlmostEqual(nonfarm, young + middle + old, delta=Decimal("0.1"))
        for name, rows in {
            "census007-v": self.rows("census007-v"),
            "census009-d": [row[:2] for row in self.rows("census009-d")[:-1]],
            "census045-a": self.rows("census045-a")[1:],
            "census048-d": self.rows("census048-d")[1:-1],
        }.items():
            for base, *parts in zip(*rows, strict=True):
                self.assertAlmostEqual(base, sum(parts), delta=Decimal("0.2"), msg=name)
        for total, full, a, b, c, part in self.rows("census030-d"):
            self.assertAlmostEqual(total, full + part, delta=1)
            self.assertAlmostEqual(full, a + b + c, delta=1)

        # Both discrepancies are present on the printed page.
        (total, base), *parts = self.rows("census072-a")
        self.assertEqual(total - sum(n for n, _ in parts), 1000)
        self.assertEqual(base - sum(p for _, p in parts), Decimal("0.1"))
        for n, p in parts:
            self.assertAlmostEqual(100 * n / total, p, delta=Decimal("0.05"))

    def test_signed_changes_and_ratios(self):
        for before, after, change in self.rows("census015-b"):
            self.assertEqual(round(100 * (after - before) / before), change)
        for after, before, diff, change, _, _ in self.rows("census054-a"):
            if after == before:
                self.assertEqual((diff, change), (None, None))  # Two printed dashes.
            else:
                self.assertEqual(after - before, diff)
                self.assertEqual(round(100 * diff / before, 1), change)
        for _, denominator, numerator, ratio in self.rows("census051-d"):
            self.assertEqual(round(numerator / denominator, 2), ratio)
        sample = self.rows("census003-sampling")
        self.assertEqual(sample, sample[::-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    CensusTests.prior_root = args.prior
    if args.sources:
        CensusTests.sources = args.sources.resolve()
    unittest.main(argv=[sys.argv[0], *remainder])
