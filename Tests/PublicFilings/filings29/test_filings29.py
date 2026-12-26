"""Check the frozen report sample offline without any PDFs or OCR engines."""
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
from filings29 import rebuild

DIGEST = "059761380c5327eeeb4b3a6f3e4924e9c1b9e9eb3ad74c2ae55d3ed766041766"


def identities(data):
    for ticker, source in data.get("reports", {}).items():
        yield "ticker", ticker.upper()
        yield "url", source["url"]
        yield "pdf", source["sha256"]
        if "/annual-reports/" in source["url"]:
            yield "report ID", source["url"].rsplit("/", 1)[1].split(".")[0]
    for entry in data.get("cases", []):
        yield "grid", entry["gridSha256"]
        yield "image", entry["pngSha256"]


def prior_identities():
    # Early sets used local filenames and historical company names as keys.
    for ticker in "AAPL META WMT DAL KO K AMZN MSFT F GE PEP HSY BA GAP GIS".split():
        yield "ticker", ticker
    yield from identities({"reports": json.loads((HERE.parent / "sources.json").read_bytes())})
    folders = ["independent", "expansion", "archival"]
    folders += [f"{family}{i}" for family in ("filings", "scans") for i in range(22, 29)]
    for folder in folders:
        for path in (HERE.parent / folder).glob("*.json"):
            old = json.loads(path.read_bytes())
            if isinstance(old, dict) and "reports" in old:
                yield from identities(old)


class FilingTests(unittest.TestCase):
    def test_isolated_holdout(self):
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
        self.assertEqual((len(cases), len(counts), data["dpi"]), (50, 32, 110))
        self.assertEqual(set(counts), set(data["reports"]))
        self.assertLessEqual(max(counts.values()), 2)
        self.assertEqual(sum("before" in c or "unit" in c for c in cases), 38)
        self.assertEqual(sum(bool(c["joins"]) for c in cases), 25)
        images = {f"{c['issuer'].lower()}-p{c['page']:03}.png": c["pngSha256"] for c in cases}
        self.assertEqual(len(images), len(cases))
        encoded = (json.dumps(images, indent=2) + "\n").encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), data["files"]["images.json"])

    def test_distinct_periods_and_wrapped_label(self):
        data = json.loads((HERE / "financial-test.json").read_bytes())
        case = next(c for c in data["cases"] if c["issuer"] == "PENG" and c["page"] == 70)
        lines = [
            "August 30, August 25, August 26,",
            "Year ended 2024 2023 2022",
            "Net cash provided by operating activities from continuing operations $ 105,521 $ 63,677 $ 38,862",
            "Net cash used for investing activities from continuing operations (11,804) (281,184) (21,234)",
            "Net cash provided by (used for) financing activities from continuing",
            "operations (209,495) 237,221 60,645",
        ]
        rows, headers = grid([s.split() for s in lines], dict(case, start=1, lineCount=5))
        self.assertEqual((headers, len(rows)), (2, 5))
        self.assertEqual(rows[0], ["", "August 30,", "August 25,", "August 26,"])
        self.assertEqual(rows[-1], [lines[4] + " operations", "(209,495)", "237,221", "60,645"])

    def test_altered_report_leaves_no_output(self):
        with TemporaryDirectory() as tmp:
            sources = Path(tmp)
            (sources / "SN.pdf").write_bytes(b"altered report")
            with self.assertRaisesRegex(ValueError, r"Missing or changed SN\.pdf"):
                rebuild.rebuild("financial-test", sources, sources / "out", manifests=HERE)
            self.assertFalse((sources / "out").exists())


if __name__ == "__main__":
    unittest.main()
