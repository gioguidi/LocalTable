"""Offline checks for the frozen annual reports. No PDFs or OCR required."""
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
from filings31 import rebuild

DIGEST = "90fc1b1883e6fe22c9fab499819314281d651511c790a788009d07f1fb6e2c83"
MANIFEST = HERE / "financial-test.json"


def case(issuer):
    return next(c for c in json.loads(MANIFEST.read_bytes())["cases"] if c["issuer"] == issuer)


class FilingTests(unittest.TestCase):
    def test_isolated_issuers_and_images(self):
        self.assertEqual(rebuild.GROUPS, ("financial-test",))
        self.assertEqual(set(HERE.glob("*.json")), {MANIFEST})
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())  # through collection 28
        for collection in ("filings29", "filings30", "scans29", "scans30"):
            for path in (HERE.parent / collection).glob("*.json"):
                old = json.loads(path.read_bytes())
                if isinstance(old, dict) and "reports" in old:
                    seen.update(identities(old))
        for identity in identities(data):
            self.assertNotIn(identity, seen)
            seen.add(identity)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (40, 40, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        self.assertEqual(sum("before" in c for c in cases), 28)
        self.assertEqual(sum("unit" in c for c in cases), 8)
        self.assertEqual(sum(len(c["joins"]) for c in cases), 6)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_repeated_dates_with_left_unit_label(self):
        lines = ["(In thousands) September 30, September 30,", "2024 2023",
                 "Sublease income (405) (369)", "Net lease cost $ 10,620 $ 7,317"]
        rows, headers = grid([s.split() for s in lines], dict(case("WAFD"), start=1, lineCount=3))
        self.assertEqual(headers, 2)
        self.assertEqual(rows, [
            ["(In thousands)", "September 30,", "September 30,"],
            ["", "2024", "2023"],
            ["Sublease income", "(405)", "(369)"],
            ["Net lease cost", "$ 10,620", "$ 7,317"],
        ])

    def test_two_wrapped_labels_do_not_shift_amounts(self):
        lines = [
            "For the Years Ended December 31,", "(in millions) 2024 2023 2022",
            "A $ 2,256 $ 2,800 $ 3,097", "B 244 114 429", "C (1,337) (6) (730)",
            "First", "continued (4) 12 —", "Second", "continued (491) (663) —",
            "Foreign currency translation — (1) 4", "Balance at end of year $ 668 $ 2,256 $ 2,800",
        ]
        rows, headers = grid([s.split() for s in lines], dict(case("MO"), start=1))
        self.assertEqual((headers, len(rows)), (2, 9))
        self.assertEqual(rows[5:8], [
            ["First continued", "(4)", "12", "—"],
            ["Second continued", "(491)", "(663)", "—"],
            ["Foreign currency translation", "—", "(1)", "4"],
        ])

    def test_changed_source_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "JPM.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed JPM\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
