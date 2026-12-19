"""Check both source splits and their reference grids without images or OCR."""
from collections import Counter
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rebuild import manifest, prepare
sys.path.insert(0, str(HERE.parent))
from independent import amount


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.camera = manifest("camera")["tables"] + manifest("camera-final")["tables"]
        cls.education = manifest("education")["tables"] + manifest("education-final")["tables"]
        cls.cases = {t["key"]: t for t in cls.camera + cls.education}

    def test_splits(self):
        self.assertEqual(len(self.cases), 140)
        self.assertEqual(len({t["png"] for t in self.cases.values()}), 140)
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in self.camera}), 70)
        self.assertEqual(len({(t["book"], t["table"]) for t in self.education}), 70)
        for i, t in enumerate(self.camera[:40]):
            self.assertEqual(t["part"], "dev" if i % 5 < 2 else "blind")
        self.assertTrue(all(t["part"] == "final" for t in self.camera[40:]))
        for t in self.education:
            self.assertEqual(t["book"], {"dev": "stats", "blind": "micro", "final": "macro"}[t["part"]])
        for group in (self.camera, self.education):
            self.assertEqual(Counter(t["part"] for t in group), {"dev": 16, "blind": 24, "final": 30})

    def test_grids(self):
        totals, negatives = Counter(), Counter()
        seen = set()
        for case in self.cases.values():
            x, y, w, h = case["crop"]
            self.assertTrue(min(x, y) >= 0 and min(w, h) > 0)
            rows = case["cells"]
            r, c = case["headerRows"], case["labelColumns"]
            self.assertTrue(0 <= r < len(rows) and 0 <= c < len(rows[0]))
            self.assertTrue(all(len(row) == len(rows[0]) for row in rows))
            self.assertTrue(all(isinstance(s, str) for row in rows for s in row))
            numbers = tuple(n for row in rows[r:] for s in row[c:] if (n := amount(s)) is not None)
            self.assertGreaterEqual(len(numbers), 4)
            if case["part"] == "final":
                negatives[case.get("book", "camera")] += sum(n < 0 for n, _ in numbers)
            self.assertNotIn(numbers, seen, case["key"])
            seen.add(numbers)
            totals[case.get("book", "camera"), case["part"]] += len(numbers)
        self.assertEqual(totals, {("camera", "dev"): 168, ("camera", "blind"): 315,
                                  ("stats", "dev"): 239, ("micro", "blind"): 500,
                                  ("camera", "final"): 389, ("macro", "final"): 580})
        self.assertEqual(negatives, {"camera": 5, "macro": 20})

    def test_printed_totals(self):
        for key in ("camera-08", "camera-38", "camera-50", "camera-54", "stats-1-11", "macro-17-1"):
            case = self.cases[key]
            rows = case["cells"][case["headerRows"]:]
            for col in list(zip(*rows))[case["labelColumns"]:]:
                self.assertEqual(sum(amount(s)[0] for s in col[:-1]), amount(col[-1])[0], key)
        for key, offset in (("camera-15", 1), ("micro-7-9", 2)):
            for row in self.cases[key]["cells"][1:]:
                a, b, total = (amount(s)[0] for s in row[offset:offset + 3])
                self.assertEqual(a + b, total, key)

    def test_final_costs_and_savings(self):
        for row in self.cases["camera-69"]["cells"][1:]:
            quantity, price, total = (amount(row[i])[0] for i in (2, 3, 5))
            self.assertEqual(quantity * price, total)
        for key in ("macro-11-2", "macro-11-3"):
            for row in self.cases[key]["cells"][1:]:
                disposable, consumption, savings = (amount(s)[0] for s in row[-3:])
                self.assertEqual(disposable - consumption, savings)

    def test_reject_changed_source_before_rendering(self):
        with TemporaryDirectory() as tmp:
            src = Path(tmp)
            work = src / "prepared"
            for group, filename in (("camera-dev", self.camera[0]["file"]),
                                    ("camera-final", self.camera[40]["file"]),
                                    ("education-final", "macro.pdf")):
                (src / filename).write_bytes(b"incorrect source")
                with self.assertRaisesRegex(ValueError, "Source changed"):
                    prepare(group, src, work)
                self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
