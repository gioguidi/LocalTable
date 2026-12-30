"""Audit bank collection 46. Only --download requests PDFs."""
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

GROUP = "banks46-test"


class BankScanTests(unittest.TestCase):
    prior = sources = None
    download = False

    @classmethod
    def setUpClass(cls):
        for path, expected in {
            "selection.md": "bce86d4d9be7e157b48656bfe52a5e3c22c6199a241265e90f05e90500b457a2",
            "order.txt": "512774681723b640330f7f44316ffc9832ab127d33eb5963228eb37fd32100fa",
            "banks-test.json": "36c29569732b3ffaf72e433884474f1916b3386f1820ff0f4d6a92769f28ef42",
        }.items():
            if digest(HERE / path) != expected:
                raise ValueError(f"Changed input {path}")
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_lock_and_overlap(self):
        check_lock(self, self.data, self.cases)
        if self.prior:
            check_prior_inputs(self, self.data, self.cases, self.prior, collection=46)

    def test_other_manifests(self):
        check_distinct(self, self.data, GROUP)

    def test_comparative_columns(self):
        # Exclude reused district/years and check for repeated figures independently.
        for collection in range(34, 46):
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
        self.assertEqual([r["index"] for r in reports.values()], list(range(4)))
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
                if key == "dal1953":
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
            self.assertAlmostEqual(72 * pixels / ppi, points, delta=0.01)

    def check_search_text(self, name, spec, pdf):
        page = str(spec["page"])
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", page, "-l", page, pdf, "-"], text=True, timeout=60,
        )
        digits = re.sub(r"[^0-9]", "", text)
        absent = [c for row in spec["cells"][spec["headerRows"]:] for c in row[1:]
                  if re.sub(r"[^0-9]", "", c) not in digits]
        damaged = ["112.21", "885.30", "15,074.47", "17,640.53"]
        self.assertEqual(absent, damaged if name == "ric1938-earnings" else [], name)

    def test_grid(self):
        reports = list(self.data["reports"])
        self.assertEqual(len(self.cases), 8)
        self.assertEqual(sum(evaluate(c, {})["amounts"] for c in self.cases.values()), 120)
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
            self.assertEqual(spec["titleIncluded"], block == titled)
            self.assertEqual(spec["headerSpans"], [f"A{i}:C{i}" for i in range(1, start)])
            self.assertEqual(spec["yearRow"], start - 1)
            year = self.data["reports"][report]["archiveYear"]
            self.assertEqual([h[-4:] for h in rows[start - 1][1:]], [str(year), str(year - 1)])
            sections = [i for i in range(start, len(rows)) if not any(rows[i][1:])]
            self.assertEqual(spec["sectionRows"], sections)
            self.assertIn(len(rows) - start - len(sections), range(5, 10))
            zeros += sum(row[1:].count("0") for row in rows[start:])
        self.assertEqual(zeros, 8)

    def test_subtotals(self):
        # Each result row is followed by signed terms. Count amount rows from zero.
        income = [(5, 0, 1, 2, 3, 4), (8, 6, -7)]
        checks = {
            "ric1938-assets": [(3, 0, 1, 2), (6, 4, 5)],
            "ric1938-earnings": [(6, 0, 1, 2, 3, 4, 5)],
            "kc1951-assets": [(7, 3, 4, 5, 6), (8, 2, 7)],
            "kc1951-earnings": [(4, 0, 1, 2, 3)],
            "dal1953-assets": [(2, 0, 1)],
            "dal1953-earnings": income,
            "sf1955-assets": [(2, 0, 1), (7, 5, 6)],
            "sf1955-earnings": income,
        }
        self.assertEqual(checks.keys(), self.cases.keys())
        self.assertEqual(2 * sum(map(len, checks.values())), 26)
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
