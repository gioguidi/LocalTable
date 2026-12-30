"""Audit bank collection 47. Only --download requests PDFs."""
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

GROUP = "banks47-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for path, expected in {
            "selection.md": "c7cd28e9767a57951bad739b2bc765c4f2d8cbbcf07c9c11702ce7448db633da",
            "order.txt": "06bba084a1009590f29e3e4be842c3b3546d3e44bbe460e3a05985f65ee76252",
            "banks-test.json": "51a8f0ce543f98db877c6e5dd3384f2ac365b3d19c47f951b798f5b72a2e38c5",
        }.items():
            if digest(HERE / path) != expected:
                raise ValueError(f"Changed input {path}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=47)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def test_comparative_columns(self):
        # Exclude reused district/years and check for repeated figures independently.
        for collection in range(34, 47):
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
        self.assertEqual([r["index"] for r in reports.values()], [0, 1, 4, 5])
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
                if key == "dal1955":
                    self.check_media_box(pdf, spec)
                else:
                    check_page(pdf, spec)
                self.check_search_text(case, spec, pdf)

    def check_media_box(self, pdf, spec):
        # Dallas trims its visible page. The full raster covers the MediaBox.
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
            # Allow half a source pixel and the hundredth of a point printed by pdfinfo.
            self.assertAlmostEqual(72 * pixels / ppi, points, delta=36 / ppi + 0.01)

    def check_search_text(self, name, spec, pdf):
        page = str(spec["page"])
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60,
        )
        digits = re.sub(r"[^0-9]", "", text)
        absent = [c for row in spec["cells"][spec["headerRows"]:] for c in row[1:]
                  if re.sub(r"[^0-9]", "", c) not in digits]
        expected = {"ny1966-assets": ["16,507"], "atl1968-assets": ["$552,397,188"]}
        self.assertEqual(absent, expected.get(name, []), name)

    def test_grid(self):
        reports = list(self.data["reports"])
        self.assertEqual(len(self.cases), 8)
        counts = [evaluate(c, {}) for c in self.cases.values()]
        self.assertEqual(sum(c["amounts"] for c in counts), 130)
        self.assertEqual(sum(c["negatives"] for c in counts), 1)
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
            # New York prints units with the title. Dallas titles lie outside the grid.
            exceptions = {"ny1966-earnings": True, "dal1955-earnings": False}
            self.assertEqual(spec["titleIncluded"], exceptions.get(name, block == titled))
            if report == "ny1966":
                r, c = spec["unitCell"]
                self.assertIn("(In thousands of dollars)", rows[r][c])
            else:
                self.assertIsNone(spec["unitCell"])
            if name == "ny1966-earnings":
                r, c = spec["periodCell"]
                self.assertIn("1966 AND 1965", rows[r][c])
            else:
                self.assertIsNone(spec["periodCell"])
            self.assertEqual(spec["headerSpans"], [f"A{i}:C{i}" for i in range(1, start)])
            self.assertEqual(spec["yearRow"], start - 1)
            year = self.data["reports"][report]["archiveYear"]
            self.assertEqual([h[-4:] for h in rows[start - 1][1:]], [str(year), str(year - 1)])
            sections = [i for i in range(start, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections)
            self.assertIn(len(rows) - start - len(sections), range(5, 12))
            zeros += sum(row[1:].count("0") for row in rows[start:])
        self.assertEqual(zeros, 11)

    def test_subtotals(self):
        # Each result row is followed by signed terms. Count amount rows from zero.
        checks = {
            "ny1966-assets": [(4, 0, 1, 2, 3), (9, 5, 6, 7, 8)],
            "ny1966-earnings": [(2, 0, -1), (6, 4, 5), (7, 3, -6), (8, 2, 7)],
            "atl1968-assets": [(4, 0, 1, 2, 3), (7, 5, 6)],
            "atl1968-earnings": [(2, 0, -1), (5, 3, 4), (7, 5, -6), (8, 2, 7)],
            "sf1957-assets": [(2, 0, 1), (7, 5, 6)],
            "sf1957-earnings": [(5, 0, 1, 2, 3, 4), (8, 6, -7)],
            "dal1955-assets": [(2, 0, 1)],
            "dal1955-earnings": [(4, 0, 1, 2, 3)],
        }
        self.assertEqual(checks.keys(), self.cases.keys())
        self.assertEqual(2 * sum(map(len, checks.values())), 36)
        for name, case in self.cases.items():
            values = [r[1:] for r in case["cells"][case["headerRows"]:] if any(r[1:])]
            for col, column in enumerate(zip(*values, strict=True)):
                numbers = [amount(cell)[0] for cell in column]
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
