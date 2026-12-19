"""Offline integrity checks for the 2.3 printed annual reports. No OCR or downloads."""
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import MANIFESTS, SCAN_SETS, SCAN_SETS_23, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class AnnualReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = {group: json.loads(MANIFESTS[group].read_text()) for group in SCAN_SETS_23}
        cls.cases = {name: case for group in cls.groups.values() for name, case in references(group).items()}

    def test_locked_inputs(self):
        for name, expected in {
            "selection.md": "574935746404e789bb21c3672a009fbb7add5ecb5e47cfa86a8eee8dbb74e2e0",
            "order.txt": "65f007420a6d2ea67509b794fbf6d545446791e2bee22a897b051031ba9829c0",
            "scans-dev.json": "8b3a41fbbcd7bb83f42a8b4b30952def611f54fc5c57501704eafc25c7a720df",
            "scans-test.json": "93a97feaee830b3f4a6650c3a982d77e2d46181b4437a8563c5d9c9625a4564c",
        }.items():
            self.assertEqual(digest(HERE / name), expected, name)

    def test_issuer_split(self):
        previous = list(json.loads((HERE.parent / "sources.json").read_text()).values())
        old = [MANIFESTS[group] for group in SCAN_SETS]
        old.extend(HERE.parent / name for name in ("archival/scans.json", "archival/field.json",
                                                    "independent/scans.json"))
        for path in old:
            previous.extend(json.loads(path.read_text())["reports"].values())
        seen = {r["url"].rsplit("/", 1)[0] for r in previous}
        candidates = (HERE / "order.txt").read_text().splitlines()
        # Kellogg at index 14 already appeared in the initial 1.x benchmark.
        for group, indices in (("scans-dev", range(10)), ("scans-test", [i for i in range(10, 31) if i != 14])):
            reports = self.groups[group]["reports"]
            self.assertEqual([r["index"] for r in reports.values()], list(indices))
            for key, report in reports.items():
                collection = "https://archive.org/download/" + candidates[report["index"]] + "annualreports"
                self.assertEqual(report["url"], f"{collection}/{key}.pdf")
                self.assertNotIn(collection, seen)
                seen.add(collection)

    def test_coverage_and_unique_pages(self):
        pdfs, pages, images = set(), set(), set()
        for group, expected in (("scans-dev", (20, 227, 28)), ("scans-test", (40, 455, 21))):
            data = self.groups[group]
            counts, stats = Counter(), Counter()
            for name, spec in data["tables"].items():
                key = name.split("-")[0]
                counts[key] += 1
                pdf = data["reports"][key]["sha256"]
                pdfs.add(pdf)
                pages.add((pdf, spec["page"]))
                images.add(spec["pngSha256"])
                self.assertGreater(min(spec["page"], *spec["crop"]), 0)
                self.assertEqual(spec["dpi"], 48 if key == "carterhawleyhale1990" else 160)
                case = self.cases[name]
                stats.update(evaluate(case, {}))
                rows = case["cells"][case["headerRows"]:]
                self.assertIn(sum(any(row[1:]) for row in rows), (5, 6), name)
            self.assertEqual(counts, {key: 2 for key in data["reports"]})
            self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), expected)
        self.assertEqual((len(pdfs), len(pages), len(images), len(self.cases)), (30, 60, 60, 60))

    def columns(self, name):
        case = self.cases[name]
        rows = case["cells"][case["headerRows"]:]
        # Printed dashes count as zero only in these arithmetic checks.
        figures = [[amount(v)[0] if v not in ("", "—", "—0—") else 0 for v in row[1:]]
                   for row in rows if any(row[1:])]
        return zip(*figures, strict=True)

    def test_printed_subtotals(self):
        for name in ("generalcinema1991-income", "franklinstores1970-funds", "goldblattbros1975-funds",
                     "bobbiebrooks1975-funds", "bigbearstores1974-funds", "dillards1986-funds",
                     "lucky1987-funds", "fisherfoods1978-funds", "northernohiotelephone1972-income",
                     "kingsdeptstores1975-funds", "neisner1974-funds", "cookunited1976-funds",
                     "manpowerinc1975-funds", "atoinc1977-funds"):
            for col in self.columns(name):
                self.assertEqual(sum(col[:-1]), col[-1], name)
        for name in ("bannerindustries1978-funds", "bartonbrands1974-funds", "citystores1974-funds",
                     "americanmonorail1964-funds", "baldwinpiano1975-income", "fisherfoods1978-income",
                     "neisner1974-income", "mercantilestores1975-funds", "thriftydrug1983-funds",
                     "manpowerinc1975-income"):
            for col in self.columns(name):
                self.assertEqual(sum(col[:3]), col[3], name)
        for name in ("associatedbrewing1971-income", "bartonbrands1974-income", "franklinstores1970-income"):
            for sales, cost, gross, expenses, profit in self.columns(name):
                self.assertEqual(sales - cost, gross, name)
                self.assertEqual(gross - expenses, profit, name)
        for name in ("citystores1974-income", "mercantilestores1975-income"):
            for col in self.columns(name):
                self.assertEqual(sum(col[1:4]), col[4], name)
                self.assertEqual(col[0] - col[4], col[5], name)


if __name__ == "__main__":
    unittest.main()
