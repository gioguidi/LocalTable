"""Check public photo references and duplicate risk without running a reader."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from photo_checks import check_grid, check_group, check_overlap, numeric_rows, read_manifests, targets
    from photos27.test_photos27 import numbers, original_id
    from photos43.test_photos43 import relative_values
    from photos46.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.cases = datasets.manifest("photos")["tables"]
        manifests = read_manifests(*(f"photos{n}" for n in range(22, 46)), "textbooks26", "textbooks27")
        cls.prior = [t for d in manifests for t in d["tables"]]

    def test_locked_inputs(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (8, 100, 0, 0))
        for i, t in enumerate(self.cases, 1):
            check_grid(self, t)
            self.assertEqual((t["key"], t["part"], t["capture"]), (f"photo46-{i:03d}", "test", "paper"))
            self.assertEqual(t["collection"], "TabRecSet")
            self.assertEqual(t["directory"], "english_all-line" if i <= 4 else "chinese_all-line")
            self.assertEqual(t["headerRows"], {1: 3, 2: 0}.get(i, 1))
            self.assertEqual(t["labelColumns"], int(i in {1, 2, 5, 6, 7}))
            body = t["cells"][t["headerRows"]:]
            self.assertGreaterEqual(len(body), 4)
            self.assertEqual(len(targets(t)), len(body) * (len(body[0]) - t["labelColumns"]))

    def test_source_identity(self):
        self.assertEqual(len(self.prior), 1504)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 1052, field)
        seen = set(map(original_id, photos))
        for t in self.cases:
            self.assertNotIn(original_id(t), seen)
            seen.add(original_id(t))

    def test_reprints(self):
        prior = self.prior
        if self.prior_root:
            prior, images = [], []
            roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                     *(f"accuracy-2{i}/datasets" for i in range(7, 17)), "accuracy-28/replication",
                     "accuracy-210/replication", "architecture-30/datasets", "body-grid/datasets",
                     "row-layout/datasets", "selection43/datasets", "anchors44/datasets",
                     "geometry45/datasets"]
            for root in roots:
                pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
                for path in (self.prior_root / root).glob(pattern):
                    images.extend(json.loads(path.read_bytes()).values())
                    ref = path.with_name("references.json")
                    if ref.is_file():
                        prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                     if "headerRows" in t)
            self.assertEqual((len(images), len(set(images)), len(prior)), (6003, 6003, 5492))
            self.assertTrue(set(images).isdisjoint(t["png"] for t in self.cases))
            rows = [(t["key"], numeric_rows(t)) for t in prior]
            for t in self.cases:
                current = numeric_rows(t)
                for key, old in rows:
                    self.assertLess(len(current & old), max(2, .65 * min(len(current), len(old))), (key, t["key"]))
        seen = set(map(relative_values, prior))
        for case in self.cases:
            ratio = relative_values(case)
            self.assertNotIn(ratio, seen, case["key"])
            seen.add(ratio)

    def test_printed_relationships(self):
        rows = {i: t["cells"] for i, t in enumerate(self.cases, 1)}
        # Repeated measurements belong to separate models.
        self.assertEqual([row[0] for row in rows[1][3:]], ["18B", "24B", "30B", "36C", "42C"])
        for i in (3, 4):
            for row in rows[i][1:]:
                left, right, total = numbers(row)
                self.assertEqual(left * right, total)
        for i, row in enumerate(rows[5][1:], 1):
            _, rank, points = numbers(row[1:])
            self.assertEqual(rank, i)
            self.assertEqual(points, 9 if i == 1 else 9 - i)
        for row in rows[7][1:]:
            protons, neutrons, mass = numbers(row[1:])
            self.assertEqual(protons + neutrons, mass)
        for row in rows[8][1:]:
            price, occupancy = numbers(row)
            self.assertEqual(price + 2 * occupancy, 270)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--prior-root":
        PhotoTests.prior_root = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
