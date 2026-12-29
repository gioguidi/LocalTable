"""Verify the frozen report identities and tricky headings without OCR or PDFs."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import grid, rebuild
from filings29.test_filings29 import identities, prior_identities

DIGEST = "752d03ba62f271a4e22343e585381b8621730b33f36a39300f72904293eb1235"
MANIFEST = HERE / "financial-test.json"


def sample(ticker, *lines):
    cases = json.loads(MANIFEST.read_bytes())["cases"]
    spec = next(c for c in cases if c["issuer"] == ticker)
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
        for n in range(29, 37):
            for family in ("filings", "scans"):
                for path in (HERE.parent / f"{family}{n}").glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for key in identities(data):
            self.assertNotIn(key, seen)
            seen.add(key)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (20, 20, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_wrapped_units_are_one_heading(self):
        rows, headers = sample("NEU", "2024 2023", "in thousands, except share and",
                               "per-share amounts", "OPERATIONS:", "Net sales $2,786,558 $2,698,419")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[1], ["", "in thousands, except share and per-share amounts", ""])
        self.assertEqual(rows[2], ["OPERATIONS:", "", ""])
        self.assertEqual(rows[3][1:], ["$2,786,558", "$2,698,419"])

    def test_wrapped_section_preserves_the_next_amounts(self):
        rows, headers = sample("SKYW", "Year Ended December 31,", "2024 2023 2022",
                               "CASH FLOWS FROM OPERATING ACTIVITIES:",
                               "Net income $ 322,962 $ 34,342 $ 72,953",
                               "Adjustments to reconcile net income to net cash provided by operating",
                               "activities:", "Depreciation and amortization 383,880 383,115 394,552")
        self.assertEqual((headers, len(rows)), (2, 6))
        self.assertTrue(rows[4][0].endswith("operating activities:"))
        self.assertEqual(rows[4][1:], ["", "", ""])
        self.assertEqual(rows[5][1:], ["383,880", "383,115", "394,552"])

    def test_shared_month_and_day_above_years(self):
        rows, headers = sample("NTLA", "December 31, December 31,", "2024 2023",
                               "ASSETS", "Current assets:", "Cash and cash equivalents $ 189,182 $ 226,748")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[0], ["", "December 31,", "December 31,"])
        self.assertEqual(rows[1], ["", "2024", "2023"])
        self.assertEqual(rows[4], ["Cash and cash equivalents", "$ 189,182", "$ 226,748"])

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
