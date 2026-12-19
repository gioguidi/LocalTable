"""Check the split and header rules offline, without PDFs or the reader."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings23 import rebuild


class FilingTests(unittest.TestCase):
    def test_distinct_public_sources_and_images(self):
        # Images, issuers, and tables with multiple printed header rows.
        expected = {"financial-dev": (35, 8, 15), "financial-test": (55, 11, 27),
                    "financial-reserve": (50, 10, 26)}
        self.assertEqual(set(rebuild.GROUPS), set(expected))
        self.assertEqual({p.stem for p in HERE.glob("*.json")}, set(expected))
        issuers, reports, images, grids = set(), set(), set(), set()
        for folder in ("expansion", "filings22", "filings23"):
            for path in sorted((HERE.parent / folder).glob("*.json")):
                data = json.loads(path.read_text())
                group = path.stem
                for key, doc in data["reports"].items():
                    self.assertNotIn(key, issuers)
                    self.assertNotIn(doc["sha256"], reports)
                    issuers.add(key)
                    reports.add(doc["sha256"])
                counts, files = Counter(), {}
                for spec in data["cases"]:
                    name = f"{spec['issuer'].lower()}-p{spec['page']:03}.png"
                    self.assertNotIn(name, files)
                    files[name] = spec["pngSha256"]
                    counts[spec["issuer"]] += 1
                    for field, seen in (("pngSha256", images), ("gridSha256", grids)):
                        self.assertNotIn(spec[field], seen)
                        seen.add(spec[field])
                if folder == "filings23":
                    multiline = sum("before" in c or "unit" in c for c in data["cases"])
                    self.assertEqual((len(files), len(counts), multiline), expected[group])
                    self.assertEqual(data["dpi"], 110)
                    self.assertEqual(set(counts), set(data["reports"]))
                    self.assertLessEqual(max(counts.values()), 5)
                    raw = (json.dumps(files, indent=2) + "\n").encode()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), data["files"]["images.json"])
                    self.assertRegex(data["files"]["references.json"], "^[0-9a-f]{64}$")

    def test_frozen_manifests(self):
        digests = {
            "financial-dev": "c39936b1a06ca19189fb0f127f90142d509e44af316cd4434bd928e9c888b597",
            "financial-test": "5044a1e837d170425fe73e66dc9b1e377e001ccced3ce05829d9423fb8a1312a",
            "financial-reserve": "fe2dcf8255d6c56d27c612562cbb00b1b85dad7db9aec0947173d5fe59738284",
        }
        self.assertEqual(set(digests), set(rebuild.GROUPS))
        for group, digest in digests.items():
            raw = (HERE / (group + ".json")).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, group)

    def test_spanning_and_split_headings(self):
        lines = [["December", "31,", "December", "30,"], ["2024", "2023"],
                 ["(In", "millions)"], ["Sales", "$", "49", "(17)"]]
        spec = dict(start=1, lineCount=3, joins=[], before=[0, 2, 2], unit=1)
        cells, headers = rebuild.grid(lines, spec)
        self.assertEqual(headers, 3)
        self.assertEqual(cells, [["", "December 31,", "December 30,"], ["", "2024", "2023"],
                                 ["", "(In millions)", ""], ["Sales", "$ 49", "(17)"]])
        with self.assertRaisesRegex(ValueError, "Period heading"):
            rebuild.grid(lines, dict(spec, before=[0, 2, 1]))

    def test_missing_pdf_leaves_no_dataset(self):
        with TemporaryDirectory() as tmp:
            work = Path(tmp) / "out"
            with self.assertRaisesRegex(ValueError, "Missing or changed"):
                rebuild.rebuild("financial-dev", Path(tmp), work)
            self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
