"""Verify the frozen public camera references without source images or OCR."""
from collections import Counter
import hashlib
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    from independent import amount
    from photo_checks import check_grid, check_group, check_overlap, read_manifests
    from photos26.rebuild import manifest, plan
finally:
    sys.path.pop(0)


def source_id(case):
    # Some segments of one original have different numeric prefixes and annotator suffixes.
    stem = Path(case["file"]).stem
    segment = re.search(r"_([0-9a-f]{32})_seg", stem)
    if segment:
        return segment[1]
    return re.sub(r"^((?:ia_)?[0-9]+)_[0-9]+$", r"\1", stem)


class PhotoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = manifest("photos")["tables"]
        cls.bodies = {t["key"]: t["cells"][t["headerRows"]:] for t in cls.cases}

    def test_locked_groups(self):
        check_group(self, self.cases, plan, "photos-dev", (35, 459, 36, 27))
        check_group(self, self.cases, plan, "photos-test", (65, 986, 28, 51))
        self.assertEqual(Counter((t["directory"], t["part"]) for t in self.cases),
                         {("english_all-line", "dev"): 21, ("english_all-line", "test"): 43,
                          ("chinese_all-line", "dev"): 14, ("chinese_all-line", "test"): 22})

    def test_grids_and_split(self):
        ranks = []
        for i, t in enumerate(self.cases):
            with self.subTest(case=t["key"]):
                check_grid(self, t)
                self.assertEqual(t["capture"], "paper")
                ranks.append(hashlib.sha256(("localtable-26:" + Path(t["file"]).stem).encode()).digest())
                self.assertEqual(t["part"], "dev" if i % 20 < 7 else "test")
        self.assertEqual(ranks, sorted(ranks))

    def test_no_reused_source_or_grid(self):
        previous = read_manifests("photos22", "photos23", "photos24", "photos25", "textbooks26")
        prior = [t for data in previous for t in data["tables"]]
        self.assertEqual(len(prior), 650)
        check_overlap(self, prior, self.cases)
        photos = [t for t in prior if "file" in t]
        self.assertEqual(len(photos), 270)
        for field in ("file", "sha256"):
            self.assertEqual(len({t[field] for t in photos + self.cases}), 370, field)
        seen = set(map(source_id, photos))
        for t in self.cases:
            self.assertNotIn(source_id(t), seen, t["key"])
            seen.add(source_id(t))

    def test_printed_totals(self):
        # Exclude headers and row labels. Some totals span blank entries.
        for number, columns in ((25, (2, 3)), (26, (1, 3)), (27, (1,)), (35, (1, 2)),
                                (40, (1, 3)), (56, (3,)), (71, (2,)), (79, (2,)),
                                (85, (2,)), (100, (2, 3, 4, 5, 6))):
            key = f"photo26-{number:03d}"
            for column in columns:
                values = [amount(r[column])[0] for r in self.bodies[key] if r[column]]
                self.assertGreaterEqual(len(values), 3, (key, column))
                self.assertEqual(sum(values[:-1]), values[-1], (key, column))

    def test_printed_exceptions(self):
        # A mixed-separator bid remains text under the US numeric convention.
        bid = self.bodies["photo26-044"][3][2]
        self.assertEqual(bid, "1.525,586")
        self.assertIsNone(amount(bid))
        # Keep the printed percentage even though the displayed quantities imply 97%.
        _, start, end, increase = self.bodies["photo26-015"][-1]
        self.assertEqual((round((int(end) / int(start) - 1) * 100), increase), (97, "116%"))

    def test_loan_schedule(self):
        previous = None
        for row in self.bodies["photo26-093"]:
            payment, principal, interest, balance = (amount(cell)[0] for cell in row)
            self.assertEqual(payment, principal + interest)
            if previous is not None:
                self.assertEqual(previous - principal, balance)
            previous = balance


if __name__ == "__main__":
    unittest.main()
