"""Audit the teaching set and, with --work, the reconstructed textbook references."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, numeric_rows, read_manifests, targets
    from photo_source import digest
    from textbooks28.test_textbooks28 import single_amount_rows
    from textbooks29.rebuild import join_lines
    from textbooks35.test_textbooks35 import relative_amounts
    from textbooks36.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = prior_root = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 36)),
                                      *(f"textbooks{i}" for i in range(26, 36)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_seeded_selection(self):
        self.assertEqual(self.data["seed"], 36)
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        self.assertEqual(Counter(t["book"] for t in self.cases),
                         dict(sqa=3, nz=2, nzh=2, ut=2, ind=1, acca=1,
                              gateway=3, nzc=1, nzs=1, za=2, cer=1, nzm=1))
        books = self.data["books"].values()
        self.assertEqual(sum(len(b["candidatePages"]) for b in books), 42)
        self.assertEqual(sum(len(b["skipped"]) for b in books), 2)
        for key, book in self.data["books"].items():
            candidates = book["candidatePages"].copy()
            self.assertEqual(candidates, sorted(set(candidates)))
            random.Random(self.data["seed"]).shuffle(candidates)
            selected = [t["page"] for t in self.cases if t["book"] == key]
            skipped = set(map(int, book["skipped"]))
            reviewed = candidates[:len(selected) + len(skipped)]
            self.assertTrue(skipped.issubset(reviewed))
            self.assertEqual([p for p in reviewed if p not in skipped], selected, key)

    def test_locators(self):
        filled = blank = 0
        for t in self.cases:
            with self.subTest(case=t["key"]):
                self.assertNotIn("cells", t)
                x, y, w, h = t["crop"]
                self.assertTrue(min(x, y) >= 0 and min(w, h) > 0 and t["page"] > 0)
                self.assertEqual(t["dpi"], 144)
                lines = t["words"]
                self.assertTrue(all(len(row) == len(lines[0]) for row in lines))
                indices = [i for row in lines for cell in row for i in cell]
                self.assertTrue(all(isinstance(i, int) and i >= 0 for i in indices))
                self.assertEqual(len(set(indices)), len(indices))
                wraps = t["continuations"]
                self.assertEqual(wraps, sorted(set(wraps)))
                self.assertTrue(all(0 < i < len(lines) for i in wraps))
                grid = join_lines([["x" if c else "" for c in r] for r in lines], wraps)
                self.assertTrue(0 <= t["headerRows"] < len(grid))
                self.assertTrue(0 <= t["labelColumns"] < len(grid[0]))
                self.assertEqual(t["sections"], sorted(set(t["sections"])))
                self.assertTrue(all(t["headerRows"] <= s < len(grid) for s in t["sections"]))
                filled += sum(bool(c) for r in grid for c in r)
                blank += sum(not c for r in grid for c in r)
        self.assertEqual((filled, blank), (511, 110))
        self.assertEqual(sum(len(t["words"]) - len(t["continuations"]) for t in self.cases), 204)
        self.assertEqual(sum(t["headerRows"] == 0 for t in self.cases), 3)
        self.assertEqual(sum(bool(t["continuations"]) for t in self.cases), 3)
        self.assertEqual(sum(t["headerRows"] > 1 for t in self.cases), 4)
        self.assertEqual(sum(bool(t["sections"]) for t in self.cases), 5)

    def test_new_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1716)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 105, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1736, field)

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
            path = self.work / "references.json"
            self.assertEqual(digest(path), self.data["referencesSha256"])
            refs = json.loads(path.read_bytes())
            self.assertEqual(set(refs), {t["key"] for t in self.cases})
            cases = [dict(t, **refs[t["key"]]) for t in self.cases]
            self.check_references(cases)
            self.check_printed_values(refs)

    def earlier_grids(self):
        if self.prior_root is None:
            grids = [t for t in self.prior if "cells" in t]
            self.assertEqual(len(grids), 1348)
            return grids
        # Check only input manifests and references. Historical output reports are irrelevant.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets", "accuracy-210/datasets", "accuracy-210/replication",
                 "accuracy-211/datasets", "accuracy-212/datasets"]
        images, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                images.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in t)
        self.assertEqual((len(images), len(prior)), (4850, 4339))
        self.assertFalse(set(images).intersection(t["png"] for t in self.cases))
        self.assertFalse({t["source"] for t in prior}.intersection(
            b["url"] for b in self.data["books"].values()))
        return prior

    def check_references(self, cases):
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (263, 16, 2))
        body = [c for t in cases for row in t["cells"][t["headerRows"]:]
                for c in row[t["labelColumns"]:]]
        self.assertEqual((len(body), body.count(""), body.count("–")), (371, 90, 3))
        values = [c for c in body if amount(c) is not None]
        self.assertEqual(sum(bool(re.search(r"\d,\d{3}", c)) for c in values), 77)
        self.assertEqual(sum(bool(re.search(r"\d \d{3}", c)) for c in values), 100)
        self.assertEqual(sum("$" in c for c in values), 46)
        # Check the printed sign separately from the scorer's numeric conversion.
        self.assertEqual(Counter(c.lstrip("$ ")[0] for c in values if amount(c)[0] < 0),
                         {"(": 13, "-": 3})
        for cell, (value, _) in zip(values, numbers, strict=True):
            self.assertEqual(value < 0, cell.lstrip("$ ").startswith(("(", "-", "–")), cell)
        prior = self.earlier_grids()
        seen = {targets(t) for t in prior}
        scaled = {relative_amounts(seq) for seq in seen}
        rows = [(t["key"], numeric_rows(t), single_amount_rows(t)) for t in prior]
        for t in cases:
            check_grid(self, t)
            seq, many, one = targets(t), numeric_rows(t), single_amount_rows(t)
            self.assertNotIn(seq, seen)
            ratio = relative_amounts(seq)
            self.assertIsNotNone(ratio, t["key"])
            self.assertNotIn(ratio, scaled, t["key"])
            scaled.add(ratio)
            for key, old_many, old_one in rows:
                self.assertLess(len(many & old_many), max(2, .65 * min(len(many), len(old_many))),
                                (key, t["key"]))
                self.assertLess(len(one & old_one), 2, (key, t["key"]))
            seen.add(seq)
            rows.append((t["key"], many, one))

    def check_printed_values(self, refs):
        def grid(n):
            return refs[f"textbook36-{n:03d}"]["cells"]

        def value(cell):
            return amount(cell)[0]

        for column in list(zip(*grid(1)))[1:]:
            self.assertEqual(sum(value(v) for v in column[2:-1]), value(column[-1]))
        self.assertEqual([r[1] for r in grid(3)[-2:]], ["20%", "60%"])
        for column in list(zip(*grid(4)))[1:]:
            sales, costs, gross, distribution, admin, finance, overhead, net = map(value, column[2:])
            self.assertEqual(sales - costs, gross)
            self.assertEqual(distribution + admin + finance, overhead)
            self.assertEqual(gross - overhead, net)
        self.assertEqual(value(grid(4)[-1][-1]), -3562)
        for start in (3, 7):
            block = grid(7)[start:start + 3]
            for row in block:
                self.assertEqual(value(row[1]) + value(row[2]), value(row[3]))
            for column in list(zip(*block))[1:]:
                self.assertEqual(value(column[0]) + value(column[1]), value(column[2]))
        self.assertEqual(grid(8)[3][2:], ["", "", ""])
        self.assertEqual(value(grid(8)[-1][1]), -31000)
        self.assertEqual(grid(10)[-1][-1], "None")
        # A second PDF extractor omitted one trailing zero from the first sales amount.
        statement = grid(12)
        self.assertEqual(value(statement[0][-1]), 50000)
        self.assertEqual(value(statement[0][-1]) - value(statement[1][-1]), value(statement[2][-1]))
        self.assertEqual(value(statement[2][-1]) - value(statement[-2][-1]), value(statement[-1][-1]))
        self.assertEqual(value(statement[-1][-1]), -10000)
        # Keep the printed variable-cost subtotal even though the components sum to 25.
        components = [value(r[-1]) for r in grid(13)]
        self.assertEqual(sum(components[:3]) - components[3], 10)
        self.assertEqual(sum(components[3:5]), components[5])
        self.assertEqual(sum(value(r[-1]) for r in grid(15)[1:-1]), value(grid(15)[-1][-1]))
        for column in list(zip(*grid(16)))[1:]:
            self.assertEqual(sum(map(value, column[2:4])), value(column[4]))
            self.assertEqual(sum(map(value, column[6:11])), value(column[11]))
            self.assertEqual(value(column[4]) - value(column[11]), value(column[12]))
        self.assertEqual(grid(17)[-1], grid(17)[-2])
        self.assertTrue(all(r[1].endswith(" m") and amount(r[1]) is None for r in grid(18)[1:]))
        self.assertEqual(grid(18)[-1][-1], "?")
        for column in list(zip(*grid(19)))[1:]:
            self.assertEqual(sum(map(value, column[1:-1])), value(column[-1]))
        invoice = grid(20)
        self.assertEqual(refs["textbook36-020"]["labelColumns"], 0)
        self.assertEqual(value(invoice[1][0]) * value(invoice[1][-2]), value(invoice[1][-1]))
        self.assertEqual(value(invoice[2][-1]) + value(invoice[3][-1]), value(invoice[4][-1]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--prior", type=Path)
    args, remainder = parser.parse_known_args()
    if args.prior and not args.work:
        parser.error("--prior requires --work")
    TextbookTests.work = args.work
    TextbookTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
