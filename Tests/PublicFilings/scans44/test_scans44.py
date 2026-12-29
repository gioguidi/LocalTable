"""Audit the scan pilot offline. Add --sources and --prior for external files."""
import argparse
from collections import Counter, defaultdict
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

GROUP = "scans44-test"


class PaperScanTests(unittest.TestCase):
    prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(MANIFESTS[GROUP].read_text())
        cls.cases = references(cls.data)

    def test_pins_and_lock(self):
        self.assertEqual(digest(HERE / "selection.md"),
                         "ff033de1cc3f44d0f835f6343396a85f0162d811eaebfaa66366fad760ac7d21")
        self.assertEqual(digest(HERE / "order.txt"),
                         "12ecf607603262389a2a3807075c7027c04c4302ce446ae161f614b62584f52c")
        self.assertEqual(digest(MANIFESTS[GROUP]),
                         "1de8843cd4e5a30a76c8ed81ec00d9d523fe4aa47d8b435d26ec8fbdedd82757")
        check_lock(self, self.data, self.cases)

    def test_independence(self):
        self.assertEqual(len({signature(case)[0] for case in self.cases.values()}), 30)
        order = (HERE / "order.txt").read_text().splitlines()
        for key, report in self.data["reports"].items():
            identifier, creator = order[report["index"]].split(" ", 1)
            self.assertEqual(creator, report["archiveCreator"])
            self.assertEqual(report["url"], f"https://archive.org/download/{identifier}/{key}.pdf")
        check_distinct(self, self.data, GROUP)
        if self.prior_root:
            check_prior_inputs(self, self.data, self.cases, self.prior_root, collection=44)

    def test_pages_and_scans(self):
        pages = defaultdict(list)
        for name, spec in self.data["tables"].items():
            key = name.split("-")[0]
            page = pages[key, spec["page"]]
            width, height, xppi, yppi = spec["scan"]
            x, y, w, h = spec["crop"]
            self.assertGreater(min(x, y, w, h, spec["page"]), 0)
            self.assertLessEqual((x + w) * xppi, width * spec["dpi"])
            self.assertLessEqual((y + h) * yppi, height * spec["dpi"])
            for x0, y0, w0, h0 in page:
                self.assertTrue(x + w <= x0 or x0 + w <= x or y + h <= y0 or y0 + h0 <= y, name)
            page.append(spec["crop"])
        self.assertEqual(Counter(k for k, _ in pages),
                         {"634739": 4, "639513": 4, "637303": 3, "634769": 1,
                          "629953": 4, "637763": 5, "640376": 1, "639953": 5})
        if self.sources:
            for key, report in self.data["reports"].items():
                pdf = self.sources / f"{key}.pdf"
                self.assertEqual(digest(pdf), report["sha256"], key)
            for name, spec in self.data["tables"].items():
                key = name.split("-")[0]
                pdf = self.sources / f"{key}.pdf"
                if key == "634739":
                    self.check_rotated_spread(pdf, spec)
                else:
                    verify_page(pdf, spec)

    def check_rotated_spread(self, pdf, spec):
        # Quebecor stores each spread as two strips on a rotated media box.
        # The crop coordinates use that full box, including its blank half.
        page = str(spec["page"])

        def output(tool, *args):
            return subprocess.check_output([tool, "-f", page, "-l", page, *args],
                                           text=True, timeout=60)

        info = output("pdfinfo", "-box", pdf)
        self.assertRegex(info, r"rot:\s+90\b")
        box = next(line for line in info.splitlines() if "MediaBox:" in line)
        x0, y0, x1, y1 = map(float, box.split()[-4:])
        self.assertEqual((x1 - x0, y1 - y0), (864, 1296))
        self.assertEqual(spec["scan"], [5400, 3600, 300, 300])
        images = [line.split() for line in output("pdfimages", "-list", pdf).splitlines()[2:]]
        self.assertEqual([row[2:5] + row[12:14] for row in images],
                         [["image", "3600", "3648", "300", "300"],
                          ["image", "3600", "1760", "300", "300"]])
        self.assertFalse(output("pdftotext", pdf, "-").strip())

    def test_periods_and_targets(self):
        stats = Counter()
        for name, case in self.cases.items():
            key = name.split("-")[0]
            labels = case["labelColumns"]
            self.assertEqual(labels, 2 if key == "639953" and name != "639953-reserves" else 1)
            headers = case["cells"][:case["headerRows"]]
            caption = " ".join(cell for row in headers for cell in row)
            width = len(headers[0]) - labels
            years = [str(self.data["reports"][key]["archiveYear"] - j) for j in range(width)]
            if key == "640376":
                if name == "640376-function":
                    years = ["1989-90", "1988-89"] * 2
                    self.assertEqual(headers[-1][labels:], ["$M"] * 4)
                else:
                    years = ["1989-90", "", "1988-89", ""]
                    self.assertEqual(headers[-1][labels:], ["$M", "%"] * 2)
            elif name == "639953-reserves":
                years = ["1978", "", "", "", "1977"]
            elif name == "634769-rates":
                years = ["Requested", "Allowed"]
                self.assertIn("Fiscal 1993", caption)
                self.assertIn("$ million", caption)
                self.assertEqual(case["cells"][case["headerRows"] + 3], ["", "Percentage", ""])
            self.assertIn(years, [row[labels:] for row in headers], name)
            for row in case["cells"]:
                self.assertEqual(len(row), labels + width, name)
            for row in case["cells"][case["headerRows"]:]:
                if any(row[labels:]) and "Percentage" not in row:
                    stats["numberRows"] += 1
                    stats["printedDashes"] += row[labels:].count("—")
            stats.update(evaluate(case, {}))
        self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), (30, 590, 55))
        self.assertEqual((stats["numberRows"], stats["printedDashes"]), (235, 12))

    def test_printed_totals(self):
        # One-based numeric rows. Treat dashes as zero only in these equations.
        equations = {
            "637763-income": [(3, 1, -2), (5, 3, -4), (8, 5, 6, 7), (10, 8, -9), (12, 10, -11), (14, 12, 13)],
            "637763-assets": [(7, 1, 2, 3, 4, 5, 6)],
            "637763-funds": [(9, 1, 2, 3, 4, 5, 6, 7, 8)],
            "637763-interest": [(5, 1, 2, 3, 4)],
            "637763-inventory": [(5, 1, 2, 3, 4)],
            "640376-function": [(5, 1, 2, 3, 4)],
            "640376-income": [(7, 1, 2, 3, 4, 5, 6)],
            "640376-costs": [(6, 1, 2, 3, 4, 5)],
            "629953-gnassets": [(10, 1, 2, 3, 4, 5, 6, 7, 8, 9)],
            "629953-gnfixed": [(6, 1, 2, 3, 4, 5), (8, 6, -7)],
            "629953-assets": [(10, 1, 2, 3, 4, 5, 6, 7, 8, 9)],
            "629953-capitalized": [(4, 1, 2, 3)],
            "639953-operations": [(3, 1, 2), (5, 3, 4), (7, 5, 6), (13, 8, 9, 10, 11, 12), (14, 7, -13)],
            "639953-assets": [(3, 1, -2), (5, 3, 4), (7, 5, 6), (12, 8, 9, 10, 11)],
            "639953-debt": [(3, 1, 2), (5, 3, -4), (11, 7, 8, 9, 10)],
            "639953-funds": [(6, 1, 2, 3, 4, 5), (12, 6, 7, 8, 9, 10, 11)],
            "639953-reserves": [(4, 1, 2, 3)],
            "634739-income": [(6, 2, 3, 4, 5), (7, 1, -6)],
            "634739-retained": [(3, 1, 2), (6, 3, 4, 5)],
            "634739-cash": [(7, 1, 2, 3, 4, 5, 6)],
            "634739-assets": [(5, 1, 2, 3, 4), (10, 5, 6, 7, 8, 9)],
            "639513-assets": [(6, 1, 2, 3, 4, 5)],
            "639513-income": [(4, 1, 2, 3)],
            "639513-funds": [(6, 1, 2, 3, 4, 5), (8, 6, 7)],
            "639513-deferred": [(7, 1, 2, 3, 4, 5, 6)],
            "637303-assets": [(5, 1, 2, 3, 4), (8, 5, 6, 7)],
            "637303-income": [(7, 2, 3, 4, 5, 6), (8, 1, -7), (10, 8, -9)],
            "637303-retained": [(3, 1, 2), (5, 3, -4)],
            "637303-funds": [(5, 1, 2, 3, 4), (7, 5, 6)],
        }
        self.assertEqual(set(self.cases) - {"634769-rates"}, set(equations))
        count = 0
        for name in equations:
            case = self.cases[name]
            rows = [r[case["labelColumns"]:] for r in case["cells"][case["headerRows"]:]]
            values = [[0 if c == "—" else amount(c)[0] for c in r] for r in rows if any(r)]
            for column in zip(*values, strict=True):
                for result, *inputs in equations[name]:
                    total = sum(column[abs(i) - 1] * (1 if i > 0 else -1) for i in inputs)
                    self.assertEqual(total, column[result - 1], (name, result))
                    count += 1
        self.assertEqual(count, 138)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    PaperScanTests.prior_root = args.prior
    PaperScanTests.sources = args.sources
    unittest.main(argv=[sys.argv[0], *remainder])
