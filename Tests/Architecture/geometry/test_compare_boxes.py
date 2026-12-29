"""Pure geometry tests. No reader, images, or local OCR packages required."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_boxes as boxes


class PhysicalMatchTests(unittest.TestCase):
    def test_numeric_only_and_slot_accuracy(self):
        manual = {(4, c): [10*c, 0, 10*c + 10, 10] for c in range(4)}
        detected = {(4, 0): manual[4, 0], (4, 1): manual[4, 1],
                    (3, 2): manual[4, 2], (5, 4): manual[4, 3]}
        numeric = {(4, 1), (4, 2), (4, 3)}
        m = boxes.counts(manual, detected, numeric)
        self.assertEqual(m, dict(targets=3, physical=3, physicalColumn=2, physicalCell=1,
                                 iou=3, iouColumn=2, iouCell=1))

    def test_oversized_box_only_qualifies_for_asymmetric_match(self):
        m = boxes.counts({(0, 0): [0, 0, 30, 30]}, {(0, 0): [0, 0, 100, 100]}, {(0, 0)})
        self.assertEqual(m["physical"], 1)
        self.assertEqual(m["iou"], 0)

    def test_exact_half_is_inclusive_and_symmetric(self):
        small = {"small": [0, 0, 10, 10]}
        large = {"large": [0, 0, 20, 10]}
        self.assertEqual(boxes.iou_links(small, large), {"small": "large"})
        self.assertEqual(boxes.iou_links(large, small), {"large": "small"})
        split = {**small, "right": [10, 0, 20, 10]}
        self.assertEqual(boxes.iou_links(large, split), {})
        self.assertEqual(boxes.iou_links(split, large), {})

    def test_missing_detections_keep_targets(self):
        m = boxes.counts({(0, 1): [0, 0, 10, 10]}, {}, {(0, 1)})
        self.assertEqual(m["targets"], 1)
        self.assertEqual(m["iou"] + m["physical"], 0)
        with self.assertRaises(ValueError):
            boxes.counts({}, {}, {(0, 1)})


if __name__ == "__main__":
    unittest.main()
