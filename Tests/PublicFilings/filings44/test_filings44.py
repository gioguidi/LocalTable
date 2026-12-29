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

DIGEST = "353ec77ae1977dda4179a0c76c4507e49c640a8821b13680664427bf473b3f76"
MANIFEST = HERE / "financial-test.json"


def sample(ticker, page, *lines):
    """Apply one manifest entry to short synthetic rows with the same layout."""
    cases = json.loads(MANIFEST.read_bytes())["cases"]
    spec = next(c for c in cases if (c["issuer"], c["page"]) == (ticker, page))
    start = int("before" in spec)
    return grid([line.split() for line in lines],
                dict(spec, start=start, lineCount=len(lines) - start))


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # Through collection 28.
        seen.add(("ticker", "BNY"))  # Previously reported as BK.
        for n in range(29, 44):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        counts = Counter(c["issuer"] for c in cases)
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (35, 60, 110))
        self.assertEqual(set(counts), set(data["reports"]))
        self.assertEqual(max(counts.values()), 2)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        self.assertEqual(len(images), len(cases))
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_distinct_period_lengths_and_dates(self):
        rows, headers = sample("SMPL", 86, "53-Weeks Ended 52-Weeks Ended 52-Weeks Ended",
                               "(In thousands) August 31, 2024 August 26, 2023 August 27, 2022",
                               "East (1) $ 100 0 —")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[0], ["", "53-Weeks Ended", "52-Weeks Ended", "52-Weeks Ended"])
        self.assertEqual(rows[1][1:], ["August 31, 2024", "August 26, 2023", "August 27, 2022"])
        self.assertEqual(rows[2], ["East (1)", "$ 100", "0", "—"])

    def test_wrapped_section_and_row_names(self):
        rows, headers = sample("GT", 89, "(In millions) 2024 2023 2022", "Regional", "results",
                               "East $ 2 3 4", "South 8 5 7", "West (1) 5 —",
                               "Total across", "all regions $ 9 $ 13 $ 11")
        self.assertEqual(headers, 1)
        self.assertEqual(rows[1], ["Regional results", "", "", ""])
        self.assertEqual(rows[4], ["West", "(1)", "5", "—"])
        self.assertEqual(rows[5], ["Total across all regions", "$ 9", "$ 13", "$ 11"])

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
        self.assertEqual(count, 441)


if __name__ == "__main__":
    unittest.main()
