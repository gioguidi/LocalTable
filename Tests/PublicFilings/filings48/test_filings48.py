"""Offline checks for the report sample without PDFs or recognition engines."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import grid
from filings29.test_filings29 import identities, prior_identities

MANIFEST = HERE / "financial-test.json"
DIGEST = "ca3208e6ea7e6178a61dd2cd0dac64633e6cdc7477bfe2665a6f187453bcfedb"


class FilingTests(unittest.TestCase):
    def test_isolated_reports_and_images(self):
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # Through collection 28.
        seen.add(("ticker", "BNY"))  # Previously reported as BK.
        for n in range(29, 48):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        self.assertEqual((len(cases), data["dpi"]), (8, 110))
        self.assertCountEqual([c["issuer"] for c in cases], data["reports"].keys())
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_amount_row_count_excludes_headings_and_wraps(self):
        count = 0
        for c in json.loads(MANIFEST.read_bytes())["cases"]:
            with self.subTest(issuer=c["issuer"]):
                self.assertEqual(c["yearRow"], int("before" in c))
                first = c["yearRow"] + 1
                end = c["yearRow"] + c["lineCount"] - len(c["joins"])
                sections = c["sectionRows"]
                self.assertEqual(sections, sorted(set(sections)))
                self.assertTrue(all(first <= i < end for i in sections))
                count += end - first - len(sections)
        self.assertEqual(count, 61)

    def test_detached_dollar_dash_and_negative_are_preserved(self):
        lines = ["Year ended December 31,", "(in millions) 2024 2023 2022",
                 "Payments:", "Trade $ — $ (3.4) $ 12.0"]
        rows, headers = grid([s.split() for s in lines],
                             dict(start=1, before=[0, 4, 0, 0], lineCount=3, joins=[]))
        self.assertEqual(headers, 2)
        self.assertEqual(rows[2:], [["Payments:", "", "", ""], ["Trade", "$ —", "$ (3.4)", "$ 12.0"]])


if __name__ == "__main__":
    unittest.main()
