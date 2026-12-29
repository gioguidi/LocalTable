"""Offline checks for bank collection 42. Only --download requests PDFs."""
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

GROUP = "banks42-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "f7a1d8266789bcb042ce891ac3f8d9c1b403db0b7ca4e1e329bdf1c4b6c38992",
            "order.txt": "6edd6c47cd2b9b53c4907e85ab856cc37a579eb041ce75bb2f68d0c90b64d574",
            "banks-test.json": "86fca7ab6f646e4660f8996060db82b71e0e98b0a32aac2d9bfaaded1130148c",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=42)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()], [0, 1, 2, 3])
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
        expected = {
            "ric1964-assets": ["962,825,750.72"],
            "ric1964-earnings": ["90,899,833.80", "75,645,680.58", "95,994.62",
                                 "76,322,891.18", "12,281,791.59"],
        }
        self.assertEqual(absent, expected.get(name, []), name)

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
        self.assertEqual((counts["images"], counts["amounts"], counts["negatives"]), (8, 114, 0))
        periods = {
            "min1958": ["1957", "1958"], "ric1964": ["1964", "1963"],
            "ny1956": ["1956", "1955"], "bos1951": ["1950", "1949"],
        }
        untitled = {"min1958-earnings", "ric1964-assets", "bos1951-assets"}
        for name, spec in self.data["tables"].items():
            rows, stop = spec["cells"], spec["headerRows"]
            sections = [i for i in range(stop, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections, name)
            self.assertIn(len(rows) - stop - len(sections), range(3, 10))
            self.assertEqual(spec["titleIncluded"], name not in untitled)
            self.assertEqual(spec["titleIncluded"], bool(spec["headerSpans"]))
            self.assertEqual(spec["yearRow"], stop - 1)
            self.assertTrue(all(len(row) == 3 for row in rows))
            for row in rows[stop:]:
                if any(row[1:]):
                    self.assertTrue(all(amount(c) and not amount(c)[1] for c in row[1:]), name)
            key = name.split("-")[0]
            self.assertEqual([h[-4:] for h in rows[spec["yearRow"]][1:]], periods[key])
            if key == "ny1956":
                r, c = spec["unitCell"]
                self.assertIn("(In thousands of dollars)", rows[r][c])
            else:
                self.assertIsNone(spec["unitCell"])
            for span in spec["headerSpans"]:
                i = int(span[1]) - 1
                self.assertEqual(span, f"A{i + 1}:C{i + 1}")
                self.assertIn(i, range(stop))
                self.assertTrue(rows[i][0])
                self.assertEqual(rows[i][1:], ["", ""])

    def test_subtotals(self):
        # Half-open ranges refer to the rows containing amounts, ignoring headings.
        subtotals = {
            "min1958-assets": [(0, 2, 2)],
            "min1958-earnings": [(0, 4, 4)],
            "ric1964-assets": [(0, 2, 2)],
            "ric1964-earnings": [(0, 4, 4), (5, 8, 8)],
            "ny1956-assets": [(0, 4, 4), (5, 8, 8)],
            "ny1956-earnings": [(1, 3, 0), (3, 5, 5)],
            "bos1951-assets": [(0, 2, 2), (2, 4, 4), (5, 7, 7)],
            "bos1951-earnings": [(0, 5, 5), (6, 8, 5)],
        }
        self.assertEqual(subtotals.keys(), self.cases.keys())
        zeros = []
        for name, checks in subtotals.items():
            case = self.cases[name]
            values = [[amount(c)[0] for c in row[1:]]
                      for row in case["cells"][case["headerRows"]:] if any(row[1:])]
            zeros.extend(name for row in values for cell in row if cell == 0)
            for column in zip(*values, strict=True):
                for start, end, result in checks:
                    self.assertEqual(sum(column[start:end]), column[result], name)
        self.assertCountEqual(zeros, ["ny1956-earnings", "bos1951-earnings"])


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
