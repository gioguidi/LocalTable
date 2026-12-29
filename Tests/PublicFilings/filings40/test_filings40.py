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

DIGEST = "52a5d451d5070b97937f5a25e7b8e0f70d5cc6febfeed6c94eab16a94af0ca3f"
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
        for n in range(29, 40):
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

    def test_period_and_scale_are_distinct_shared_headings(self):
        rows, headers = sample("TDW", "(In Thousands) Year Ended December 31,",
                               "2024 2023 2022", "Less: interest costs capitalized (251) (270) (224)")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[0], ["(In Thousands)", "Year Ended December 31,", "", ""])
        self.assertEqual(rows[1], ["", "2024", "2023", "2022"])
        self.assertEqual(rows[2][1:], ["(251)", "(270)", "(224)"])

    def test_centered_scale_and_multiline_label(self):
        rows, headers = sample("ORA", "Year Ended December 31,", "2024 2023 2022",
                               "(Dollars in thousands)", "Operating 410,919 309,401 280,974",
                               "Investing (780,254) (628,343) (523,406)",
                               "Financing 287,916 379,964 126,273", "Translation (579) 72 (609)",
                               "Net change in cash", "equivalents $ (81,998) $ 61,094 $ (116,768)")
        self.assertEqual(headers, 3)
        self.assertEqual(rows[2], ["", "(Dollars in thousands)", "", ""])
        self.assertEqual(rows[-1], ["Net change in cash equivalents", "$ (81,998)", "$ 61,094", "$ (116,768)"])

    def test_repeated_labels_keep_their_own_sections(self):
        rows, headers = sample("PI", "Year Ended December 31,", "2024 2023 2022",
                               "Cash paid for", "lease liabilities", "Cash flows $ 4,060 $ 4,233 $ 5,097",
                               "Lease liabilities from", "remeasurement", "Operating leases $ — $ 159 $ —",
                               "Lease liabilities from acquisition", "Operating leases $ — $ 1,690 $ 2,237")
        case = next(c for c in json.loads(MANIFEST.read_bytes())["cases"] if c["issuer"] == "PI")
        self.assertEqual(headers, 2)
        self.assertEqual(case["sectionRows"], [i for i in range(headers, len(rows)) if not any(rows[i][1:])])
        self.assertEqual(rows[4][0], "Lease liabilities from remeasurement")
        self.assertEqual(rows[5], ["Operating leases", "$ —", "$ 159", "$ —"])
        self.assertEqual(rows[7], ["Operating leases", "$ —", "$ 1,690", "$ 2,237"])

    def test_shared_heading_annotations(self):
        for case in json.loads(MANIFEST.read_bytes())["cases"]:
            with self.subTest(issuer=case["issuer"]):
                self.assertEqual(case["yearRow"], int("before" in case))
                self.assertEqual(case["periodCell"], [0, 1] if "before" in case else None)
                if "unit" in case:
                    self.assertEqual(case["unitCell"], [case["yearRow"] + 1, case["unit"]])
                elif case["unitCell"]:
                    self.assertEqual(case["unitCell"][1], 0)
                    self.assertLessEqual(case["unitCell"][0], case["yearRow"])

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
