"""Verify publication metadata offline and, with --work, the reconstructed reference grids."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, check_overlap, read_manifests, targets
    from photo_source import PinnedSets, digest
    from textbooks28.rebuild import LOCKS, MANIFESTS, prepare
finally:
    sys.path.pop(0)


def single_amount_rows(case):
    """Catch repeated labeled amounts missed by the multi-number row check."""
    rows = set()
    for row in case["cells"][case["headerRows"]:]:
        label = "".join(c for c in row[0].lower() if c.isalpha())
        values = [n for c in row[1:] if (n := amount(c)) is not None]
        if len(label) >= 3 and len(values) == 1:
            rows.add((label, values[0]))
    return rows


class TextbookTests(unittest.TestCase):
    work = None

    @classmethod
    def setUpClass(cls):
        cls.data = PinnedSets(HERE, MANIFESTS, LOCKS).manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests("photos22", "photos23", "photos24", "photos25",
                                      "photos26", "textbooks26", "photos27", "textbooks27")
        cls.prior = [t for data in cls.previous for t in data["tables"]]

    def test_one_table_per_page(self):
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        self.assertEqual(Counter(t["book"] for t in self.cases),
                         {"ann": 40, "pit": 15, "bus": 26, "ma": 32, "fin": 30, "world": 7})
        self.assertEqual(len({(t["book"], t["page"]) for t in self.cases}), 150)
        self.assertEqual(sum(not t["headerRows"] for t in self.cases), 46)

    def test_crop_and_reference_locators(self):
        filled = blank = 0
        for t in self.cases:
            with self.subTest(case=t["key"]):
                self.assertNotIn("cells", t)
                self.assertTrue(t["dpi"] == 144 and t["page"] > 0)
                x, y, w, h = t["crop"]
                self.assertTrue(min(x, y) >= 0 and min(w, h) > 0)
                grid = t["words"]
                self.assertTrue(0 <= t["headerRows"] < len(grid))
                self.assertTrue(0 <= t["labelColumns"] < len(grid[0]))
                self.assertTrue(all(len(row) == len(grid[0]) for row in grid))
                indices = [i for row in grid for cell in row for i in cell]
                self.assertTrue(all(isinstance(i, int) and i >= 0 for i in indices))
                self.assertEqual(len(indices), len(set(indices)))
                filled += sum(bool(cell) for row in grid for cell in row)
                blank += sum(not cell for row in grid for cell in row)
        self.assertEqual((filled, blank), (3015, 47))

    def test_new_books_and_images(self):
        self.assertEqual(len(self.prior), 970)
        sources = [b for data in self.previous for b in data.get("books", {}).values()]
        sources.extend(self.data["books"].values())
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in sources}), 26, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1120, field)

    def test_wrong_edition_rejected_before_render(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "ann.pdf").touch()
            with self.assertRaisesRegex(ValueError, "Source changed"):
                prepare("textbook-test", folder, folder / "out")
            self.assertFalse((folder / "out").exists())

    def test_pinned_lock(self):
        hashes = {t["key"] + ".png": t["png"] for t in self.cases}
        images = (json.dumps(hashes, indent=2) + "\n").encode()
        lock = f"{sha256(images).hexdigest()}  images.json\n{self.data['referencesSha256']}  references.json\n"
        lock += "".join(f"{hashes[name]}  images/{name}\n" for name in sorted(hashes))
        self.assertEqual(sha256(lock.encode()).hexdigest(), LOCKS["textbook-test"])
        if self.work is not None:
            self.assertEqual((self.work / "LOCK.sha256").read_bytes(), lock.encode())
            self.assertEqual((self.work / "images.json").read_bytes(), images)
            self.check_references(self.work / "references.json")

    def check_references(self, path):
        self.assertEqual(digest(path), self.data["referencesSha256"])
        refs = json.loads(path.read_bytes())
        cases = [dict(t, **refs[t["key"]]) for t in self.cases]
        self.assertEqual(len(refs), len(cases))
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (1892, 109, 249))
        check_overlap(self, self.prior, cases)
        seen = {t["key"]: single_amount_rows(t) for t in self.prior}
        for t in cases:
            check_grid(self, t)
            rows = single_amount_rows(t)
            for key, old in seen.items():
                self.assertLess(len(rows & old), 2, (key, t["key"]))
            seen[t["key"]] = rows


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--work":
        TextbookTests.work = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
