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
from international47.rebuild import MANIFEST, digest, grid_digest

DIGEST = "c4088efb324791c144641c5caf68e8580db79fb2aa9092fe1ff8d0db9484ff99"
WORK = None


class InternationalTests(unittest.TestCase):
    def test_isolated_sources_and_images(self):
        self.assertEqual(digest(MANIFEST), DIGEST)
        data = json.loads(MANIFEST.read_bytes())
        seen = set(prior_identities())
        for n in range(29, 47):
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

    def test_numeric_scale_and_position(self):
        counts = Counter()
        for case in self.cases:
            key = f"{case['issuer'].lower()}-p{case['page']:03}"
            ref = self.refs[key]
            self.assertEqual(digest(WORK / "images" / (key + ".png")), case["pngSha256"])
            self.assertEqual(grid_digest(ref["printedCells"]), case["gridSha256"])
            self.assertEqual(ref["headerRows"], case["headerRows"])
            self.assertEqual(ref["labelColumns"], case["labelColumns"])
            for i, row in enumerate(ref["printedCells"]):
                for j, printed in enumerate(row):
                    value = ref["cells"][i][j]
                    if i < case["headerRows"] or j < case["labelColumns"]:
                        self.assertEqual(value, printed)
                        continue
                    if not printed:
                        self.assertEqual(value, "")
                        counts["blank"] += 1
                        continue
                    percent = "%" in printed
                    signed = printed.replace("(", "-").replace(")", "")
                    number = displayed(signed) / (100 if percent else 1)
                    self.assertEqual(amount(value), (number, percent), (key, i, j))
                    counts.update(targets=1, decimal=int("," in printed), negative=int(number < 0),
                                  grouped=int("," in value), percent=int(percent), zero=int(number == 0),
                                  parentheses=int("(" in printed))
        self.assertEqual(counts, dict(targets=375, decimal=354, negative=131,
                                      grouped=43, percent=69, zero=0, parentheses=44,
                                      blank=35))

    def test_selected_subtotals(self):
        # Zero-based body rows and amount columns after excluding headings and labels.
        equations = {
            "KRONES": (range(2), [(4, range(4)), (7, range(4, 7)), (9, [7, 8]), (12, [9, 10, 11])]),
            "EBRO": ([0, 1, 3], [(11, [7, 9])]),
            "ALMA": ([0, 1, 3, 4, 6], [(0, [1, 3, 5])]),
            "NEXITY": (range(2), [(3, range(3)), (7, [5, 6]), (8, [3, 4, 7]), (11, [8, 10])]),
            "MONDADORI": (range(2), [(0, [1, 2]), (6, range(3, 6)), (9, range(6, 9)),
                                      (14, range(10, 14)), (15, [9, 14])]),
            "KARNELL": (range(4), [(2, [0, 1]), (10, range(2, 10)), (12, [10, 11]), (14, [12, 13])]),
            "REJLERS": (range(4), [(5, range(5)), (7, [5, 6]), (9, [7, 8]),
                                    (12, [9, 10, 11]), (14, [12, 13])]),
        }
        errors = Counter()
        for name, ref in self.refs.items():
            code = name.split("-")[0].upper()
            body = [r[ref["labelColumns"]:] for r in ref["cells"][ref["headerRows"]:]]
            if code == "MANITOU":
                # Revenues, margins, and operating results sum across divisions.
                body = list(zip(*body))
                cols, totals = [0, 1, 3, 5], [(2, [0, 1]), (5, [3, 4])]
            else:
                cols, totals = equations[code]
            for col in cols:
                for total, parts in totals:
                    value = Decimal(body[total][col].replace(",", ""))
                    unit = Decimal(1).scaleb(value.as_tuple().exponent)
                    components = sum(Decimal(body[i][col].replace(",", "")) for i in parts)
                    errors[abs(value - components) / unit] += 1
                    if abs(value - components) > unit:
                        # Ebro's 2024 printed result differs from pre-tax income less tax.
                        self.assertEqual((code, col, total), ("EBRO", 1, 11))
                        self.assertEqual((value, components), (228289, 228829))
        self.assertEqual(errors, {0: 63, 1: 14, 540: 1})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(add_help=False)
    cli.add_argument("--work", type=Path)
    args, test_args = cli.parse_known_args()
    WORK = args.work
    unittest.main(argv=[sys.argv[0], *test_args])
