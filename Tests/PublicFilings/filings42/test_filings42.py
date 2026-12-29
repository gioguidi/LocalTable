"""Verify the frozen report identities and tricky headings without OCR or PDFs."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings42.rebuild import grid, rebuild
from filings29.test_filings29 import identities, prior_identities

DIGEST = "373217ccd6e6257cacadc21de868b2cb22ab85185b48f036963322f79efade8a"
MANIFEST = HERE / "financial-test.json"


def sample(ticker, *lines):
    cases = json.loads(MANIFEST.read_bytes())["cases"]
    spec = next(c for c in cases if c["issuer"] == ticker)
    start = spec["prefixRows"] + int("before" in spec)
    return grid([line.split() for line in lines],
                dict(spec, start=start, lineCount=len(lines) - start))


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # Through collection 28.
        seen.add(("ticker", "BNY"))  # Previously reported as BK.
        for n in range(29, 42):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (8, 8, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_title_scale_and_year_positions(self):
        cases = json.loads(MANIFEST.read_bytes())["cases"]
        self.assertEqual(sum(bool(c["prefixRows"]) for c in cases), 4)
        for case in cases:
            with self.subTest(issuer=case["issuer"]):
                n = case["prefixRows"]
                self.assertEqual(case["periodCell"], [n, 1])
                self.assertEqual(case["yearRow"], n + 1)
                if n:
                    self.assertEqual(case["unitCell"], [n - 1, 0])

    def test_parent_only_qualifier_survives(self):
        rows, headers = sample("ADT", "ADT INC.", "(PARENT COMPANY ONLY)",
                               "CONDENSED BALANCE SHEETS", "(in thousands)",
                               "December 31,", "2024 2023", "Assets", "Current assets:",
                               "Cash and cash equivalents $ 1,861 $ 1,118")
        self.assertEqual(headers, 6)
        self.assertEqual(rows[1], ["(PARENT COMPANY ONLY)", "", ""])
        self.assertEqual(rows[3][0], "(in thousands)")
        self.assertEqual(rows[4], ["", "December 31,", ""])
        self.assertEqual(rows[5], ["", "2024", "2023"])
        self.assertEqual(rows[8][1:], ["$ 1,861", "$ 1,118"])

    def test_missing_title_lines_fail(self):
        with self.assertRaisesRegex(ValueError, "title range"):
            grid([["2024", "2023"]], dict(prefixRows=1, start=0, lineCount=1, joins=[]))

    def test_two_date_captions_without_title(self):
        rows, headers = sample("BLKB", "December 31, December 31,",
                               "(dollars in thousands) 2024 2023", "Operating leases",
                               "Operating lease ROU assets $ 26,554 $ 36,927")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[0], ["", "December 31,", "December 31,"])
        self.assertEqual(rows[1], ["(dollars in thousands)", "2024", "2023"])
        self.assertEqual(rows[2], ["Operating leases", "", ""])
        self.assertEqual(rows[3][1:], ["$ 26,554", "$ 36,927"])

    def test_numeric_label_is_separate_from_amounts(self):
        rows, headers = sample("VTR", "As of December 31,", "2024 2023",
                               "-100 basis points 13,078,684 12,457,648",
                               "+100 basis points 12,158,222 11,568,461")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[2], ["-100 basis points", "13,078,684", "12,457,648"])
        self.assertEqual(rows[3], ["+100 basis points", "12,158,222", "11,568,461"])

    def test_changed_source_leaves_no_output(self):
        ticker = next(iter(json.loads(MANIFEST.read_bytes())["reports"]))
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / (ticker + ".pdf")).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Missing or changed " + ticker):
                rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
