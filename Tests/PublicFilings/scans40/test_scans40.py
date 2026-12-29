"""Audit the scan pilot offline. Add --sources and --prior for external files."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate
from scans27.verify_sources import verify_page

GROUP = "scans40-test"


class PaperScanTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        self.assertEqual(digest(HERE / "selection.md"),
                         "16d00a5b3ba945b680a7713d2eb9634fe7832e335832e127a4c2f003868f044e")
        self.assertEqual(digest(MANIFESTS[GROUP]),
                         "7be7bdc28177189e877a30edff46252703a09c2654b2131cec3379da3073bd7d")
        check_lock(self, self.data, self.cases)

    def test_independence(self):
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 8)
        prior_list = HERE.parent / "scans39" / "order.txt"
        screened = prior_list.read_text().splitlines() + prior_list.with_name("reserve.txt").read_text().splitlines()
        for key, line in zip(self.data["reports"], [26, 93, 200], strict=True):
            identifier, creator = screened[line - 1].split(" ", 1)
            report = self.data["reports"][key]
            self.assertEqual(creator, report["archiveCreator"])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")
        check_distinct(self, self.data, GROUP)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=40)

    def test_pages_and_scans(self):
        pages = set()
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            pages.add((key, spec["page"]))
            width, height, xppi, yppi = spec["scan"]
            x, y, w, h = spec["crop"]
            self.assertGreater(min(x, y, w, h, spec["page"]), 0)
            self.assertLessEqual((x + w) * xppi, width * spec["dpi"])
            self.assertLessEqual((y + h) * yppi, height * spec["dpi"])
            if self.sources:
                pdf = self.sources / (key + ".pdf")
                self.assertEqual(digest(pdf), self.data["reports"][key]["sha256"])
                if key != "633543":
                    verify_page(pdf, spec)
                    continue
                # Both large newspaper pages have two stacked raster strips.
                page = str(spec["page"])
                options = ["-f", page, "-l", page]
                raw = subprocess.check_output(["pdfimages", "-list", *options, pdf], text=True, timeout=60)
                blocks = [row.split() for row in raw.splitlines()[2:]]
                self.assertEqual([row[2:5] + row[12:14] for row in blocks], [
                    ["image", "3600", "3648", "300", "300"],
                    ["image", "3600", "1760", "300", "300"],
                ])
                self.assertEqual(spec["scan"], [3600, 5408, 300, 300])
                text = subprocess.check_output(["pdftotext", *options, pdf, "-"], text=True, timeout=60)
                self.assertFalse(text.strip())
        self.assertEqual(Counter(k for k, _ in pages), {"636541": 3, "640037": 3, "633543": 2})

    def test_periods_and_targets(self):
        stats = Counter()
        for name, case in self.cases.items():
            first = case["labelColumns"]
            headings = case["cells"][case["headerRows"] - 1][first:]
            key = name.split("-")[0]
            if key == "640037":
                prefix = "Year Ended " if name.endswith("-income") else ""
                self.assertEqual(headings, [prefix + f"October 31, {year}" for year in (1981, 1980)])
            elif name == "633543-highlights":
                self.assertEqual(headings, ["1972", "1971", "1970", "1969", "1968", "1967*"])
            else:
                self.assertEqual(headings, ["1975", "1974"] if key == "636541" else ["1972", "1971"])
            self.assertEqual(first, 2 if key == "636541" else 1)
            stats.update(evaluate(case, {}))
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (8, 161, 11))

    def test_printed_totals(self):
        # One-based numeric rows. Treat dashes as zero only in these equations.
        equations = {
            "636541-assets": [(5, 1, 2, 3, 4)],
            "636541-income": [(12, *range(2, 12))],
            "636541-funds": [(4, 1, 2, 3), (7, 4, 5, 6), (10, 8, 9), (11, 7, -10), (13, 11, 12)],
            "640037-income": [(4, 1, 2, 3), (9, 5, 6, 7, 8), (10, 4, -9)],
            "640037-assets": [(3, 1, 2), (7, 4, 5, 6)],
            "640037-liabilities": [(6, 1, 2, 3, 4, 5)],
            "633543-highlights": [(4, 2, -3), (7, 4, 6)],
            "633543-funds": [(5, 1, 2, 3, 4), (8, 5, 6, 7)],
        }
        self.assertEqual(set(self.cases), set(equations))
        count = 0
        for name, case in self.cases.items():
            rows = [r[case["labelColumns"]:] for r in case["cells"][case["headerRows"]:]]
            values = [[0 if c == "—" else amount(c)[0] for c in r] for r in rows if any(r)]
            for column in zip(*values, strict=True):
                for result, *inputs in equations[name]:
                    total = sum(column[abs(i) - 1] * (1 if i > 0 else -1) for i in inputs)
                    self.assertEqual(total, column[result - 1], (name, result))
                    count += 1
        self.assertEqual(count, 42)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    PaperScanTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
