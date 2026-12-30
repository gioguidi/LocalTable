"""Audit bank collection 48. Only --download requests PDFs."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from banks34.verify_sources import BASE, check_file, check_page, fetch
from independent import amount, evaluate

GROUP = "banks48-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for path, expected in {
            "selection.md": "a6d01725664a58283b5f553d5cb363c17d367748696a15b8daa54107af303a9d",
            "order.txt": "e7ade06a4bda78bf491eebada5a2b9271cbedcedde861a792df822e8c251ff30",
            "banks-test.json": "e549d6ddf50d8e028e4895f896fdc36435a7fe4bebc03d9472ffc90cb3715d5b",
        }.items():
            if digest(HERE / path) != expected:
                raise ValueError(f"Changed input {path}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=48)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def test_comparative_columns(self):
        # Exclude reused district/years and check for repeated figures independently.
        for collection in range(34, 48):
            prior = json.loads(MANIFESTS[f"banks{collection}-test"].read_text())
            for name, old in prior["tables"].items():
                report = name.split("-")[0]
                header = str(old["cells"][:old["headerRows"]])
                years = set(re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", header)) | {report[-4:]}
                for key, case in self.cases.items():
                    if key.split("-")[0][:-4] != report[:-4]:
                        continue
                    columns = case["cells"][case["headerRows"] - 1][1:]
                    self.assertTrue(years.isdisjoint(h[-4:] for h in columns), (key, name))
                    shared = set(signature(old)[0]) & set(signature(case)[0])
                    self.assertLess(len(shared), 3, (key, name))

    def test_reports(self):
        order = (HERE / "order.txt").read_text().splitlines()
        reports = self.data["reports"]
        self.assertEqual(len({r["issuer"] for r in reports.values()}), 4)
        self.assertEqual([r["index"] for r in reports.values()], [1, 2, 3, 4])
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
        page = str(spec["page"])
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60,
        )
        digits = re.sub(r"[^0-9]", "", text)
        absent = [c for row in spec["cells"][spec["headerRows"]:] for c in row[1:]
                  if re.sub(r"[^0-9]", "", c) not in digits]
        expected = {
            "ric1956-earnings": ["25.89"],
            "ny1968-earnings": ["512,396"],
            "atl1970-assets": ["$493,554,055", "$3,226,981,000"],
        }
        self.assertEqual(absent, expected.get(name, []), name)

    def test_grid(self):
        reports = list(self.data["reports"])
        self.assertEqual(len(self.cases), 8)
        counts = [evaluate(c, {}) for c in self.cases.values()]
        self.assertEqual(sum(c["amounts"] for c in counts), 143)
        self.assertEqual(sum(c["negatives"] for c in counts), 0)
        self.assertEqual(len({(c["source"], c["page"]) for c in self.cases.values()}), 8)
        zeros = 0
        for name, spec in self.data["tables"].items():
            report, block = name.split("-")
            x, y, w, h = spec["crop"]
            self.assertGreaterEqual(min(x, y), 0)
            self.assertGreater(min(w, h, spec["page"]), 0)
            self.assertLessEqual(x + w, spec["native"][0])
            self.assertLessEqual(y + h, spec["native"][1])
            self.assertNotIn("dpi", spec)
            rows, start = spec["cells"], spec["headerRows"]
            self.assertTrue(all(len(r) == 3 for r in rows))
            titled = "assets" if reports.index(report) % 2 == 0 else "earnings"
            # New York prints units with the title.
            exceptions = {"ny1968-assets": True}
            self.assertEqual(spec["titleIncluded"], exceptions.get(name, block == titled))
            if report == "ny1968":
                r, c = spec["unitCell"]
                self.assertIn("(In thousands of dollars)", rows[r][c])
            else:
                self.assertIsNone(spec["unitCell"])
            if name == "ny1968-earnings":
                r, c = spec["periodCell"]
                self.assertIn("1968 AND 1967", rows[r][c])
            else:
                self.assertIsNone(spec["periodCell"])
            self.assertEqual(spec["headerSpans"], [f"A{i}:C{i}" for i in range(1, start)])
            self.assertEqual(spec["yearRow"], start - 1)
            year = self.data["reports"][report]["archiveYear"]
            self.assertEqual([h[-4:] for h in rows[start - 1][1:]], [str(year), str(year - 1)])
            sections = [i for i in range(start, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections)
            self.assertIn(len(rows) - start - len(sections), range(5, 12))
            zeros += sum(c in {"0", "$0"} for row in rows[start:] for c in row[1:])
        self.assertEqual(zeros, 5)

    def test_subtotals(self):
        # Each result row is followed by signed terms. Count amount rows from zero.
        checks = {
            "ric1956-assets": [(2, 0, 1), (10, 6, 7, 8, 9)],
            "ric1956-earnings": [(4, 0, 1, 2, 3), (8, 5, 6, 7), (9, 4, -8)],
            "sf1959-assets": [(2, 0, 1), (7, 5, 6)],
            "sf1959-earnings": [(3, 0, 1, 2), (6, 4, -5)],
            "atl1970-assets": [(4, 0, 1, 2, 3), (7, 5, 6)],
            "atl1970-earnings": [(2, 0, -1), (5, 3, 4), (7, 5, -6), (8, 2, 7)],
            "ny1968-assets": [(4, 0, 1, 2, 3), (9, 5, 6, 7, 8)],
            "ny1968-earnings": [(2, 0, -1), (5, 3, 4), (7, 5, -6), (8, 2, 7)],
        }
        self.assertEqual(checks.keys(), self.cases.keys())
        self.assertEqual(2 * sum(map(len, checks.values())), 42)
        for name, case in self.cases.items():
            values = [r[1:] for r in case["cells"][case["headerRows"]:] if any(r[1:])]
            for col, column in enumerate(zip(*values, strict=True)):
                # New York prints a dash in the 1968 redemption row. Only the sum treats it as zero.
                numbers = [0 if cell == "—" else amount(cell)[0] for cell in column]
                for result, *terms in checks[name]:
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
