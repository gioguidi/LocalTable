"""Audit the sample without OCR. Use --work to also check reconstructed references."""
import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings29.test_filings29 import identities, prior_identities
from independent import amount
from international44.test_international44 import displayed
from international45.rebuild import digest, grid_digest
from international48.rebuild import MANIFEST

DIGEST = "e15f9a40a60e1ad63a7e9ef98fb6c01d038f0f036a82a1ca2200d2b75274a699"
WORK = None


class InternationalTests(unittest.TestCase):
    def test_isolated_sources_and_images(self):
        self.assertEqual(digest(MANIFEST), DIGEST)
        data = json.loads(MANIFEST.read_bytes())
        seen = set(prior_identities())
        for n in range(29, 48):
            for family in ("filings", "scans", "international"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for identity in identities(data):
            self.assertNotIn(identity, seen)
            seen.add(identity)
        self.assertEqual(len(data["reports"]), 8)
        self.assertCountEqual([c["issuer"] for c in data["cases"]], list(data["reports"]))


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        if WORK is None:
            self.skipTest("Use --work with the rebuilt international-test folder")
        data = json.loads(MANIFEST.read_bytes())
        for name, sha in data["files"].items():
            self.assertEqual(digest(WORK / name), sha)
        lock = "".join(f"{sha}  {name}\n" for name, sha in data["files"].items())
        self.assertEqual((WORK / "LOCK.sha256").read_text(), lock)
        self.refs = json.loads((WORK / "references.json").read_bytes())
        self.cases = data["cases"]
        self.assertEqual(len(self.refs), len(self.cases))

    def test_reference_values(self):
        counts = Counter()
        for case in self.cases:
            name = f"{case['issuer'].lower()}-p{case['page']:03}"
            ref = self.refs[name]
            self.assertEqual(digest(WORK / "images" / (name + ".png")), case["pngSha256"])
            self.assertEqual(grid_digest(ref["printedCells"]), case["gridSha256"])
            for i, row in enumerate(ref["printedCells"]):
                for j, text in enumerate(row):
                    value = ref["cells"][i][j]
                    if i < case["headerRows"] or j < case["labelColumns"] or text in ("", "-"):
                        self.assertEqual(value, text)
                        continue
                    percent = text.endswith("%")
                    signed = text.replace("(", "-").replace(")", "")
                    number = displayed(signed) / (100 if percent else 1)
                    self.assertEqual(amount(value), (number, percent), (name, i, j))
                    counts.update(targets=1, decimal=int("," in text), negative=int(number < 0),
                                  grouped=int("," in value), percent=int(percent), accounting=int("(" in text))
        self.assertEqual(counts, dict(targets=351, decimal=315, negative=119,
                                      grouped=37, percent=38, accounting=16))

    def test_printed_ratios(self):
        # Both tables round all inputs and reported percentages to one decimal.
        def check_ratio(top, bottom, percent, offset=0):
            a, b, p = (Decimal(v.replace(",", "").rstrip("%")) for v in (top, bottom, percent))
            delta = Decimal("0.05")
            low = 100 * (a - delta) / (b + delta) - offset
            high = 100 * (a + delta) / (b - delta) - offset
            self.assertLessEqual(low, p + delta)
            self.assertGreaterEqual(high, p - delta)

        scanfil = self.refs["scanfil-p002"]["cells"][1:]
        for row in (1, 3, 5):
            for col in (1, 2, 4):
                check_ratio(scanfil[row][col], scanfil[0][col], scanfil[row + 1][col])
        for row in self.refs["duerr-p005"]["cells"][2:]:
            for col in (1, 4):
                check_ratio(*row[col:col + 3], offset=100)

    def test_printed_subtotals(self):
        # Zero-based body rows and amount columns after excluding headings and labels.
        equations = {
            "FISKARS": ([0, 1, 3, 4, 6], [(2, [0, 1]), (8, range(2, 8))]),
            "CAIRO": (range(2), [(2, [0, 1]), (5, range(2, 5)), (9, range(5, 9)),
                                 (11, [9, 10]), (14, range(11, 14)), (16, [14, 15])]),
            "NOS": (range(2), [(2, [0, 1]), (6, [4, 5]), (7, [3, 6])]),
            "INVISIO": (range(5), [(4, [1, 2, 3]), (8, [5, 6, 7]), (9, [4, 8])]),
            "BOULE": (range(4), [(2, [0, 1]), (9, [2, 4, 5, 6, 7, 8]), (13, [11, 12]),
                                 (14, [9, 13]), (16, [14, 15])]),
            "TELIA": ([0, 1, 3, 4], [(1, range(2, 7))]),
        }
        errors = Counter()
        for case in self.cases:
            key = case["issuer"]
            if key not in equations:
                continue
            rows = self.refs[f"{key.lower()}-p{case['page']:03}"]["cells"]
            body = [r[case["labelColumns"]:] for r in rows[case["headerRows"]:]]
            cols, totals = equations[key]
            for col in cols:
                for total, parts in totals:
                    value = Decimal(body[total][col].replace(",", ""))
                    unit = Decimal(1).scaleb(value.as_tuple().exponent)
                    components = sum(Decimal(body[i][col].replace(",", "")) for i in parts)
                    error = abs(value - components) / unit
                    # Each printed term and the subtotal can round by half a unit.
                    self.assertLessEqual(error * 2, len(parts) + 1, (key, total, col))
                    errors[error] += 1
        self.assertEqual(errors, {0: 45, 1: 21, 2: 1})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(add_help=False)
    cli.add_argument("--work", type=Path)
    args, test_args = cli.parse_known_args()
    WORK = args.work
    unittest.main(argv=[sys.argv[0], *test_args])
