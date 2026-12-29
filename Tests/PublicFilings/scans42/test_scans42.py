"""Audit the scan pilot offline. Add --sources and --prior for external files."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from check_scans import check_distinct, check_lock, check_prior_inputs, signature
from rebuild import MANIFESTS, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate
from scans27.verify_sources import verify

GROUP = "scans42-test"


class PaperScanTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        self.assertEqual(digest(HERE / "selection.md"),
                         "8e0c76c813588df8326040572358d5e9d9e273c01ac47ced4c05260c13e0064f")
        self.assertEqual(digest(HERE / "order.txt"),
                         "c33b82d2e8340c025d4659f3971fc24a7901549b25dd2d86097af7b5b95f83fe")
        self.assertEqual(digest(MANIFESTS[GROUP]),
                         "926f8c680800027b690a6dea6122575a5c01091b79208d4b1499aa9a52bbe0a3")
        check_lock(self, self.data, self.cases)

    def test_independence(self):
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 8)
        order = (HERE / "order.txt").read_text().splitlines()
        for key, report in self.data["reports"].items():
            identifier, creator = order[report["index"]].split(" ", 1)
            self.assertEqual(creator, report["archiveCreator"])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")
        check_distinct(self, self.data, GROUP)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=42)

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
        self.assertEqual(Counter(k for k, _ in pages), {"632714": 2, "638592": 1, "634607": 2, "636291": 2})
        top = self.data["tables"]["638592-revenue"]["crop"]
        lower = self.data["tables"]["638592-expenditure"]["crop"]
        self.assertLess(top[1] + top[3], lower[1])
        if self.sources:
            verify(self.sources, GROUP)

    def test_periods_and_targets(self):
        stats = Counter()
        for name, case in self.cases.items():
            key = name.split("-")[0]
            self.assertEqual(case["labelColumns"], 1)
            headers = case["cells"][:case["headerRows"]]
            dates = [str(self.data["reports"][key]["archiveYear"] - j) for j in range(2)]
            self.assertIn(dates, [row[1:] for row in headers], name)
            caption = " ".join(cell for row in headers for cell in row)
            self.assertEqual("thousands" in caption.lower(), key in {"632714", "634607"}, name)
            stats.update(evaluate(case, {}))
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (8, 95, 0))

    def test_printed_totals(self):
        # One-based numeric rows. Treat dashes as zero only in these equations.
        equations = {
            "632714-income": [(5, 2, 3, 4), (6, 1, -5)],
            "632714-assets": [(3, 1, 2), (7, 3, 4, 5, 6)],
            "638592-revenue": [(4, 1, 2, 3)],
            "638592-expenditure": [(8, 1, 2, 3, 4, 5, 6, 7)],
            "634607-income": [(7, 1, 2, 3, 4, 5, 6)],
            "634607-assets": [(5, 1, 2, 3, 4)],
            "636291-assets": [(7, 1, 2, 3, 4, 5, 6)],
            "636291-income": [(4, 1, 2, 3)],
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
        self.assertEqual(count, 20)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    PaperScanTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
