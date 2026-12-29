"""Check the bank references offline, with optional audits of the original scans."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from banks34.verify_sources import BASE, check_file, check_page, fetch
from independent import amount, evaluate

GROUP = "banks40-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "c6cbec92121620aea4901aacfde9b546456b01cd79d73c50c414ca2aa238bb4c",
            "order.txt": "b5b8bb62949635509cbaba44fb9d0705ae594f42a29e4e651a418592a555f6d2",
            "banks-test.json": "abd9622f2b9f135fc4ec3c58e02165a765c9621df9f52e20b1a3da03bc6c8346",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=40)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def check_native_media(self, pdf, spec):
        # The Dallas PDF trims the visible page using a narrower CropBox.
        # pdfimages extracts the complete MediaBox, including the margins.
        page = str(spec["page"])
        args = ["-f", page, "-l", page]
        info = subprocess.check_output(["pdfinfo", "-box", *args, pdf], text=True, timeout=60)
        box = next(line for line in info.splitlines() if "MediaBox:" in line)
        x, y, right, top = map(float, box.split()[-4:])
        raw = subprocess.check_output(["pdfimages", "-list", *args, pdf], text=True, timeout=60)
        image, = raw.splitlines()[2:]
        fields = image.split()
        self.assertEqual(fields[:3], [page, "0", "image"])
        self.assertEqual(list(map(int, fields[3:5])), spec["native"])
        self.assertEqual(list(map(int, fields[12:14])), spec["ppi"])
        for pixels, ppi, points in zip(spec["native"], spec["ppi"], (right - x, top - y), strict=True):
            self.assertAlmostEqual(72 * pixels / ppi / points, 1, delta=0.01)

    def check_search_text(self, pdf, name, spec):
        # A coarse cross-check. The archive text cannot verify coordinates or signs.
        page = str(spec["page"])
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60,
        )
        digits = re.sub(r"[^0-9]", "", text)
        for row in spec["cells"][spec["headerRows"]:]:
            for cell in row[1:]:
                # Two Dallas figures are corrupted in the search layer.
                if name == "dal1950-assets" and cell == "11,513,022.86":
                    self.assertIn("1l,513,022.86", text)
                elif name == "dal1950-assets" and cell == "0":
                    self.assertRegex(text, r"Discounts and advances[^\n]*\bo\b")
                elif amount(cell):
                    self.assertIn(re.sub(r"[^0-9]", "", cell), digits, name)

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        previous = (HERE.parent / "banks39" / "order.txt").read_text().splitlines()
        self.assertEqual(order, previous[-6:])
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()], [1, 2, 3, 5])
        self.assertEqual(len({r["issuer"] for r in reports.values()}), 4)
        for key, report in reports.items():
            name, city, path = order[report["index"]].split()
            self.assertEqual((key, report["url"], report["archiveYear"]), (name, BASE + path, int(key[-4:])))
            self.assertEqual(report["issuer"], "Federal Reserve Bank of " + city.replace("_", " "))
            if not self.sources:
                continue
            pdf = self.sources / f"{key}.pdf"
            if self.download and not pdf.exists():
                fetch(pdf, report)
            check_file(pdf, report)
            inspect_page = self.check_native_media if key == "dal1950" else check_page
            for name, spec in self.data["tables"].items():
                if name.startswith(key + "-"):
                    inspect_page(pdf, spec)
                    self.check_search_text(pdf, name, spec)

    def test_pages(self):
        pages = set()
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            pages.add((key, spec["page"]))
            x, y, w, h = spec["crop"]
            self.assertGreaterEqual(min(x, y), 0)
            self.assertGreater(min(w, h, spec["page"]), 0)
            self.assertLessEqual(x + w, spec["native"][0])
            self.assertLessEqual(y + h, spec["native"][1])
            self.assertNotIn("dpi", spec)
        self.assertEqual(Counter(key for key, _ in pages), {key: 2 for key in self.data["reports"]})

    def figures(self, name):
        case = self.cases[name]
        return [[value[0] for c in row[1:] if (value := amount(c)) is not None]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_coverage(self):
        self.assertEqual(len(self.cases), 8)
        counts = sum((evaluate(case, {}) for case in self.cases.values()), Counter())
        self.assertEqual((counts["amounts"], counts["negatives"]), (161, 11))
        for name in self.cases:
            self.assertIn(len(self.figures(name)), range(3, 10))
        self.assertEqual(self.cases["stl1964-assets"]["cells"][1][0], "(Thousands of dollars)")
        self.assertEqual(self.cases["stl1964-district"]["cells"][3][1:], ["1964", "Change 1963-1964"] * 5)
        self.assertEqual(self.cases["dal1950-assets"]["cells"][3][1:], ["1950", "1949"])
        self.assertEqual(self.cases["kc1949-operations"]["cells"][3][1:], ["1949", "1948"])
        self.assertEqual(self.cases["atl1928-earnings"]["cells"][2][1], "$1,693.984.79")

    def test_heading_annotations(self):
        for name, spec in self.data["tables"].items():
            rows, stop = spec["cells"], spec["headerRows"]
            sections = [i for i in range(stop, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections, name)
            if spec["yearRow"] is not None:
                self.assertLess(spec["yearRow"], stop)
                for heading in rows[spec["yearRow"]][1:]:
                    self.assertRegex(heading, r"19[0-9]{2}", name)
            for cell in (spec["periodCell"], spec["unitCell"]):
                if cell is not None:
                    r, c = cell
                    self.assertLess(r, stop)
                    self.assertTrue(rows[r][c], name)
            covered = set()
            for span in spec["headerSpans"]:
                left, right = span.split(":")
                r = int(left[1:]) - 1
                self.assertEqual(int(right[1:]), r + 1)
                self.assertIn(r, range(stop))
                start, end = ord(left[0]) - 65, ord(right[0]) - 65
                self.assertTrue(0 <= start < end < len(rows[r]))
                self.assertTrue(rows[r][start], name)
                self.assertFalse(any(rows[r][start + 1:end + 1]), name)
                for column in range(start, end + 1):
                    self.assertNotIn((r, column), covered)
                    covered.add((r, column))

    def test_subtotals(self):
        for name, end in (("dal1950-assets", 2), ("dal1950-earnings", 3),
                          ("stl1964-assets", 7), ("kc1949-earnings", 5)):
            for col in zip(*self.figures(name), strict=True):
                self.assertEqual(sum(col[:end]), col[end], name)
                if name == "dal1950-earnings":
                    self.assertEqual(col[4] - col[5], col[6])
        # Atlanta's reserve subtotals move from the inner to the outer column.
        reserves = [v for v, in self.figures("atl1928-assets")]
        for i, j in ((0, 2), (2, 5), (5, 7)):
            self.assertEqual(sum(reserves[i:j]), reserves[j])
        # Exclude the mispunctuated opening value from the numeric check.
        distribution = [v for v, in self.figures("atl1928-earnings")[1:]]
        self.assertEqual(sum(distribution[:3]), distribution[3])

    def test_district_totals(self):
        rows = self.figures("stl1964-district")
        for col in zip(*rows, strict=True):
            self.assertEqual(sum(col[:-1]), col[-1])
        for row in rows:
            self.assertEqual(sum(row[:8:2]), row[8])
            self.assertEqual(sum(row[1:8:2]), row[9])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    parser.add_argument("--download", action="store_true")
    args, remainder = parser.parse_known_args()
    if args.download:
        if not args.sources:
            parser.error("--download requires --sources")
        args.sources.mkdir(parents=True, exist_ok=True)
    BankScanTests.prior = args.prior
    BankScanTests.sources = args.sources
    BankScanTests.download = args.download
    unittest.main(argv=[sys.argv[0], *remainder])
