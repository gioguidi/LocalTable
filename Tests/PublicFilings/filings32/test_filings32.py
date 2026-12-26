"""Offline checks for the 32 annual reports. No PDFs or OCR required."""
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
from filings32 import rebuild

DIGEST = "28c4d241e660228ed2d9303a3e1ce905dedc84f53dc69a0aaecb66095285672b"
MANIFEST = HERE / "financial-test.json"


def sample(issuer, lines):
    cases = json.loads(MANIFEST.read_bytes())["cases"]
    case = next(c for c in cases if c["issuer"] == issuer)
    return grid([s.split() for s in lines], dict(case, start=1, lineCount=len(lines)-1))


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        self.assertEqual(rebuild.GROUPS, ("financial-test",))
        self.assertEqual(set(HERE.glob("*.json")), {MANIFEST})
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # through collection 28
        for collection in range(29, 32):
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
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (32, 32, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        self.assertEqual(sum("before" in c for c in cases), 19)
        self.assertEqual(sum("unit" in c for c in cases), 5)
        self.assertEqual(sum(len(c["joins"]) for c in cases), 6)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_different_days_stay_above_their_years(self):
        rows, headers = sample("SHAK", ["December 25 December 27", "2024 2023",
                                        "Deferred tax assets:", "Investment in partnership $ 89,397 $ 90,419"])
        self.assertEqual(headers, 2)
        self.assertEqual(rows, [
            ["", "December 25", "December 27"],
            ["", "2024", "2023"],
            ["Deferred tax assets:", "", ""],
            ["Investment in partnership", "$ 89,397", "$ 90,419"],
        ])

    def test_unit_line_and_wrapped_label_keep_signed_decimals(self):
        rows, headers = sample("CYTK", [
            "Years Ended December 31,", "2024 2023 2022", "(In millions)",
            "Operating $ (395.9) $ (414.3) $ (299.5)", "Investing (553.1) 239.3 (262.1)",
            "Financing 930.6 221.3 516.2", "Net (decrease) increase in cash, cash equivalents, and",
            "restricted cash $ (18.4) $ 46.3 $ (45.4)",
        ])
        self.assertEqual((headers, len(rows)), (3, 7))
        self.assertEqual(rows[2], ["", "(In millions)", "", ""])
        self.assertEqual(rows[-1], ["Net (decrease) increase in cash, cash equivalents, and restricted cash",
                                    "$ (18.4)", "$ 46.3", "$ (45.4)"])

    def test_changed_source_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "SHAK.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed SHAK\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
