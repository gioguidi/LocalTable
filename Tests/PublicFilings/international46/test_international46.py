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

MANIFEST = HERE / "international-test.json"
DIGEST = "ad918ceee2a90dd5d43685184439de21db4128576eab3c7c0c15db8451467b12"
WORK = None


class InternationalTests(unittest.TestCase):
    def test_isolated_sources_and_images(self):
        self.assertEqual(digest(MANIFEST), DIGEST)
        data = json.loads(MANIFEST.read_bytes())
        seen = set(prior_identities())
        for n in range(29, 46):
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
        path = WORK / "references.json"
        self.assertEqual(digest(path), data["files"][path.name])
        self.refs = json.loads(path.read_bytes())
        self.cases = data["cases"]

    def test_numeric_scale_and_position(self):
        counts = Counter()
        for case in self.cases:
            key = f"{case['issuer'].lower()}-p{case['page']:03}"
            ref = self.refs[key]
            self.assertEqual(digest(WORK / "images" / (key + ".png")), case["pngSha256"])
            self.assertEqual(grid_digest(ref["printedCells"]), case["gridSha256"])
            for i, row in enumerate(ref["printedCells"]):
                for j, printed in enumerate(row):
                    value = ref["cells"][i][j]
                    if i < case["headerRows"] or j < case["labelColumns"]:
                        self.assertEqual(value, printed)
                        continue
                    if printed in ("", "–", "—"):
                        self.assertEqual(value, printed)
                        counts["dash" if printed else "blank"] += 1
                        continue
                    percent = "%" in printed
                    signed = printed.replace("(", "-").replace(")", "")
                    number = displayed(signed) / (100 if percent else 1)
                    self.assertEqual(amount(value), (number, percent), (key, i, j))
                    counts.update(targets=1, decimal=int("," in printed), negative=int(number < 0),
                                  grouped=int("," in value), percent=int(percent), zero=int(number == 0),
                                  parentheses=int("(" in printed))
        self.assertEqual(counts, dict(targets=286, decimal=248, negative=72,
                                      grouped=40, percent=21, zero=1, parentheses=8,
                                      blank=5, dash=7))

    def test_selected_subtotals(self):
        # Zero-based body rows and amount columns after excluding headings and labels.
        equations = {
            "DHL": ([0, 1, 3, 4], [(0, range(1, 6))]),
            "KION": (range(4), [(2, [0, 1]), (9, range(2, 9))]),
            "FREELANCE": (range(2), [(10, range(4, 10)), (11, [1, 2, 3, 10])]),
            "GAUMONT": (range(2), [(0, range(1, 6)), (6, range(7, 10)), (12, [0, 6, 10, 11])]),
            "RCS": ([0, 2], [(5, range(5)), (10, range(6, 10))]),
            "ELISA": (range(3), [(5, range(5)), (7, [5, 6]), (11, range(7, 11)), (13, [11, 12])]),
        }
        errors = Counter()
        for name, ref in self.refs.items():
            code = name.split("-")[0].upper()
            if code not in equations:
                continue
            body = [r[ref["labelColumns"]:] for r in ref["cells"][ref["headerRows"]:]]
            cols, totals = equations[code]
            for col in cols:
                for total, parts in totals:
                    value = Decimal(body[total][col].replace(",", ""))
                    unit = Decimal(1).scaleb(value.as_tuple().exponent)
                    components = sum(Decimal(body[i][col].replace(",", "")) for i in parts)
                    errors[abs(value - components) / unit] += 1
        self.assertEqual(errors, {0: 29, 1: 9})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(add_help=False)
    cli.add_argument("--work", type=Path)
    args, test_args = cli.parse_known_args()
    WORK = args.work
    unittest.main(argv=[sys.argv[0], *test_args])
