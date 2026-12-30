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
    from photos47.rebuild import datasets
finally:
    sys.path.pop(0)


class PhotoTests(unittest.TestCase):
    prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.cases = datasets.manifest("photos")["tables"]
        manifests = read_manifests(*(f"photos{n}" for n in range(22, 47)), "textbooks26", "textbooks27")
        cls.prior = [t for d in manifests for t in d["tables"]]

    def test_locked_inputs(self):
        check_group(self, self.cases, datasets.plan, "photos-test", (8, 177, 0, 4))
        ranks = [sha256(("localtable-47:" + Path(t["file"]).stem).encode()).digest() for t in self.cases[1:]]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(sum(len(t["cells"]) - t["headerRows"] for t in self.cases), 43)
        for i, t in enumerate(self.cases, 1):
            check_grid(self, t)
            self.assertEqual((t["key"], t["part"], t["capture"]), (f"photo47-{i:03d}", "test", "paper"))
            self.assertEqual(t["collection"], "TabRecSet")
            self.assertEqual(t["directory"], "english_all-line" if i == 1 else "chinese_all-line")
            self.assertEqual(t["headerRows"], 1)
            self.assertEqual(t["labelColumns"], 1)
            body = t["cells"][t["headerRows"]:]
            self.assertGreaterEqual(len(body), 4)
            self.assertEqual(len(targets(t)), len(body) * (len(body[0]) - t["labelColumns"]))

    def test_source_identity(self):
        self.assertEqual(len(self.prior), 1512)
        check_overlap(self, self.prior, self.cases)
        photos = [t for t in self.prior if "file" in t]
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 1060, field)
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
                     "geometry45/datasets", "alignment46/datasets"]
            for root in roots:
                pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
                for path in (self.prior_root / root).glob(pattern):
                    images.extend(json.loads(path.read_bytes()).values())
                    ref = path.with_name("references.json")
                    if ref.is_file():
                        prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                     if "headerRows" in t)
            self.assertEqual((len(images), len(set(images)), len(prior)), (6051, 6051, 5540))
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
        # Both independent readings corrected the source annotation in this cell.
        self.assertEqual((rows[1][8][0], rows[1][0][5], rows[1][8][5]), ("B.Com (H)", "ST", "86"))
        people, awards = zip(*(numbers(row[1:]) for row in rows[2][1:]), strict=True)
        self.assertEqual((sum(people), sum(awards)), (10, 330))
        self.assertEqual([row[0] for row in rows[3][-4:]], [""] * 4)
        units, shares = zip(*(numbers(row[1:]) for row in rows[4][1:]), strict=True)
        self.assertEqual(sum(shares[:-1]), shares[-1])
        self.assertEqual(sum(units[:-1]) - units[-1], Decimal("0.2"))  # Preserve printed rounding.
        for i in (5, 6):
            for column in zip(*(numbers(row[1:]) for row in rows[i][1:]), strict=True):
                self.assertEqual(sum(column[:-1]), column[-1])
        for row in rows[7][1:]:
            played, won, drawn, lost, points = numbers(row[1:])
            self.assertEqual(played, won + drawn + lost)
            self.assertEqual(3 * won + 2 * drawn + lost, points)
        for row in rows[8][1:]:
            values = numbers(row[1:])
            self.assertEqual(len({b - a for a, b in zip(values, values[1:])}), 1)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--prior-root":
        PhotoTests.prior_root = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
