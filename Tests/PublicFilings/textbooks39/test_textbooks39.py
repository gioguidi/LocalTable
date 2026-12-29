"""Audit crop metadata, the optional source PDFs, and the reconstructed teaching references."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, numeric_rows, read_manifests, targets
    from photo_source import digest
    from textbooks28.test_textbooks28 import single_amount_rows
    from textbooks35.test_textbooks35 import relative_amounts
    from textbooks39.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


def candidate_pages(pdf):
    """Repeat the page screen on the pinned text layer, without OCR."""
    layout = subprocess.run(
        ["pdftotext", "-layout", pdf, "-"], check=True, stdout=subprocess.PIPE, timeout=120
    ).stdout.decode("utf-8")
    numeric = re.compile(r"[-−–(£$,0-9. ]*[0-9][0-9,. %)]*")
    pages = []
    for page, text in enumerate(layout.split("\f"), 1):
        hits = []
        for i, line in enumerate(text.splitlines()):
            fields = re.split("  +", line.strip())
            if len(fields) >= 2 and any(numeric.fullmatch(field) for field in fields):
                hits.append(i)
                if len(hits) >= 4 and i - hits[-4] < 9:
                    pages.append(page)
                    break
    return pages


class TextbookTests(unittest.TestCase):
    work = prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 39)),
                                      *(f"textbooks{i}" for i in range(26, 39)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_seeded_selection(self):
        self.assertEqual(self.data["seed"], 39)
        self.assertEqual({t["part"] for t in self.cases}, {"test"})
        books = self.data["books"]
        self.assertEqual((len(books), len(self.cases)), (17, 20))
        self.assertEqual(sum(len(b["candidatePages"]) for b in books.values()), 119)
        self.assertEqual(sum(len(b["skipped"]) for b in books.values()), 7)
        for key, book in self.data["books"].items():
            candidates = book["candidatePages"].copy()
            self.assertEqual(candidates, sorted(set(candidates)))
            if self.sources is not None:
                pdf = self.sources.resolve() / book["file"]
                self.assertEqual(digest(pdf), book["sha256"], key)
                self.assertEqual(candidate_pages(pdf), candidates, key)
            random.Random(self.data["seed"]).shuffle(candidates)
            selected = [t["page"] for t in self.cases if t["book"] == key]
            self.assertIn(len(selected), (1, 2))
            skipped = set(map(int, book["skipped"]))
            reviewed = candidates[:len(selected) + len(skipped)]
            self.assertTrue(skipped.issubset(reviewed))
            self.assertEqual([p for p in reviewed if p not in skipped], selected, key)

    def test_locators(self):
        grids = []
        for t in self.cases:
            self.assertNotIn("cells", t)
            self.assertEqual(t["dpi"], 144)
            self.assertGreater(t["page"], 0)
            self.assertTrue(all(v >= 0 for v in t["crop"]))
            lines = t["words"]
            self.assertEqual(t["continuations"], [])
            indices = [i for row in lines for cell in row for i in cell]
            self.assertEqual(len(indices), len(set(indices)))
            self.assertGreaterEqual(min(indices), 0)
            self.assertTrue(all(len(row) == len(lines[0]) for row in lines))
            empty = [i for i, row in enumerate(lines)
                     if i >= t["headerRows"] and not any(row[t["labelColumns"]:])]
            self.assertEqual(sorted(t["sections"] + t.get("blankDataRows", [])), empty, t["key"])
            grids.extend(lines)
        self.assertEqual(Counter(t["headerRows"] for t in self.cases), {0: 2, 1: 8, 2: 8, 3: 2})
        cells = [c for r in grids for c in r]
        self.assertEqual((len(grids), len(cells), cells.count([])), (176, 649, 66))

    def test_new_sources_and_crops(self):
        self.assertEqual(len(self.prior), 1836)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 152, field)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1856, field)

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
            self.assertEqual(len(grids), 1408)
            return grids
        # Check only input manifests and references. Historical output reports are irrelevant.
        roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                 "accuracy-27/datasets", "accuracy-28/datasets", "accuracy-28/replication",
                 "accuracy-29/datasets", "accuracy-210/datasets", "accuracy-210/replication",
                 "accuracy-211/datasets", "accuracy-212/datasets", "accuracy-213/datasets",
                 "accuracy-214/datasets", "accuracy-215/datasets"]
        images, prior = [], []
        for root in roots:
            pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
            for path in (self.prior_root / root).glob(pattern):
                images.extend(json.loads(path.read_bytes()).values())
                ref = path.with_name("references.json")
                if ref.is_file():
                    prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                 if "headerRows" in t)
        self.assertEqual((len(images), len(prior)), (5210, 4699))
        self.assertFalse(set(images).intersection(t["png"] for t in self.cases))
        self.assertFalse({t["source"] for t in prior}.intersection(
            b["url"] for b in self.data["books"].values()))
        return prior

    def check_references(self, cases):
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (303, 58, 8))
        # Keep visible financial amounts outside the scorer's grammar separate from blanks.
        text = [c for t in cases for row in t["cells"][t["headerRows"]:]
                for c in row[t["labelColumns"]:] if amount(c) is None]
        unscored = [c for c in text if any(ch.isdigit() for ch in c)]
        self.assertEqual(Counter(c[0] for c in unscored), {"R": 16, "£": 15, "0": 4})
        self.assertEqual(Counter(c for c in text if c not in unscored),
                         {"": 37, "?": 1, "-": 1, "—": 4, "(i)": 3, "(ii)": 3, "(iii)": 3})
        prior = self.earlier_grids()
        seen = {targets(t) for t in prior}
        scaled = {relative_amounts(seq) for seq in seen}
        rows = [(t["key"], numeric_rows(t), single_amount_rows(t)) for t in prior]
        for t in cases:
            check_grid(self, t)
            seq, many, one = targets(t), numeric_rows(t), single_amount_rows(t)
            self.assertFalse(seq in seen, t["key"])
            ratio = relative_amounts(seq)
            self.assertIsNotNone(ratio, t["key"])
            self.assertFalse(ratio in scaled, t["key"])
            scaled.add(ratio)
            for key, old_many, old_one in rows:
                self.assertLess(len(many & old_many), max(2, .65 * min(len(many), len(old_many))),
                                (key, t["key"]))
                self.assertLess(len(one & old_one), 2, (key, t["key"]))
            seen.add(seq)
            rows.append((t["key"], many, one))

    def check_printed_values(self, refs):
        def grid(n):
            return refs[f"textbook39-{n:03d}"]["cells"]

        def value(cell):
            return amount(cell.lstrip("£R").replace("·", "."))[0]

        def columns(n):
            return list(zip(*grid(n)))[1:]

        fees, variable, margin, fixed, profit = map(value, columns(1)[0][1:])
        self.assertEqual((fees - variable, margin - fixed), (margin, profit))
        self.assertEqual(grid(2)[0][1:], ["January", "February", "March"])
        for month, col in enumerate(columns(2), 1):
            receipts, payments = value(col[4]), value(col[16])
            self.assertEqual(sum(map(value, col[2:4])), receipts)
            self.assertEqual(sum(value(c) for c in col[6:16] if c), payments)
            # March prints 5,600. Receipts less payments and the balance movement both give 5,650.
            self.assertEqual(value(col[19]) - value(col[18]), receipts - payments)
            self.assertEqual(receipts - payments - value(col[17]), 50 if month == 3 else 0)
        self.assertEqual(grid(2)[17][3], "5 600")
        self.assertEqual(grid(3)[3][1:], ["£12", "£15"])
        for row in grid(4)[1:]:
            self.assertEqual(sum(value(c) for c in row[1:-1] if c != "—"), value(row[-1]))
        self.assertEqual(grid(5)[0][1:], ["28 Feb. 2025", "29 Feb. 2024"])
        self.assertEqual(grid(5)[2][1], "0")
        self.assertEqual(grid(6)[1][1:], ["Quantity", "Per unit", "Total"])
        self.assertEqual(grid(6)[2][2:], ["R", "R"])
        self.assertTrue(all(not r[2] for r in grid(6)[3:]))
        self.assertEqual(grid(7)[0][1:], ["2023", "2022"])
        for col in columns(7):
            self.assertEqual(value(col[5]) + value(col[6]), value(col[4]))
            self.assertEqual(value(col[7]) + value(col[8]), value(col[9]))
        self.assertEqual(grid(8)[0][1:], ["JUNE 2023", "JULY 2023"])
        self.assertEqual(grid(9)[0][1:], ["MAY 2024", "JUNE 2024"])
        self.assertEqual(grid(10)[0][1:], ["VEHICLES", "EQUIPMENT"])
        self.assertEqual(grid(11)[1][1:], ["2025", "2024"] * 2)
        for col in columns(11):
            sales, gross, price, cost, available, sold, markup = map(value, col[2:])
            self.assertLessEqual(sold, available)
            self.assertEqual(price * sold, sales)
            self.assertEqual((price - cost) * sold, gross)
            self.assertEqual(cost * (1 + markup), price)
        self.assertEqual(grid(12)[1][1:], ["$", "$"])
        self.assertEqual(grid(14)[0], ["date", "quantity", "unit cost"])
        self.assertEqual(grid(15)[0], ["Year", "Discount factor"])
        self.assertTrue(all(row[1].startswith("$") for row in grid(16)))
        self.assertEqual(grid(17)[4][0], "Fixed costs ($000)")
        self.assertEqual(grid(18)[1][1:], ["2013", "2012"] * 2)
        self.assertEqual(grid(18)[2][1:], ["$’000"] * 4)
        for col in columns(18):
            self.assertEqual(sum(map(value, col[3:7])), value(col[7]))
            self.assertEqual(sum(map(value, col[7:10])), value(col[10]))
        for col in columns(19):
            self.assertEqual(sum(map(value, col[2:7])), value(col[7]))
            self.assertEqual(value(col[2]) * value(col[8]), value(col[9]))
            self.assertEqual(value(col[7]) * value(col[8]), value(col[10]))
        self.assertEqual(grid(20)[1][1:], ["$000"] * 4)
        for col in columns(20):
            self.assertEqual(sum(map(value, col[6:9])), value(col[9]))
            self.assertEqual(round(value(col[11]) * value(col[12])), value(col[13]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path, help="Recompute candidate pages using the pinned PDFs")
    args, remainder = parser.parse_known_args()
    if args.prior and not args.work:
        parser.error("--prior requires --work")
    TextbookTests.work = args.work
    TextbookTests.sources = args.sources
    TextbookTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
