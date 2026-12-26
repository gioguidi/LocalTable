"""Verify the frozen public locators and optionally the local PDFs' reconstructed grids."""
import argparse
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
    from photo_source import digest
    from textbooks28.test_textbooks28 import single_amount_rows
    from textbooks29.rebuild import LOCKS, join_lines, manifest, prepare
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = previous_work = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests("photos22", "photos23", "photos24", "photos25",
                                      "photos26", "textbooks26", "photos27", "textbooks27",
                                      "photos28")
        cls.textbooks28, = read_manifests("textbooks28")
        cls.previous.append(cls.textbooks28)
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_blind_sample(self):
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        self.assertEqual(Counter(t["book"] for t in self.cases),
                         dict(inv=8, risk=9, bank=6, intl=6, mao=2, acf=5, mix=4))
        self.assertEqual(len({(t["book"], t["page"]) for t in self.cases}), 40)
        self.assertEqual(sum(bool(t["continuations"]) for t in self.cases), 12)
        self.assertEqual(sum(t["headerRows"] > 1 for t in self.cases), 4)
        self.assertEqual(sum(bool(t["sections"]) for t in self.cases), 5)

    def test_geometry_and_word_locations(self):
        filled = blank = 0
        for t in self.cases:
            with self.subTest(case=t["key"]):
                self.assertNotIn("cells", t)
                x, y, w, h = t["crop"]
                self.assertTrue(min(x, y) >= 0 and min(w, h) > 0 and t["page"] > 0)
                self.assertEqual(t["dpi"], 216 if t["book"] in {"acf", "mix"} else 144)
                lines = t["words"]
                self.assertTrue(all(len(row) == len(lines[0]) for row in lines))
                indices = [i for row in lines for cell in row for i in cell]
                self.assertTrue(all(isinstance(i, int) and i >= 0 for i in indices))
                self.assertEqual(len(set(indices)), len(indices))
                wraps = t["continuations"]
                self.assertEqual(wraps, sorted(set(wraps)))
                self.assertTrue(all(0 < i < len(lines) for i in wraps))
                # Exercise the merge without requiring copyrighted text.
                grid = join_lines([["x" if c else "" for c in r] for r in lines], wraps)
                self.assertTrue(0 <= t["headerRows"] < len(grid))
                self.assertTrue(0 <= t["labelColumns"] < len(grid[0]))
                self.assertTrue(all(t["headerRows"] <= s < len(grid) for s in t["sections"]))
                filled += sum(bool(c) for r in grid for c in r)
                blank += sum(not c for r in grid for c in r)
        self.assertEqual((filled, blank), (1502, 109))

    def test_new_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1270)
        sources = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in sources}), 33, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1310, field)

    def test_wrong_edition_rejected_before_render(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "inv.pdf").touch()
            with self.assertRaisesRegex(ValueError, "Source changed"):
                prepare("textbook-test", folder, folder / "out")
            self.assertFalse((folder / "out").exists())

    def test_pinned_inputs(self):
        hashes = {t["key"] + ".png": t["png"] for t in self.cases}
        images = (json.dumps(hashes, indent=2) + "\n").encode()
        lock = f"{sha256(images).hexdigest()}  images.json\n{self.data['referencesSha256']}  references.json\n"
        lock += "".join(f"{hashes[name]}  images/{name}\n" for name in sorted(hashes))
        self.assertEqual(sha256(lock.encode()).hexdigest(), LOCKS["textbook-test"])
        if self.work is not None:
            self.assertEqual((self.work / "LOCK.sha256").read_bytes(), lock.encode())
            self.assertEqual((self.work / "images.json").read_bytes(), images)
            for name, expected in hashes.items():
                self.assertEqual(digest(self.work / "images" / name), expected)
            self.check_references(self.work / "references.json")

    def check_references(self, path):
        self.assertEqual(digest(path), self.data["referencesSha256"])
        refs = json.loads(path.read_bytes())
        self.assertEqual(len(refs), len(self.cases))
        cases = [dict(t, **refs[t["key"]]) for t in self.cases]
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (979, 140, 129))
        prior = [t for t in self.prior if "cells" in t]
        self.assertEqual(len(prior), 1120)
        if self.previous_work is not None:
            path = self.previous_work / "references.json"
            self.assertEqual(digest(path), self.textbooks28["referencesSha256"])
            grids = json.loads(path.read_bytes())
            prior.extend(dict(t, **grids[t["key"]]) for t in self.textbooks28["tables"])
            self.assertEqual(len(prior), 1270)
        check_overlap(self, prior, cases)
        seen = {t["key"]: single_amount_rows(t) for t in prior}
        for t in cases:
            check_grid(self, t)
            rows = single_amount_rows(t)
            for key, old in seen.items():
                self.assertLess(len(rows & old), 2, (key, t["key"]))
            seen[t["key"]] = rows
        self.check_printed_values(refs)

    def check_printed_values(self, refs):
        # The tax and expense rows include parenthesized negatives.
        for column in list(zip(*refs["textbook29-013"]["cells"]))[1:]:
            before_tax, tax, net = (amount(c)[0] for c in column[-3:])
            self.assertLess(tax, 0)
            self.assertEqual(before_tax + tax, net)
        for row in refs["textbook29-032"]["cells"][1:]:
            values = [amount(c)[0] for c in row[1:]]
            self.assertEqual(sum(values[:-1]), values[-1])
        # Preserve the two one-unit differences in the source.
        differences = []
        for row in refs["textbook29-038"]["cells"][1:]:
            base, benefit, cost, printed = (amount(c)[0] for c in row[-4:])
            differences.append(printed - (base + benefit - cost))
        self.assertEqual(differences, [1, 0, 0, 0, 0, 0, 0, 0, 1, 0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--textbooks28", type=Path)
    args, remainder = parser.parse_known_args()
    if args.textbooks28 and not args.work:
        parser.error("--textbooks28 requires --work")
    TextbookTests.work = args.work
    TextbookTests.previous_work = args.textbooks28
    unittest.main(argv=[sys.argv[0], *remainder])
