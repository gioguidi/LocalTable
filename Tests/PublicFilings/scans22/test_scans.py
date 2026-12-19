"""Offline checks for the paper crops. No OCR or downloads."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "archival"))
from rebuild import SCAN_SETS, digest, references
sys.path.insert(0, str(HERE.parent))
from independent import amount, evaluate


class ScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = {key: json.loads((HERE / (key + ".json")).read_text()) for key in SCAN_SETS}
        cls.cases = {name: ref for data in cls.groups.values() for name, ref in references(data).items()}

    def test_predeclared_split(self):
        for name, expected in {
            "protocol.md": "81c3415057bfd7cda87dd0554bf23f1632e1acf38b92fa1b30a55a84a4595b9a",
            "final-order.txt": "f213c302af8d0b0f6d50c836e8eeea432cead9888bef96441c28cb174be07aab",
            "final-protocol.md": "37cde55919e63fcd7238d1d0b65c8ffae26a7595da8db1791cb0710aa204fb15",
            "order.txt": "8f7ed936581e9255ee4b8d36fcfb20c68305624c366916fed074f20d850774dc",
            "signed-protocol.md": "f6f680e44e2e8711fea7f161abec5554f025e151889b894dddf20826ea53edd1",
        }.items():
            self.assertEqual(digest(HERE / name), expected)
        order = (HERE / "order.txt").read_text().splitlines()
        for family, start, end, skipped in (
            ("paper", 0, 28, {5, 7, 8, 11, 12, 19, 20, 26}),
            ("rail", 39, 46, {39, 42}),
        ):
            eligible = [i for i in range(start, end) if i not in skipped]
            for split in ("dev", "held"):
                reports = self.groups[family + "-" + split]["reports"]
                self.assertEqual([r["index"] for r in reports.values()],
                                 [k for i, k in enumerate(eligible) if (i % 5 in (0, 3)) == (split == "dev")])
                for report in reports.values():
                    self.assertTrue(report["url"].startswith(
                        "https://archive.org/download/" + order[report["index"]] + "annualreports/"))

    def test_final_selection(self):
        order = (HERE / "final-order.txt").read_text().splitlines()
        reports = self.groups["paper-final"]["reports"]
        self.assertEqual([report["index"] for report in reports.values()], [i for i in range(21) if i != 10])
        previous = {r["url"].rsplit("/", 1)[0] for group, data in self.groups.items() if group != "paper-final"
                    for r in data["reports"].values()}
        for report in reports.values():
            archive = report["url"].rsplit("/", 1)[0]
            self.assertEqual(archive, "https://archive.org/download/" + order[report["index"]] + "annualreports")
            self.assertNotIn(archive, previous)

    def test_coverage_and_nonoverlap(self):
        expected = {"paper-dev": (24, 165, 0), "paper-held": (36, 233, 0),
                    "rail-dev": (6, 47, 0), "rail-held": (9, 76, 0), "signed-held": (3, 248, 5),
                    "paper-final": (40, 287, 0)}
        images, pdfs = set(), set()
        pages = defaultdict(list)
        for key, data in self.groups.items():
            stats = Counter()
            for report in data["reports"].values():
                self.assertRegex(report["sha256"], "^[0-9a-f]{64}$")
                pdfs.add(report["sha256"])
            counts = Counter()
            for name, spec in data["tables"].items():
                issuer = name.split("-")[0]
                counts[issuer] += 1
                self.assertRegex(spec["pngSha256"], "^[0-9a-f]{64}$")
                images.add(spec["pngSha256"])
                self.assertEqual(spec["dpi"], 160)
                self.assertGreater(spec["page"], 0)
                x, y, w, h = spec["crop"]
                self.assertGreater(min(x, y, w, h), 0)
                pages[issuer, spec["page"]].append((x, y, x + w, y + h))
                ref = self.cases[name]
                stats.update(evaluate(ref, {}))
                if key != "signed-held":
                    rows = ref["cells"][ref["headerRows"]:]
                    short = name in {"bondstores1928-liabilities", "lakeshoremichigansouthern1903-capital"}
                    self.assertIn(sum(any(row[1:]) for row in rows), (3,) if short else (5, 6), name)
            per_report = 2 if key == "paper-final" else 3
            self.assertEqual(counts, {issuer: per_report for issuer in data["reports"]})
            self.assertEqual((stats["images"], stats["amounts"], stats["negatives"]), expected[key])
        self.assertEqual((len(images), len(pdfs), len(self.cases)), (118, 46, 118))
        for rects in pages.values():
            for a, b in combinations(rects, 2):
                self.assertTrue(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    def figures(self, name):
        case = self.cases[name]
        for row in case["cells"][case["headerRows"]:]:
            values = [amount(s) for s in row[case["labelColumns"]:]]
            if any(values):
                # Empty positions count as zero for these cross-checks only.
                yield [0 if v is None else v[0] for v in values]

    def test_company_statements(self):
        for name in ("bostonelevatedrailway1929-assets", "bostonelevatedrailway1929-liabilities",
                     "bostonandmaine1929-liabilities", "carolinaclinchfieldohio1929-assets"):
            for col in zip(*self.figures(name), strict=True):
                self.assertEqual(sum(col[:-1]), col[-1], name)
        for name in ("newyorkdock1929-assets", "newyorkdock1929-income",
                     "centralgeorgiarailway1897-property", "centralgeorgiarailway1897-earnings"):
            for current, previous, increase, decrease in self.figures(name):
                self.assertEqual(current - previous, increase - decrease, name)
        for current, previous, _, change in self.figures("beltrailway1921-income"):
            self.assertEqual(abs(current - previous), change)
        for col in zip(*self.figures("bostonandmaine1929-assets"), strict=True):
            self.assertEqual(col[0] + col[1], col[2])

    def test_final_transcription(self):
        for name in ("quakeroats1929-assets", "quakeroats1929-liabilities", "broadview1926-assets",
                     "bondstores1928-liabilities", "bessemerlakeerie1929-liabilities",
                     "lakeshoremichigansouthern1903-earnings"):
            for col in zip(*self.figures(name), strict=True):
                self.assertEqual(sum(col[:-1]), col[-1], name)
        for name in ("firstnational1929-assets", "firstnational1929-liabilities", "bessemerlakeerie1929-assets"):
            case = self.cases[name]
            for row in case["cells"][case["headerRows"]:]:
                if row[-1]:
                    current, previous, change = [amount(v.strip("*"))[0] if v else 0 for v in row[1:]]
                    self.assertEqual(current - previous, -change if "*" in row[-1] else change)
        assets = list(self.figures("packardmotorcar1928-assets"))
        for i in (0, 2):
            self.assertEqual(sum(row[i] for row in assets[:3]), assets[2][i + 1])
            self.assertEqual(assets[2][i + 1] - assets[3][i + 1], assets[4][i + 1])

    def test_reserves_and_rounding(self):
        for row in self.figures("frb011970-related"):
            self.assertEqual(row[7] + row[8], row[9])
        for row in self.figures("frb011970-reserves"):
            for offset in (0, 5):
                total, required, excess, loans, free = row[offset:offset + 5]
                self.assertLessEqual(abs(total - required - excess), 1)
                self.assertEqual(excess - loans, free)
        deposits = list(self.figures("frb011970-deposits"))
        for row in deposits:
            for i in (0, 6):
                self.assertLessEqual(abs(row[i] - sum(row[i + 1:i + 5])), 2)
        for column in zip(*deposits, strict=True):
            self.assertEqual(column[-3] - column[-2], column[-1])


if __name__ == "__main__":
    unittest.main()
