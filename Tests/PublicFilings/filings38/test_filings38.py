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

DIGEST = "6ed1d567feb105a3f1c66efc39f560de99826ea2aaca52510523ae9cb5d2694f"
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
        for n in range(29, 38):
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

    def test_two_wrapped_labels_preserve_dashes_and_negatives(self):
        rows, headers = sample("SWK", "2024 2023 2022", "Numerator (in millions):",
                               "Earnings attributable to", "Common Shareowners $ 286.3 $ (281.7) $ 164.3",
                               "Add: accretion — — 1.2", "Earnings attributable to",
                               "Common Shareowners - Diluted 286.3 (281.7) 165.5")
        self.assertEqual((headers, len(rows)), (2, 5))
        self.assertEqual(rows[2][1:], ["$ 286.3", "$ (281.7)", "$ 164.3"])
        self.assertEqual(rows[3][1:], ["—", "—", "1.2"])
        self.assertEqual(rows[4], ["Earnings attributable to Common Shareowners - Diluted",
                                   "286.3", "(281.7)", "165.5"])

    def test_unit_wrap_does_not_absorb_the_section_label(self):
        rows, headers = sample("CNP", "December 31, 2024 December 31, 2023",
                               "(in millions, except for actuarial", "assumptions)",
                               "Change in Benefit Obligation", "Service cost 25 25")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[1], ["", "(in millions, except for actuarial assumptions)", ""])
        self.assertEqual(rows[2], ["Change in Benefit Obligation", "", ""])
        self.assertEqual(rows[3][1:], ["25", "25"])

    def test_periods_end_on_different_dates(self):
        rows, headers = sample("ALGM", "March 29, March 31, March 25,", "2024 2023 2022",
                               "RSUs $ 28,162 $ 33,708 $ 19,918")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[0], ["", "March 29,", "March 31,", "March 25,"])
        self.assertEqual(rows[1], ["", "2024", "2023", "2022"])
        self.assertEqual(rows[2][1:], ["$ 28,162", "$ 33,708", "$ 19,918"])

    def test_percentages_and_detached_currency_in_one_table(self):
        rows, headers = sample("HRI", "Years Ended December 31,", "2024 2023 2022",
                               "Interest cost $ 7 $ 7 $ 5", "Discount rate 5.1 % 5.4 % 2.7 %")
        self.assertEqual(headers, 2)
        self.assertEqual(rows[2][1:], ["$ 7", "$ 7", "$ 5"])
        self.assertEqual(rows[3][1:], ["5.1%", "5.4%", "2.7%"])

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
