"""Audit the sample without OCR. Use --work to also check reconstructed references."""
from collections import Counter
from decimal import Decimal
import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings29.test_filings29 import identities, prior_identities
from independent import amount
from international44.rebuild import digest, encode, grid_digest, rebuild

DIGEST = "839505254a26d22be8be63e140735ace7a7ae71746119fae7ea2c97693451dfb"
MANIFEST = HERE / "international-test.json"
WORK = None


class InternationalTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(MANIFEST.read_bytes())

    def test_isolated_sources_and_images(self):
        self.assertEqual(digest(MANIFEST), DIGEST)
        seen = set(prior_identities())
        for n in range(29, 45):
            for family in ("filings", "scans", "international"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    if path == MANIFEST:
                        continue
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for identity in identities(self.data):
            self.assertNotIn(identity, seen)
            seen.add(identity)
        cases = self.data["cases"]
        self.assertEqual((len(self.data["reports"]), len(cases), self.data["dpi"]), (30, 30, 144))
        self.assertEqual({c["issuer"] for c in cases}, set(self.data["reports"]))
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        self.assertEqual(hashlib.sha256(encode(images)).hexdigest(), self.data["files"]["images.json"])

    def test_grid_boundaries(self):
        for case in self.data["cases"]:
            with self.subTest(report=case["issuer"]):
                left, top, right, bottom = case["points"]
                x = [left, *case["cuts"], right]
                y = [top, *case["rowCuts"], bottom]
                self.assertEqual(x, sorted(set(x)))
                self.assertEqual(y, sorted(set(y)))
                self.assertTrue(0 < case["labelColumns"] < len(x) - 1)
                self.assertTrue(0 < case["headerRows"] < len(y) - 1)
                self.assertTrue(all(0 <= i < case["headerRows"] for i in case["titles"]))
                for row, first, last in case["spans"]:
                    self.assertTrue(0 <= row < case["headerRows"])
                    self.assertTrue(0 <= first < last < len(x) - 1)

    def test_changed_source_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "INEHT.pdf").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Missing or changed INEHT"):
                rebuild(sources, sources / "out")
            self.assertFalse((sources / "out").exists())


def displayed(token):
    """Read the printed precision independently of the rebuild converter."""
    flat = "".join(token.split()).rstrip("%").replace(".", "").replace(",", ".")
    return Decimal(flat.replace("−", "-").replace("–", "-"))


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        if WORK is None:
            self.skipTest("Use --work with the rebuilt international-test folder")
        self.refs = json.loads((WORK / "references.json").read_bytes())

    def test_numeric_scale_and_position(self):
        counts = Counter()
        for case in json.loads(MANIFEST.read_bytes())["cases"]:
            key = f"{case['issuer'].lower()}-p{case['page']:03}"
            ref = self.refs[key]
            self.assertEqual(grid_digest(ref["printedCells"]), case["gridSha256"])
            for i, row in enumerate(ref["printedCells"]):
                for j, printed in enumerate(row):
                    value = ref["cells"][i][j]
                    if not printed or i < case["headerRows"] or j < case["labelColumns"]:
                        self.assertEqual(value, printed)
                        continue
                    percent = printed.endswith("%")
                    number = displayed(printed) / (100 if percent else 1)
                    self.assertEqual(amount(value), (number, percent), (key, i, j))
                    counts.update(targets=1, decimal=int("," in printed), negative=int(number < 0),
                                  grouped=int("," in value), percent=int(percent), zero=int(number == 0))
        self.assertEqual(counts, dict(targets=702, decimal=599, negative=95,
                                      grouped=141, percent=53, zero=7))

    def test_published_totals_and_differences(self):
        tables = {}
        for key, ref in self.refs.items():
            body = [row[ref["labelColumns"]:] for row in ref["printedCells"][ref["headerRows"]:]]
            tables[key.split("-")[0].upper()] = [[displayed(s) for s in row] for row in body if any(row)]
        errors = []
        # Zero-based body rows. INEHT's last column contains growth rates and cannot be summed.
        for key, parts, total in (
            ("INEHT", range(9), 9),
            ("ALTAREA", range(2, 6), 1), ("ALTAREA", range(9, 12), 8),
            ("ECONOCOM", range(1, 5), 5), ("ECONOCOM", [5, 6, 7], 8), ("ECONOCOM", [8, 9], 10),
            ("ATPOST", [0, 1, 2], 3), ("ATPOST", [3, 4], 5), ("ATPOST", [5, 6], 7),
            ("ATPOST", [7, 8, 9], 10), ("SOLS", [0, 1], 2), ("PLANIS", range(4), 4),
            ("INEAFF", [1, 2, 3], 0), ("DKBANK", range(7), 7),
        ):
            for j, col in enumerate(zip(*tables[key], strict=True)):
                if key == "INEHT" and j == 2:
                    continue
                errors.append(sum(col[i] for i in parts) - col[total])
        errors.extend(r[0] + r[2] - r[4] for r in tables["ATTOUR"])
        errors.extend(r[2] - r[0] - r[3] for r in tables["INSEE"])
        errors.extend(r[1] - r[0] - r[2] for r in tables["FITY"])
        self.assertEqual(Counter(map(abs, errors)), {Decimal(0): 42, Decimal("0.1"): 14})
        # Trade balances are printed as whole units.
        balances = [r[1] - r[0] - r[2] for r in tables["ATTRADE"]]
        self.assertEqual(Counter(map(abs, balances)), {Decimal(0): 3, Decimal(1): 2})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(add_help=False)
    cli.add_argument("--work", type=Path)
    args, test_args = cli.parse_known_args()
    WORK = args.work
    unittest.main(argv=[sys.argv[0], *test_args])
