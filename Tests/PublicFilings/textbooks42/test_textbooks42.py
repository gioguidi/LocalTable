"""Audit the pilot metadata and optionally the public source files without OCR."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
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
    from textbooks39.test_textbooks39 import candidate_pages
    from textbooks42.rebuild import LOCKS, manifest
finally:
    sys.path.pop(0)


class TextbookTests(unittest.TestCase):
    work = prior_root = sources = None

    @classmethod
    def setUpClass(cls):
        cls.data = manifest("textbook")
        cls.cases = cls.data["tables"]
        cls.books = cls.data["books"]
        cls.previous = read_manifests(*(f"photos{i}" for i in range(22, 42)),
                                      *(f"textbooks{i}" for i in range(26, 42)))
        cls.prior = [t for d in cls.previous for t in d["tables"]]

    def test_selection(self):
        self.assertEqual(len(self.books), 8)
        self.assertEqual(Counter(t["book"] for t in self.cases), dict.fromkeys(self.books, 1))
        self.assertEqual(sum(len(b["candidatePages"]) for b in self.books.values()), 52)
        for t in self.cases:
            book = self.books[t["book"]]
            pages = book["candidatePages"].copy()
            self.assertEqual(sorted(set(pages)), pages)
            if self.sources:
                pdf = self.sources / book["file"]
                self.assertEqual(digest(pdf), book["sha256"])
                self.assertEqual(candidate_pages(pdf), pages)
            self.assertIn(t["page"], pages)
        layout = Counter((len(t["words"][0]), "span" in t) for t in self.cases)
        self.assertEqual((layout[3, True], layout[3, False]), (2, 3))

    def test_new_documents(self):
        self.assertEqual(len(self.prior), 1892)
        books = [b for d in self.previous + [self.data] for b in d.get("books", {}).values()]
        for field in ("sha256", "url"):
            self.assertEqual(len({b[field] for b in books}), 176)
        for field in ("key", "png"):
            self.assertEqual(len({t[field] for t in self.prior + self.cases}), 1900)

    def test_locators(self):
        for t in self.cases:
            self.assertNotIn("cells", t)
            self.assertEqual((t["part"], t["dpi"]), ("test", 144))
            self.assertTrue(min(t["crop"]) > 0)
            rows = t["words"]
            self.assertTrue(all(len(r) == len(rows[0]) for r in rows))
            used = [i for r in rows for c in r for i in c]
            self.assertEqual(len(set(used)), len(used))
            self.assertGreaterEqual(min(used), 0)
            if "span" in t:
                self.assertEqual(t["span"], [0, 0, len(rows[0])])
                self.assertFalse(any(rows[0][1:]))
            self.assertTrue(all(0 < i < len(rows) for i in t["continuations"]))

    def test_inputs(self):
        hashes = {t["key"] + ".png": t["png"] for t in self.cases}
        images = (json.dumps(hashes, indent=2) + "\n").encode()
        lock = f"{sha256(images).hexdigest()}  images.json\n{self.data['referencesSha256']}  references.json\n"
        lock += "".join(f"{hashes[name]}  images/{name}\n" for name in sorted(hashes))
        self.assertEqual(sha256(lock.encode()).hexdigest(), LOCKS["textbook-test"])
        if not self.work:
            return
        self.assertEqual((self.work / "LOCK.sha256").read_text(), lock)
        for line in lock.splitlines():
            expected, path = line.split("  ")
            self.assertEqual(digest(self.work / path), expected)
        refs = json.loads((self.work / "references.json").read_bytes())
        self.assertEqual(set(refs), {t["key"] for t in self.cases})
        cases = [dict(t, **refs[t["key"]]) for t in self.cases]
        for t in cases:
            check_grid(self, t)
            self.assertEqual([i for i, row in enumerate(t["cells"])
                              if i >= t["headerRows"] and not any(row[t["labelColumns"]:])],
                             sorted(t["sections"] + t.get("blankDataRows", [])))
        numbers = [n for t in cases for n in targets(t)]
        self.assertEqual((len(numbers), sum(n < 0 for n, _ in numbers),
                          sum(p for _, p in numbers)), (171, 28, 0))
        other = [cell for t in cases for row in t["cells"][t["headerRows"]:]
                 for cell in row[t["labelColumns"]:] if cell and amount(cell) is None]
        self.assertEqual(sum("·" in c for c in other), 9)
        self.assertEqual(Counter(c for c in other if "·" not in c), {
            "–": 9, "-": 1, "?": 4, "nil": 2, "Yes": 1, "No": 1,
            "11 800 (Cr)": 1, "2 400 (Dr)": 1,
        })
        self.check_print(cases)
        self.check_overlap(cases)

    def check_print(self, cases):
        def n(text):
            return amount(text.replace("·", "."))[0]

        atlas, triage, plant, options, balance, equity, flows, forecast = [
            t["cells"] for t in cases]
        self.assertTrue(atlas[0][0].endswith("31 March 2013"))
        self.assertEqual(atlas[8][-1], atlas[-1][-1])
        self.assertEqual(triage[0][1:], ["$’000", "$’000"])
        self.assertEqual(triage[7][-1], triage[-1][-1])
        self.assertEqual(plant[0][1:], ["Item A", "Item B"])
        for col in list(zip(*plant))[1:]:
            self.assertEqual(n(col[5]) + n(col[6]), n(col[7]))
        self.assertEqual(options[1][1:], ["94·50", "95·00"])
        for col in list(zip(*options))[1:]:
            self.assertEqual(sum(n(c) for c in col[5:10] if c), n(col[10]))
        self.assertEqual(balance[0][1:], ["2017", "2016"])
        self.assertEqual(balance[1][1:], ["(R)", "(R)"])
        for col in list(zip(*equity))[1:]:
            self.assertEqual(sum(n(c) for c in col[5:9] if c != "–"), n(col[9]))
        for col in list(zip(*flows))[1:]:
            self.assertEqual(sum(n(c) for c in col[8:11] if c), n(col[11]))
            self.assertEqual(round(n(col[11]) * n(col[12])), n(col[13]))
        self.assertEqual(forecast[1][0], "(Amounts in $ 000s)")
        for col in list(zip(*forecast))[1:]:
            self.assertEqual(n(col[3]) + n(col[4]), n(col[5]))
            self.assertEqual(n(col[9]) + n(col[12]), n(col[5]))
            self.assertEqual(col[5], col[13])

    def check_overlap(self, cases):
        prior = [t for t in self.prior if "cells" in t]
        if self.prior_root:
            prior, images = [], []
            roots = ["2.2.0/release", *(f"2.{i}.0/datasets" for i in range(3, 8)),
                     *(f"accuracy-2{i}/datasets" for i in range(7, 17)),
                     "accuracy-28/replication", "accuracy-210/replication", "architecture-30/datasets",
                     "body-grid/datasets"]
            for root in roots:
                pattern = "*/images.json" if root.endswith("/release") else "*-*/images.json"
                for path in (self.prior_root / root).glob(pattern):
                    images.extend(json.loads(path.read_bytes()).values())
                    ref = path.with_name("references.json")
                    if ref.is_file():
                        prior.extend(dict(key=k, **t) for k, t in json.loads(ref.read_bytes()).items()
                                     if "headerRows" in t)
            self.assertEqual((len(images), len(prior)), (5408, 4897))
            self.assertFalse(set(images).intersection(t["png"] for t in cases))
            self.assertFalse({t["source"] for t in prior}.intersection(t["source"] for t in cases))
        seen = {targets(t) for t in prior}
        scaled = {relative_amounts(seq) for seq in seen}
        rows = [(t["key"], numeric_rows(t), single_amount_rows(t)) for t in prior]
        for t in cases:
            seq, many, one = targets(t), numeric_rows(t), single_amount_rows(t)
            self.assertFalse(seq in seen, t["key"])
            ratio = relative_amounts(seq)
            self.assertIsNotNone(ratio)
            self.assertFalse(ratio in scaled, t["key"])
            for key, old_many, old_one in rows:
                self.assertLess(len(many & old_many), max(2, .65 * min(len(many), len(old_many))),
                                (key, t["key"]))
                self.assertLess(len(one & old_one), 2, (key, t["key"]))
            seen.add(seq)
            scaled.add(ratio)
            rows.append((t["key"], many, one))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--sources", type=Path)
    args, remainder = parser.parse_known_args()
    if args.prior and not args.work:
        parser.error("--prior requires --work")
    TextbookTests.work = args.work
    TextbookTests.sources = args.sources
    TextbookTests.prior_root = args.prior
    unittest.main(argv=[sys.argv[0], *remainder])
