"""Small deterministic tests. Image tests require staged local Pillow."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diagnose as d


class DiagnosticTests(unittest.TestCase):
    def test_skip_headings_and_apply_skew(self):
        ref = dict(cells=[[""]*4]*5, headerRows=2, labelColumns=2)
        cuts = dict(columns=[[5, 10], [10, 15]], headings=["2023", "2022"],
                    columnDY=[0, 3], rows={"4": [5, 10]})
        expected = {(4, 2): [5, 5, 10, 10], (4, 3): [10, 8, 15, 13]}
        self.assertEqual(d.annotated(ref, cuts, (15, 13)), expected)
        with self.assertRaises(ValueError):
            d.annotated(ref, cuts, (15, 12))

    def test_merge_and_multiple_coverage_fail_closed(self):
        manual = {0: [0, 0, 20, 20], 1: [20, 0, 40, 20]}
        self.assertEqual(d.match(manual, {2: [0, 0, 40, 20]}), {})
        self.assertEqual(d.match(manual, {3: manual[0], 4: manual[0]}), {})
        self.assertEqual(d.match(manual, {5: [0, 0, 10, 20]}), {})
        self.assertEqual(d.match(manual, {6: [0, 0, 11, 20]}), {0: 6})

    def test_digits_can_agree_when_sign_percentage_or_slot_do_not(self):
        targets = {0: "(500)", 1: "2%", 2: "0"}
        auto = {1: "-500", 2: "2"}
        result = d.compare(targets, {0: 1, 1: 2}, auto, targets, {1: "500", 2: "2%"})
        self.assertEqual(result["fixed"], 0)
        self.assertEqual(result["shifted"], 1)
        self.assertEqual(result["paired"], 2)
        self.assertEqual(result["manual"], 3)
        self.assertEqual(result["pairedManual"], 2)
        self.assertEqual(result["pairedTrimDigits"], 2)
        self.assertEqual(result["trimLost"], 1)
        self.assertEqual(result["trimGained"], 1)


class TrimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(d.ROOT / "dist/pane/ocr-vendor"))
        try:
            from PIL import Image
        except ModuleNotFoundError:
            raise unittest.SkipTest("Stage Pillow to run the image tests")
        cls.Image = Image

    def test_trim_rules_and_keep_detached_marks(self):
        cell = self.Image.new("L", (120, 40), 255)
        cell.paste(0, (0, 0, 120, 1))
        cell.paste(0, (119, 0, 120, 40))
        cell.paste(0, (51, 10, 66, 22))
        cell.paste(0, (18, 12, 27, 14))
        cell.paste(0, (75, 25, 76, 26))
        self.assertEqual(d.trimmed(cell, [0, 0, 120, 40]), [14, 6, 80, 30])

    def test_leave_blank_and_rule_adjacent_ink_alone(self):
        cell = self.Image.new("L", (100, 40), 255)
        box = [0, 0, 100, 40]
        self.assertEqual(d.trimmed(cell, box), box)
        cell.paste(0, (0, 3, 100, 4))
        cell.paste(0, (20, 5, 50, 20))
        self.assertEqual(d.trimmed(cell, box), box)


if __name__ == "__main__":
    unittest.main()
