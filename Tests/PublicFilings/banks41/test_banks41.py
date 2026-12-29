"""Offline checks for bank collection 41. Only --download requests PDFs."""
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

GROUP = "banks41-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "496995257a379c4c431b456cc62506a4ce3599b05a673d24b81ad4bef259eae1",
            "order.txt": "2f5b9049981b739d965845873b5d86294f0fff17d3f3dc89aa6b7f848a99792d",
            "banks-test.json": "e8e9b93485a217a827a63b3210af7a96f3b3e793c1a8c27a12c5cc486e7463ff",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=41)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()], [0, 1, 2, 4])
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
            for block in ("assets", "earnings"):
                case = f"{key}-{block}"
                spec = self.data["tables"][case]
                check_page(pdf, spec)
                self.check_search_text(case, spec, pdf)

    def check_search_text(self, name, spec, pdf):
        # The archive's search text contains errors. Record disagreements
        # rather than changing the manually verified figures to match.
        page = str(spec["page"])
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60,
        )
        digits = re.sub(r"[^0-9]", "", text)
        absent = [c for row in spec["cells"][spec["headerRows"]:] for c in row[1:]
                  if c and re.sub(r"[^0-9]", "", c) not in digits]
        expected = ["215,762,550.00", "4,529,086.43", "6,459,166.90", "11,398,038.00", "$305,509,927.81"]
        self.assertEqual(absent, expected if name == "sf1930-assets" else [], name)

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

    def test_coverage_and_context(self):
        counts = sum((evaluate(case, {}) for case in self.cases.values()), Counter())
        self.assertEqual((counts["images"], counts["amounts"], counts["negatives"]), (8, 88, 0))
        for name, spec in self.data["tables"].items():
            rows, stop = spec["cells"], spec["headerRows"]
            sections = [i for i in range(stop, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections, name)
            self.assertIn(len(rows) - stop - len(sections), range(3, 10))
            if name.startswith("bos"):
                self.assertIn("1944", rows[0][0])
                self.assertEqual(spec["periodCell"], [0, 0])
                self.assertIsNone(spec["yearRow"])
            else:
                year = int(name.split("-")[0][-4:])
                self.assertEqual([h[-4:] for h in rows[spec["yearRow"]][1:]], [str(year), str(year - 1)])
            for span in spec["headerSpans"]:
                i = int(span[1]) - 1
                self.assertEqual(span, f"A{i + 1}:C{i + 1}")
                self.assertIn(i, range(stop))
                self.assertTrue(rows[i][0])
                self.assertEqual(rows[i][1:], ["", ""])

    def figures(self, name):
        case = self.cases[name]
        return [[amount(c)[0] if c else None for c in row[1:]]
                for row in case["cells"][case["headerRows"]:] if any(row[1:])]

    def test_subtotals(self):
        for name, end in (("ric1941-assets", 3), ("ric1941-earnings", 5),
                          ("ny1933-assets", 5), ("ny1933-earnings", 4),
                          ("sf1930-assets", 5), ("sf1930-earnings", 4)):
            for col in zip(*self.figures(name), strict=True):
                self.assertEqual(sum(col[:end]), col[end], name)
        bills = self.figures("ric1941-assets")[4:7]
        self.assertEqual([row[0] for row in bills], [None] * 3)
        self.assertEqual(bills[0][1] + bills[1][1], bills[2][1])
        # Each Boston line contains one amount, alternating between inner and outer columns.
        assets, earnings = ([v for row in self.figures(f"bos1944-{block}") for v in row if v is not None]
                            for block in ("assets", "earnings"))
        self.assertEqual(sum(assets[:4]), assets[4])
        self.assertEqual(sum(assets[5:7]), assets[7])
        self.assertEqual(sum(earnings[1:4]), earnings[4])
        self.assertEqual(earnings[0] - earnings[4], earnings[5])
        self.assertEqual(sum(earnings[6:8]), earnings[8])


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
