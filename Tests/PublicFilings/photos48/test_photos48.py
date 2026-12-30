"""Check public photo references and duplicate risk without running a reader."""
from decimal import Decimal
from hashlib import sha256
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
    from photos48.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.cases = datasets.manifest("photos")["tables"]
        manifests = read_manifests(*(f"photos{n}" for n in range(22, 48)), "textbooks26", "textbooks27")
        cls.prior = [t for d in manifests for t in d["tables"]]

    def test_locked_inputs(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (8, 97, 13, 0))
        self.assertEqual(sum(len(t["cells"]) - t["headerRows"] for t in self.cases), 27)
        for group in (self.cases[:3], self.cases[3:]):
            ranks = [sha256(("localtable-48:" + Path(t["file"]).stem).encode()).digest() for t in group]
            self.assertEqual(ranks, sorted(ranks))
        for i, t in enumerate(self.cases, 1):
            check_grid(self, t)
            self.assertEqual(any(v < 0 for v, _ in targets(t)), i <= 3)
            self.assertEqual((t["key"], t["part"], t["capture"]), (f"photo48-{i:03d}", "test", "paper"))
            self.assertEqual((t["collection"], t["directory"]), ("TabRecSet", "chinese_all-line"))
            self.assertEqual((t["headerRows"], t["labelColumns"]), (1, 1))
            self.assertEqual(len(targets(t)), (len(t["cells"]) - 1) * (len(t["cells"][0]) - 1))

    def test_source_identity(self):
        self.assertEqual(len(self.prior), 1520)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 1068, field)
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
                     "geometry45/datasets", "alignment46/datasets", "grid47/datasets"]
            for root in roots:
                pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
                for path in (self.prior_root / root).glob(pattern):
                    images.extend(json.loads(path.read_bytes()).values())
                    ref = path.with_name("references.json")
                    if ref.is_file():
                        prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                     if "headerRows" in t)
            self.assertEqual((len(images), len(set(images)), len(prior)), (6099, 6099, 5588))
            self.assertTrue(set(images).isdisjoint(t["png"] for t in self.cases))
            rows = [(t["key"], numeric_rows(t)) for t in prior]
            for t in self.cases:
                current = numeric_rows(t)
                for key, old in rows:
                    self.assertLess(len(current & old), max(2, .65 * min(len(current), len(old))), (key, t["key"]))
        # The standard two-row check cannot catch a reprint of a single body row.
        earlier_rows = {row for t in prior for row in numeric_rows(t)}
        for case in self.cases:
            if len(case["cells"]) == 2:
                self.assertNotIn(targets(case), earlier_rows)
        seen = set(map(relative_values, prior))
        for case in self.cases:
            ratio = relative_values(case)
            self.assertNotIn(ratio, seen, case["key"])
            seen.add(ratio)

    def test_printed_relationships(self):
        rows = {i: t["cells"] for i, t in enumerate(self.cases, 1)}
        self.assertEqual(sum(numbers(rows[1][1][1:])), Decimal("102.7"))
        self.assertEqual(sum(numbers(rows[3][1][1:])), Decimal("0.55"))
        for row in rows[4][1:]:
            right, wrong, score = numbers(row[1:])
            self.assertEqual(right + wrong, 20)
            self.assertEqual(6 * right - 2 * wrong, score)
        for row in rows[5][1:]:
            mass, volume, density = numbers(row[1:])
            self.assertEqual(mass, volume * density)
        # Preserve the last team's nine games as printed.
        self.assertEqual([sum(numbers(row[1:])) for row in rows[6][1:]], [10, 10, 10, 10, 9])
        self.assertEqual([s[4:6] for s in rows[8][0][1:]], rows[8][3][1:])


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--prior-root":
        PhotoTests.prior_root = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
