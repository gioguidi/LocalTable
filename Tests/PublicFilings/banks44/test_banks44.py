"""Offline checks for bank collection 44. Only --download requests PDFs."""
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
from check_scans import check_distinct, check_lock, check_prior_inputs
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from banks34.verify_sources import BASE, check_file, check_page, fetch
from independent import amount, evaluate

GROUP = "banks44-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for name, expected in {
            "selection.md": "115b43f908957e94fbeded0d8977cc1caa6d6eaae9e19b2955ec48b4453983fb",
            "order.txt": "ce540cee63add7dbaaf75fc2e1fc5fea510fc90bac69502c1651ea9a71b91310",
            "banks-test.json": "30f6a74ed7b9530fabeb3741e48516a9d0dba9c83e34482c7c94143526eebc2b",
        }.items():
            if digest(HERE / name) != expected:
                raise ValueError(f"Changed input {name}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=44)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def test_repeated_comparatives(self):
        # A new report may reuse a comparative column from an earlier edition.
        # Flag three or more matching nonzero values in the same district.
        def figures(case):
            return {v[0] for row in case["cells"][case["headerRows"]:]
                    for cell in row[1:] if (v := amount(cell)) and v[0]}

        previous = {}
        for collection in range(34, 44):
            old = json.loads(MANIFESTS[f"banks{collection}-test"].read_text())
            previous.update({name: figures(case) for name, case in old["tables"].items()})
        repeats = set()
        subset_amounts = 0
        for key in self.data["reports"]:
            cases = [self.cases[f"{key}-{block}"] for block in ("assets", "earnings")]
            for case in cases:
                values = figures(case)
                for name, earlier in previous.items():
                    report = name.split("-")[0]
                    if report[:-4] == key[:-4] and len(earlier & values) >= 3:
                        repeats.add((key, report))
            if not any(k == key for k, _ in repeats):
                subset_amounts += sum(evaluate(case, {})["amounts"] for case in cases)
        self.assertEqual(repeats, {("min1953", "min1952"), ("atl1959", "atl1960"),
                                   ("min1957", "min1958"), ("ny1955", "ny1956"), ("kc1939", "kc1938")})
        self.assertEqual(subset_amounts, 325)

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        reports = self.data["reports"]
        self.assertEqual([r["index"] for r in reports.values()],
                         [0, 3, 5, 6, 13, 14, 15, 18, 19, 20, 23, 24, 26, 27, 35])
        self.assertEqual(len({r["issuer"] for r in reports.values()}), 7)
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
                if key == "dal1957":
                    self.check_native_media(pdf, spec)
                else:
                    check_page(pdf, spec)
                self.check_search_text(case, spec, pdf)

    def check_native_media(self, pdf, spec):
        # The Dallas PDF trims the visible page using a narrower CropBox.
        # pdfimages extracts the complete MediaBox, including the margins.
        page = str(spec["page"])
        args = ["-f", page, "-l", page]
        info = subprocess.check_output(["pdfinfo", "-box", *args, pdf], text=True, timeout=60)
        box = next(line for line in info.splitlines() if "MediaBox:" in line)
        x, y, right, top = map(float, box.split()[-4:])
        raw = subprocess.check_output(["pdfimages", "-list", *args, pdf], text=True, timeout=60)
        image, *markers = raw.splitlines()[2:]
        for marker in markers:
            self.assertEqual(marker.split()[2:5], ["stencil", "1", "1"])
        fields = image.split()
        self.assertEqual(fields[:3], [page, "0", "image"])
        self.assertEqual(list(map(int, fields[3:5])), spec["native"])
        self.assertEqual(list(map(int, fields[12:14])), spec["ppi"])
        for pixels, ppi, points in zip(spec["native"], spec["ppi"], (right - x, top - y), strict=True):
            self.assertAlmostEqual(72 * pixels / ppi / points, 1, delta=0.01)

    def check_search_text(self, name, spec, pdf):
        # Preserve the printed figures when archive text disagrees.
        page = str(spec["page"])
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60,
        )
        digits = re.sub(r"[^0-9]", "", text)
        absent = [c for row in spec["cells"][spec["headerRows"]:] for c in row[1:]
                  if amount(c) and re.sub(r"[^0-9]", "", c) not in digits]
        expected = {
            "atl1959-assets": ["$5,570,500"],
            "atl1959-earnings": [
                "$38,173,496", "10,222,318", "9,274,911", "$28,898,585", "$9,766", "$8,448",
                "5,573,662", "—18,506", "1,289", "27,738", "$17,680", "416", "2,328",
                "$5,584,301", "$15,352", "$28,913,937",
            ],
            "min1957-earnings": ["$1,216,307", "15,971,951", "$4,561,573", "$4,174,681",
                                 "49,591", "$12,412,758"],
            "ric1948-earnings": ["19,697,068.62"],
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
        self.assertEqual((counts["images"], counts["amounts"], counts["negatives"]), (30, 497, 2))
        reports = list(self.data["reports"])
        exceptions = {"ny1944-assets": False, "dal1957-earnings": False, "ny1960-earnings": True}
        other = Counter()
        zeros = 0
        for name, spec in self.data["tables"].items():
            key, block = name.split("-")
            rows, stop = spec["cells"], spec["headerRows"]
            sections = [i for i in range(stop, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections, name)
            self.assertIn(len(rows) - stop - len(sections), range(5, 13))
            title = block == ("assets" if reports.index(key) % 2 == 0 else "earnings")
            self.assertEqual(spec["titleIncluded"], exceptions.get(name, title), name)
            self.assertEqual(spec["yearRow"], stop - 1)
            self.assertTrue(all(len(row) == 3 for row in rows))
            for row in rows[stop:]:
                if any(row[1:]):
                    zeros += row[1:].count("0")
                    other.update(cell for cell in row[1:] if not amount(cell))
            year = self.data["reports"][key]["archiveYear"]
            years = [str(year), str(year - 1)]
            if key == "kc1939":
                years.reverse()
            self.assertEqual([h[-4:] for h in rows[spec["yearRow"]][1:]], years, name)
            if key.startswith("ny"):
                r, c = spec["unitCell"]
                self.assertIn("(In thousands of dollars)", rows[r][c], name)
            else:
                self.assertIsNone(spec["unitCell"])
            if block == "earnings" and (key.startswith("ny") or key == "kc1939"):
                r, c = spec["periodCell"]
                self.assertEqual(re.findall(r"[0-9]{4}", rows[r][c]), years, name)
            else:
                self.assertIsNone(spec["periodCell"])
            self.assertEqual(spec["headerSpans"], [f"A{i}:C{i}" for i in range(1, stop)])
            for row in rows[:stop - 1]:
                self.assertTrue(row[0])
                self.assertEqual(row[1:], ["", ""])
        self.assertEqual(zeros, 16)
        self.assertEqual(other, {"—": 2, "$—": 1, "†": 2, "": 1, "14,819,880,76": 1})

    def test_subtotals(self):
        # Each tuple gives the result row followed by the rows to add.
        # Count only rows with figures, starting at zero. Negative indices subtract.
        earnings = [(4, 0, 1, 2, 3), (9, 5, 6, 7, 8), (10, 4, -9)]
        balances = [(4, 0, 1, 2, 3), (8, 5, 6, 7)]
        changes = [(2, 0, -1), (6, 3, 4, 5), (8, 6, -7), (9, 2, 8)]
        subtotals = {
            "ny1944-assets": [(3, 0, 1, 2), (10, 6, 7, 8, 9), (11, 4, 5, 10)],
            "ny1944-earnings": [(2, 0, -1), (5, 3, 4), (9, 6, 7, 8), (10, 2, 5, -9)],
            "min1953-assets": [(2, 0, 1)],
            "min1953-earnings": earnings,
            "sf1945-assets": [(2, 0, 1), (6, 4, 5)],
            "sf1945-earnings": [(5, 0, 1, 2, 3, 4)],
            "dal1957-assets": [(2, 0, 1)],
            "dal1957-earnings": [(4, 0, 1, 2, 3)],
            "atl1959-assets": [(4, 0, 1, 2, 3), (7, 5, 6)],
            "atl1959-earnings": changes,
            "min1957-assets": [(2, 0, 1)],
            "min1957-earnings": earnings,
            "kc1943-assets": [(3, 0, 1, 2), (7, 4, 5, 6)],
            "kc1943-earnings": [(5, 0, 1, 2, 3, 4), (9, 6, 7, 8), (10, 5, -9)],
            "dal1963-assets": [(2, 0, 1)],
            "dal1963-earnings": [(4, 0, 1, 2, 3)],
            "ric1948-assets": [(2, 0, 1)],
            "ric1948-earnings": [(5, 0, 1, 2, 3, 4), (9, 6, 7, 8), (10, 5, -9)],
            "ny1955-assets": balances,
            "ny1955-earnings": [(2, 0, -1), (5, 3, 4), (9, 6, 7, 8), (10, 5, -9), (11, 2, 10)],
            "min1947-assets": [(2, 0, 1)],
            "min1947-earnings": earnings,
            "sf1949-assets": [(2, 0, 1), (6, 4, 5)],
            "sf1949-earnings": [(4, 0, 1, 2, 3), (7, 5, -6)],
            "ny1960-assets": balances,
            "ny1960-earnings": changes,
            "atl1962-assets": [(4, 0, 1, 2, 3), (7, 5, 6)],
            "atl1962-earnings": [(2, 0, -1), (5, 3, 4), (7, 5, -6), (8, 2, 7)],
            "kc1939-assets": [(5, 0, 1, 2, 3, 4)],
            "kc1939-earnings": [(6, 0, 1, 2, 3, 4, 5)],
        }
        self.assertEqual(subtotals.keys(), self.cases.keys())
        self.assertEqual(2 * sum(map(len, subtotals.values())), 132)
        for name, checks in subtotals.items():
            case = self.cases[name]
            values = [row[1:] for row in case["cells"][case["headerRows"]:] if any(row[1:])]
            for col, column in enumerate(zip(*values, strict=True)):
                # For arithmetic only, reconcile at the printed scale. The reference
                # keeps dashes, standalone daggers, and the 1945 comma as text.
                numbers = [value[0] if (value := amount(cell)) else 0 for cell in column]
                if name == "sf1945-earnings" and col == 0:
                    self.assertEqual(column[1], "14,819,880,76")
                    numbers[1] = Decimal("14819880.76")
                if name == "atl1962-earnings" and col == 0:
                    # Net additions are printed unsigned even though deductions exceed additions.
                    self.assertEqual(column[7], "$982,894")
                    numbers[7] = -numbers[7]
                for result, *terms in checks:
                    with self.subTest(case=name, row=result, column=col):
                        total = sum(numbers[i] if i >= 0 else -numbers[-i] for i in terms)
                        self.assertEqual(total, numbers[result])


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
