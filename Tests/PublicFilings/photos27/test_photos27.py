"""Check 2.7 photo references and source partitions without images, PyArrow, or OCR."""
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, check_group, check_overlap, read_manifests
    from photos27.rebuild import manifest, plan, prepare
finally:
    sys.path.pop(0)


def original_id(case):
    # TabRecSet sometimes adds a crop number or annotator to a common parent name.
    stem = Path(case["file"]).stem
    segment = re.search(r"_([0-9a-f]{32})_seg", stem)
    if segment:
        return segment[1]
    stem = re.sub(r"_[a-z]{2,3}$", "", stem)
    return re.sub(r"^((?:ia_)?[0-9]+)_[0-9]+$", r"\1", stem)


def numbers(cells):
    return [amount(v)[0] for v in cells if v]


class PhotoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = manifest("photos")
        cls.cases = cls.data["tables"]
        cls.rows = {t["key"]: t["cells"] for t in cls.cases}

    def test_locked_groups(self):
        check_group(self, self.cases, plan, "photos-dev", (40, 490, 10, 21))
        check_group(self, self.cases, plan, "photos-test", (100, 1330, 21, 25))
        self.assertEqual(Counter((t["collection"], t["part"]) for t in self.cases), {
            ("TabRecSet", "dev"): 20, ("TabRecSet", "test"): 50,
            ("CORD", "dev"): 20, ("CORD", "test"): 50,
        })
        for part in ("dev", "test"):
            jobs, meta = plan("photos-" + part)
            refs = json.loads(meta["references.json"])
            for _, t in jobs:
                check_grid(self, t)
                self.assertEqual(t["capture"], "paper")
                self.assertEqual(refs[t["key"]]["source"], t.get("source", self.data["source"]))

    def test_partitions(self):
        tables = [t for t in self.cases if t["collection"] == "TabRecSet"]
        ranks = [hashlib.sha256(("localtable-27:" + Path(t["file"]).stem).encode()).digest() for t in tables]
        self.assertEqual(ranks, sorted(ranks))
        for i, t in enumerate(tables):
            self.assertEqual(t["part"], "dev" if i % 7 < 2 else "test")

        receipts = [t for t in self.cases if t["collection"] == "CORD"]
        self.assertEqual({t["archive"] for t in receipts}, set(self.data["archives"]))
        self.assertEqual(len({(t["archive"], t["row"]) for t in receipts}), len(receipts))
        self.assertEqual(Counter((t["archive"].split("-")[0], t["part"]) for t in receipts),
                         {("validation", "dev"): 20, ("test", "test"): 21, ("train", "test"): 29})
        self.assertEqual(Counter((t["section"], t["part"]) for t in receipts),
                         {("items", "dev"): 11, ("totals", "dev"): 9,
                          ("items", "test"): 30, ("totals", "test"): 20})

    def test_no_reused_source_or_grid(self):
        previous = read_manifests("photos22", "photos23", "photos24", "photos25", "photos26",
                                  "textbooks26", "textbooks27")
        prior = [t for data in previous for t in data["tables"]]
        self.assertEqual(len(prior), 830)
        check_overlap(self, prior, self.cases)
        photos = [t for t in prior if "file" in t]
        self.assertEqual(len(photos), 370)
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 510, field)
        seen = set(map(original_id, photos))
        for t in self.cases:
            self.assertNotIn(original_id(t), seen, t["key"])
            seen.add(original_id(t))

    def test_distinct_from_public_scans_and_filings(self):
        groups = [f"{kind}{v}" for v in range(22, 28) for kind in ("scans", "filings")]
        cases = []
        for data in read_manifests(*groups):
            cases.extend(data.get("cases", []))
            cases.extend(data.get("tables", {}).values())
        self.assertTrue({c["pngSha256"] for c in cases}.isdisjoint(t["png"] for t in self.cases))
        grids = {c.get("gridSha256") for c in cases}
        for t in self.cases:
            raw = json.dumps(t["cells"], ensure_ascii=False, separators=(",", ":")).encode()
            self.assertNotIn(hashlib.sha256(raw).hexdigest(), grids)

    def test_totals_and_item_prices(self):
        for case, start, columns in ((3, 1, (2, 3)), (11, 0, range(6)), (64, 0, (0, 2))):
            for column in columns:
                values = numbers(r[column] for r in self.rows[f"photo27-{case:03d}"][start:])
                self.assertEqual(sum(values[:-1]), values[-1], (case, column))
        for row in self.rows["photo27-052"][1:]:
            first, second, total = numbers(row[1:])
            self.assertEqual(first + second, total)
        for row in self.rows["photo27-041"] + self.rows["photo27-105"]:
            count, price, total = numbers(row[-3:])
            self.assertEqual(count * price, total)

    def test_printed_rounding_and_discounts(self):
        bill = self.rows["photo27-012"]
        self.assertEqual(numbers([bill[13][-1], bill[14][-1]]), [Decimal("18574.50"), 18575])
        base, tax, total, cash, change = numbers(r[-1] for r in self.rows["photo27-110"])
        self.assertEqual((base + tax, total, cash - change), (31999, 32000, 32000))
        base, discount, net, tax, total, adjustment, paid = numbers(r[-1] for r in self.rows["photo27-115"])
        self.assertEqual((discount, adjustment), (-2727, -1))
        self.assertEqual((base + discount, net + tax, total + adjustment), (net, total, paid))

    def test_altered_archive_leaves_no_output(self):
        name = next(n for n in self.data["archives"] if n.startswith("validation-"))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / name).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Source changed"):
                prepare("photos-dev", root, root / "out")
            self.assertFalse((root / "out").exists())


if __name__ == "__main__":
    unittest.main()
