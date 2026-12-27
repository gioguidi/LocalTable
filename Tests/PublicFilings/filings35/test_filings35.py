"""Offline checks for collection 35. No PDFs or OCR required."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import grid
from filings29.test_filings29 import identities, prior_identities
from filings35 import rebuild

DIGEST = "bed52b1e0b2fe6dcb8a079ca5664f4d7c3f65ae890535e6957e1685ad426a57b"
MANIFEST = HERE / "financial-test.json"


def sample(issuer, lines):
    cases = json.loads(MANIFEST.read_bytes())["cases"]
    case = next(c for c in cases if c["issuer"] == issuer)
    start = int("before" in case)
    return grid([s.split() for s in lines], dict(case, start=start, lineCount=len(lines) - start))


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        self.assertEqual(rebuild.GROUPS, ("financial-test",))
        self.assertEqual(set(HERE.glob("*.json")), {MANIFEST})
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # through collection 28
        seen.add(("ticker", "BNY"))  # Bank of New York Mellon appeared previously as BK.
        for collection in range(29, 35):
            for family in ("filings", "scans"):
                folder = HERE.parent / f"{family}{collection}"
                for path in folder.glob("*.json"):
                    old = json.loads(path.read_bytes())
                    if isinstance(old, dict) and "reports" in old:
                        seen.update(identities(old))
        for identity in identities(data):
            self.assertNotIn(identity, seen)
            seen.add(identity)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (20, 20, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        self.assertEqual(sum("before" in c for c in cases), 14)
        self.assertEqual(sum("unit" in c for c in cases), 2)
        self.assertEqual(sum(len(c["joins"]) for c in cases), 3)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_printed_negatives_and_dashes(self):
        rows, headers = sample("ABBV", [
            "years ended December 31 (in millions) 2024 2023 2022",
            "Defined benefit plans",
            "Actuarial gain $(935) $ (16) $ (925)",
            "Amortization of prior service cost — (1) (2)",
        ])
        self.assertEqual(headers, 1)
        self.assertEqual(rows[1:], [
            ["Defined benefit plans", "", "", ""],
            ["Actuarial gain", "$(935)", "$ (16)", "$ (925)"],
            ["Amortization of prior service cost", "—", "(1)", "(2)"],
        ])

    def test_separate_fiscal_dates(self):
        rows, headers = sample("VMI", [
            "December 28, December 30, December 31,", "Dollars in thousands 2024 2023 2022",
            "Net sales $ 2,753,999 $ 2,713,928 $ 2,876,425",
        ])
        self.assertEqual(headers, 2)
        self.assertEqual(rows, [
            ["", "December 28,", "December 30,", "December 31,"],
            ["Dollars in thousands", "2024", "2023", "2022"],
            ["Net sales", "$ 2,753,999", "$ 2,713,928", "$ 2,876,425"],
        ])

    def test_wrapped_label_and_footnote(self):
        rows, headers = sample("SMA", [
            "As of December 31,", "Receivables: 2024 2023",
            "Receivables and advances due $ 2,769 $ 629",
            "Debt:", "SSGT III Bridge Loan (1) 2,919 —", "SSGT III Promissory Note (2) 7,000 —",
            "SSGT III Mezzanine Loan — 4,000",
            "Equity:", "SSGT III OP Units and", "SSGT III SLP 2,823 3,662",
        ])
        self.assertEqual((headers, len(rows)), (2, 9))
        self.assertEqual(rows[4], ["SSGT III Bridge Loan (1)", "2,919", "—"])
        self.assertEqual(rows[7], ["Equity:", "", ""])
        self.assertEqual(rows[8], ["SSGT III OP Units and SSGT III SLP", "2,823", "3,662"])

    def test_changed_source_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "VIRT.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed VIRT\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
