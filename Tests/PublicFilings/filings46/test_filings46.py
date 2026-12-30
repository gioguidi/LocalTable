"""Check source separation, table structure, and header handling without PDFs or OCR."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import grid
from filings29.test_filings29 import identities, prior_identities

DIGEST = "c34378cea78df51c3f853c2893128cde2e1578bbb83652ed0051468376bc787c"
MANIFEST = HERE / "financial-test.json"


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # Through collection 28.
        seen.add(("ticker", "BNY"))  # Previously reported as BK.
        for n in range(29, 46):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        self.assertNotIn(("ticker", "MPW"), seen)  # Alternate identifier for Medical Properties Trust.
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        counts = Counter(c["issuer"] for c in cases)
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (6, 8, 110))
        self.assertEqual(set(counts), set(data["reports"]))
        self.assertEqual(max(counts.values()), 2)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        self.assertEqual(len(images), len(cases))
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_wrapped_units_stay_over_amounts(self):
        cases = json.loads(MANIFEST.read_bytes())["cases"]
        case = next(c for c in cases if (c["issuer"], c["page"]) == ("MPT", 77))
        lines = ["For the years ended June 30,", "2024 2023 2022", "(Amounts in thousands,",
                 "except for share data)", "Revenues", "Rent $ 10 $ 12 $ 14"]
        rows, headers = grid([s.split() for s in lines], dict(case, start=1, lineCount=5))
        self.assertEqual(headers, 3)
        self.assertEqual(rows[2], ["", "(Amounts in thousands, except for share data)", "", ""])
        self.assertEqual(rows[3], ["Revenues", "", "", ""])
        self.assertEqual(rows[4], ["Rent", "$ 10", "$ 12", "$ 14"])

    def test_only_amount_rows_count(self):
        count = 0
        for case in json.loads(MANIFEST.read_bytes())["cases"]:
            with self.subTest(issuer=case["issuer"], page=case["page"]):
                self.assertEqual(case["yearRow"], int("before" in case))
                first = case["yearRow"] + 1 + int("unit" in case)
                if "unit" in case:
                    self.assertEqual(case["unitCell"], [first - 1, case["unit"]])
                for cell in (case["unitCell"], case["periodCell"]):
                    if cell:
                        self.assertTrue(0 <= cell[0] < first)
                end = case["yearRow"] + case["lineCount"] - len(case["joins"])
                sections = case["sectionRows"]
                self.assertEqual(sections, sorted(set(sections)))
                self.assertTrue(all(first <= i < end for i in sections))
                populated = end - first - len(sections)
                self.assertTrue(4 <= populated <= 10)
                count += populated
        self.assertEqual(count, 69)


if __name__ == "__main__":
    unittest.main()
