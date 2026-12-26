"""Offline checks for the follow-up sample of multi-row annual headings."""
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
from filings30 import rebuild

DIGEST = "1e6b2820a634fed26de2e741af8b7fd468ca1566463595005d77488911ce3d50"
MANIFEST = HERE / "financial-test.json"


class FilingTests(unittest.TestCase):
    def test_isolated_follow_up(self):
        self.assertEqual(rebuild.GROUPS, ("financial-test",))
        self.assertEqual(set(HERE.glob("*.json")), {MANIFEST})
        raw = MANIFEST.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        # Collection 29's helper covers the earlier samples through collection 28.
        seen = set(prior_identities())
        primary = HERE.parent / "filings29" / MANIFEST.name
        seen.update(identities(json.loads(primary.read_bytes())))
        for identity in identities(data):
            self.assertNotIn(identity, seen)
            seen.add(identity)
        cases = data["cases"]
        self.assertEqual((len(data["reports"]), len(cases), data["dpi"]), (30, 30, 110))
        self.assertEqual({c["issuer"] for c in cases}, set(data["reports"]))
        self.assertTrue(all(c["before"][1] for c in cases))
        self.assertEqual(sum(c["before"][2] > 0 for c in cases), 10)
        self.assertEqual(sum("unit" in c for c in cases), 6)
        self.assertEqual(sum(bool(c["joins"]) for c in cases), 11)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_shared_heading_over_distinct_dates(self):
        sample = json.loads(MANIFEST.read_bytes())
        case = next(c for c in sample["cases"] if c["issuer"] == "DELL")
        lines = ["Fiscal Year Ended", "February 2, 2024 February 3, 2023 January 28, 2022",
                 "(in millions)", "Interest and other, net:"]
        rows, headers = grid([s.split() for s in lines], dict(case, start=1, lineCount=3))
        self.assertEqual(headers, 3)
        self.assertEqual(rows, [
            ["", "Fiscal Year Ended", "", ""],
            ["", "February 2, 2024", "February 3, 2023", "January 28, 2022"],
            ["", "(in millions)", "", ""],
            ["Interest and other, net:", "", "", ""],
        ])

    def test_repeated_heading_and_wrapped_section(self):
        sample = json.loads(MANIFEST.read_bytes())
        case = next(c for c in sample["cases"] if c["issuer"] == "NATL")
        lines = ["For the year ended " * 3, "In millions December 31, 2024 December 31, 2023 December 31, 2022",
                 "Cash paid for amounts included in the measurement of lease", "liabilities:",
                 "Operating cash flows from operating leases $ 47 $ 40 $ 28"]
        rows, headers = grid([s.split() for s in lines], dict(case, start=1, lineCount=4))
        self.assertEqual((headers, len(rows)), (2, 4))
        self.assertEqual(rows[0], [""] + ["For the year ended"] * 3)
        self.assertEqual(rows[2], [lines[2] + " liabilities:", "", "", ""])
        self.assertEqual(rows[3][1:], ["$ 47", "$ 40", "$ 28"])

    def test_changed_source_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "NATL.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed NATL\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
