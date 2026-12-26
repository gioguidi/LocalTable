"""Offline checks for the replication. No PDFs or OCR required."""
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
from filings33 import rebuild

DIGEST = "9741e87bb28c406e961fbcbac96931ad494c4b11588af0c95a02f9a8d67f113d"
MANIFEST = HERE / "financial-test.json"


def sample(issuer, lines):
    cases = json.loads(MANIFEST.read_bytes())["cases"]
    case = next(c for c in cases if c["issuer"] == issuer)
    start = int("before" in case)
    return grid([s.split() for s in lines], dict(case, start=start, lineCount=len(lines)-start))


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        self.assertEqual(rebuild.GROUPS, ("financial-test",))
        self.assertEqual(set(HERE.glob("*.json")), {MANIFEST})
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # through collection 28
        seen.add(("ticker", "BNY"))  # Bank of New York Mellon appeared previously as BK.
        for collection in range(29, 33):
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
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (16, 16, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        self.assertEqual(sum("before" in c for c in cases), 12)
        self.assertEqual(sum("unit" in c for c in cases), 4)
        self.assertEqual(sum(len(c["joins"]) for c in cases), 1)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_individual_dates_and_shared_unit(self):
        rows, headers = sample("JJSF", [
            "September 28, September 30,", "2024 2023", "(in thousands)",
            "Finished goods $ 86,470 $ 86,472",
        ])
        self.assertEqual(headers, 3)
        self.assertEqual(rows, [
            ["", "September 28,", "September 30,"],
            ["", "2024", "2023"],
            ["", "(in thousands)", ""],
            ["Finished goods", "$ 86,470", "$ 86,472"],
        ])

    def test_wrapped_label_followed_by_separate_section(self):
        rows, headers = sample("LAUR", [
            "For the years ended December 31, 2024 2023 2022",
            "Balance at beginning of period $ 270,982 $291,722 $283,945",
            "(Deductions) additions from tax expense from", "continuing operations (166,396) (22,815) 7,972",
            "Charges to other accounts", "Currency translation adjustments (1,749) 2,075 (195)",
        ])
        self.assertEqual((headers, len(rows)), (1, 5))
        self.assertEqual(rows[2][1:], ["(166,396)", "(22,815)", "7,972"])
        self.assertTrue(rows[2][0].endswith("from continuing operations"))
        self.assertEqual(rows[3], ["Charges to other accounts", "", "", ""])

    def test_changed_source_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "IDA.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed IDA\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
