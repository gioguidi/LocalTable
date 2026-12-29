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
from international45.rebuild import digest, grid_digest, numeric

MANIFEST = HERE / "international-test.json"
DIGEST = "8b3c32b03783274afe7e0263ad00ec2124715f0aded1774e1fc089f596558a87"
WORK = None


class InternationalTests(unittest.TestCase):
    def test_isolated_sources_and_images(self):
        self.assertEqual(digest(MANIFEST), DIGEST)
        data = json.loads(MANIFEST.read_bytes())
        seen = set(prior_identities())
        for n in range(29, 46):
            for family in ("filings", "scans", "international"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    if path != MANIFEST:
                        old = json.loads(path.read_bytes())
                        if isinstance(old, dict) and "reports" in old:
                            seen.update(identities(old))
        for identity in identities(data):
            self.assertNotIn(identity, seen)
            seen.add(identity)
        self.assertEqual(len(data["reports"]), 16)
        self.assertCountEqual([c["issuer"] for c in data["cases"]], list(data["reports"]))

    def test_accounting_notation(self):
        for token, us in (("(16,6 %)", "-16.6%"), ("(4,3) %", "-4.3%"),
                          ("(49.220)", "-49,220"), ("(0,1)", "-0.1"),
                          ("+7,4 %", "+7.4%"), ("-", "-"), ("", "")):
            self.assertEqual(numeric(token), us)
        for token in ("(-1,4)", "(2,4", "(1,2%)%", "(1) note", "(1,2) (3,4)"):
            with self.assertRaises(ValueError):
                numeric(token)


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
                    if i < case["headerRows"] or j < case["labelColumns"] or printed in ("", "-"):
                        self.assertEqual(value, printed)
                        continue
                    percent = "%" in printed
                    signed = printed.replace("(", "-").replace(")", "")
                    number = displayed(signed) / (100 if percent else 1)
                    self.assertEqual(amount(value), (number, percent), (key, i, j))
                    counts.update(targets=1, decimal=int("," in printed), negative=int(number < 0),
                                  grouped=int("," in value), percent=int(percent), zero=int(number == 0),
                                  parentheses=int("(" in printed))
        self.assertEqual(counts, dict(targets=472, decimal=371, negative=140,
                                      grouped=69, percent=105, zero=6, parentheses=38))

    def test_selected_subtotals(self):
        # Each equation uses zero-based body rows and amount columns.
        equations = {
            "DEUTZ": ([0, 1], [(6, [7, 8, 9])]),
            "HERMES": ([0, 1], [(7, range(7))]),
            "TFONE": ([0, 1, 3, 4], [(5, [0, 4])]),
            "NRJ": (range(3), [(2, [0, 1]), (5, [3, 4]), (8, [6, 7])]),
            "THALES": ([0, 1], [(5, [0, 1, 2]), (7, [5, 6])]),
            "CSPIT": ([0, 2], [(2, [0, 1]), (4, [2, 3])]),
            "CTEK": (range(4), [(4, [1, 2, 3]), (6, [4, 5]), (8, [6, 7])]),
            "DISTIT": (range(3), [(6, [0, 3]), (8, [2, 5])]),
            "FASAD": (range(4), [(2, [0, 1]), (4, [2, 3])]),
            "ELIS": ([0, 1], [(7, range(7))]),
            "FNMIT": (range(3), [(2, [0, 1]), (5, [2, 3, 4])]),
            "VIAGGI": ([0, 2], [(2, [0, 1]), (4, [2, 3]), (8, [5, 6, 7]), (9, [4, 8])]),
            "METSA": (range(3), [(8, range(8))]),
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
        self.assertEqual(errors, {0: 54, 1: 16})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(add_help=False)
    cli.add_argument("--work", type=Path)
    args, test_args = cli.parse_known_args()
    WORK = args.work
    unittest.main(argv=[sys.argv[0], *test_args])
