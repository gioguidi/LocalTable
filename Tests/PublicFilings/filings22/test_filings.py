"""Offline integrity checks. Rendering and OCR run separately."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from filings22 import rebuild


class FilingTests(unittest.TestCase):
    def test_frozen_sets(self):
        # Number of tables, number of issuers, and maximum tables per issuer.
        expected = {"us-dev": (28, 5, 7), "us-held": (42, 8, 7),
                    "intl-dev": (10, 2, 5), "intl-held": (15, 4, 5),
                    "extra-dev": (20, 2, 10), "extra-held": (30, 4, 10)}
        self.assertEqual(set(rebuild.GROUPS), set(expected))
        issuers, reports, crops, grids = set(), set(), set(), set()
        for group in ("main", "sealed", *rebuild.GROUPS):
            old = group not in expected
            root = HERE.parent / "expansion" if old else HERE
            data = json.loads((root / (group + ".json")).read_text())
            if not old:
                tables, companies, limit = expected[group]
                self.assertEqual((len(data["cases"]), len(data["reports"])), (tables, companies))
                self.assertEqual(data["dpi"], 110)
            for key, doc in data["reports"].items():
                self.assertNotIn(key, issuers)
                self.assertNotIn(doc["sha256"], reports)
                self.assertRegex(doc["url"], r"^https://[^@?#\s]+\.pdf$")
                self.assertRegex(doc["sha256"], r"^[0-9a-f]{64}$")
                issuers.add(key)
                reports.add(doc["sha256"])
            counts, images = Counter(), {}
            for item in data["cases"]:
                counts[item["issuer"]] += 1
                name = f"{item['issuer'].lower()}-p{item['page']:03}.png"
                self.assertNotIn(name, images)
                images[name] = item["pngSha256"]
                for field, seen in (("pngSha256", crops), ("gridSha256", grids)):
                    self.assertNotIn(item[field], seen)
                    self.assertRegex(item[field], r"^[0-9a-f]{64}$")
                    seen.add(item[field])
            self.assertEqual(set(counts), set(data["reports"]))
            if not old:
                self.assertLessEqual(max(counts.values()), limit)
            raw = (json.dumps(images, indent=2) + "\n").encode()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), data["files"]["images.json"])
            self.assertRegex(data["files"]["references.json"], r"^[0-9a-f]{64}$")

    def test_replication_uses_both_original_reserves_unchanged(self):
        digests = {
            "extra-dev": "4f66be61f8e30cb76a291958999d8682cf2b9d52debe24b3511bb68b58b91d04",
            "extra-held": "7f93d1afa13b9bfbd18b5023d7ddbb985c1cc6f95a5094a464217c1bdcc42704",
        }
        for group, digest in digests.items():
            raw = (HERE / (group + ".json")).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, group)

    def test_changed_report_cannot_produce_a_partial_set(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "DIS.pdf").write_bytes(b"unexpected")
            with self.assertRaisesRegex(ValueError, r"Missing or changed DIS\.pdf"):
                rebuild.extractor.rebuild("us-dev", root, root / "out", manifests=HERE)
            self.assertFalse((root / "out").exists())


if __name__ == "__main__":
    unittest.main()
