"""Offline checks for independent filing collection 28. No PDFs or OCR required."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23.rebuild import grid
from filings28 import rebuild

DIGEST = "84c81e9d57412799c1b27ca1d8bc91d1575e33f45c0fccbb989ed51769e3711d"


def identities(data):
    for ticker, source in data["reports"].items():
        yield "ticker", ticker.upper()
        yield "url", source["url"]
        yield "pdf", source["sha256"]
    for entry in data.get("cases", []):
        yield "grid", entry["gridSha256"]
        yield "image", entry["pngSha256"]


def prior_identities():
    # The earliest set used filenames as keys instead of ticker symbols.
    for ticker in "AAPL META WMT DAL KO K AMZN MSFT".split():
        yield "ticker", ticker
    yield from identities({"reports": json.loads((HERE.parent / "sources.json").read_bytes())})
    folders = ["independent", "expansion", "archival"]
    folders += [f"{family}{i}" for family in ("filings", "scans") for i in range(22, 28)]
    for folder in folders:
        for path in (HERE.parent / folder).glob("*.json"):
            old = json.loads(path.read_bytes())
            if isinstance(old, dict) and "reports" in old:
                yield from identities(old)


class FilingTests(unittest.TestCase):
    def test_holdout_is_disjoint(self):
        self.assertEqual(rebuild.GROUPS, ("financial-test",))
        self.assertEqual({p.name for p in HERE.glob("*.json")}, {"financial-test.json"})
        raw = (HERE / "financial-test.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DIGEST)
        data = json.loads(raw)
        seen = set(prior_identities())
        for identity in identities(data):
            self.assertNotIn(identity, seen)
            seen.add(identity)
        cases = data["cases"]
        counts = Counter(c["issuer"] for c in cases)
        self.assertEqual((len(cases), len(counts), data["dpi"]), (150, 54, 110))
        self.assertEqual(set(counts), set(data["reports"]))
        self.assertLessEqual(max(counts.values()), 3)
        self.assertEqual(sum("before" in c or "unit" in c for c in cases), 120)
        self.assertEqual(sum("before" in c and c["before"][2] > 0 for c in cases), 14)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        self.assertEqual(len(images), len(cases))
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_repeated_fiscal_headings(self):
        # The two heading lines above the US amounts on page 102 of Ingram Micro.
        data = json.loads((HERE / "financial-test.json").read_bytes())
        case = next(c for c in data["cases"] if c["issuer"] == "INGM" and c["page"] == 102)
        lines = [["Fiscal", "Year"] * 3, ["2024", "2023", "2022"]]
        rows, headers = grid(lines, dict(case, start=1, lineCount=1))
        self.assertEqual(headers, 2)
        self.assertEqual(rows, [["", "Fiscal Year", "Fiscal Year", "Fiscal Year"],
                                ["", "2024", "2023", "2022"]])

    def test_altered_report_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "EIX.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed EIX\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
