"""Printed grid repairs with synthetic ink and an offline crop reader."""
from contextlib import nullcontext
from copy import deepcopy
from itertools import cycle
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image
import physical_grid


def sample(joined=False):
    cells = [["Item", "2025", "2024"], ["Assets:" if joined else "", "", ""],
             ["Cash", "128", "125"], ["Inventory", "231", "227"],
             ["Other", "110", "102"], ["Total", "469", "454"]]
    image = Image.new("L", (420, 22*len(cells)), 255)
    boxes, lines, rects = [], [], []
    for i, row in enumerate(cells):
        top = 22*i
        boxes.append([[a, top, b, top+22] for a, b in ((0, 160), (160, 300), (300, 420))])
        for j, text in enumerate(row):
            if not text:
                continue
            width = 6*len(text)
            x = (24 if i == 2 else 12, 262-width, 390-width)[j]
            lines.append([text, x+width//2, top+11])
            rects.append([x, top+5, x+width, top+17])
            for k in range(x, x+width, 6):
                image.paste(40, [k, top+5, k+2, top+17])
    if joined:
        cells[2][0] = "Assets: Cash"
        boxes[2][0][1] = boxes[1][0][1]
        del cells[1], boxes[1]
    return image, dict(tables=[dict(cells=cells, boxes=boxes)], lines=lines, lineRects=rects)


def propose(image, data, budget=2):
    return physical_grid.propose(image, data, data["tables"], time.monotonic()+budget)


class PhysicalGrid(unittest.TestCase):
    def setUp(self):
        reader = patch.object(physical_grid.ocr_crops, "line_reader", return_value=nullcontext(None))
        reader.start()
        self.addCleanup(reader.stop)
        # One conflicting reading must never replace a digit in the original.
        reads = cycle((s, 95) for s in ("231", "227", "110", "999", "469", "454"))
        crop = patch.object(physical_grid.ocr_crops, "recognize", side_effect=reads)
        self.read = crop.start()
        self.addCleanup(crop.stop)

    def test_only_the_empty_band_is_removed(self):
        image, data = sample()
        before = deepcopy(data)
        draft = propose(image, data)
        self.assertEqual(data, before)
        for key in ("cells", "boxes"):
            rows = before["tables"][0][key]
            self.assertEqual(draft[key], rows[:1]+rows[2:])
        self.assertTrue(draft["layoutWarning"] and draft["recovered"])
        self.assertEqual(self.read.call_count, 6)

    def test_separate_section_keeps_amounts_and_crops(self):
        image, data = sample(joined=True)
        before = deepcopy(data)
        draft = propose(image, data)
        self.assertEqual(data, before)
        self.assertEqual(draft["cells"][1:3], [["Assets:", "", ""], ["Cash", "128", "125"]])
        for key in ("cells", "boxes"):
            self.assertEqual([r[1:] for r in draft[key][2:]],
                             [r[1:] for r in before["tables"][0][key][1:]])
        self.assertTrue(draft["layoutWarning"] and draft["recovered"])

    def test_unread_ink_at_far_edge_and_mask_elsewhere(self):
        for color, box in ((40, (412, 28, 417, 38)), (0, (155, 50, 165, 56)),
                           (40, (22, 27, 24, 39)), (40, (158, 27, 160, 39))):
            image, data = sample()
            image.paste(color, box)
            self.assertIsNone(propose(image, data))
        self.read.assert_not_called()

    def test_never_drop_an_observation_even_without_visible_ink(self):
        image, data = sample()
        data["lines"].append(["Note", 28, 33])
        data["lineRects"].append([16, 28, 40, 38])
        self.assertIsNone(propose(image, data))
        self.read.assert_not_called()

    def test_incomplete_or_inconsistent_empty_band_is_rejected(self):
        for box in (None, [160, 23, 300, 44]):
            image, data = sample()
            data["tables"][0]["boxes"][1][1] = box
            self.assertIsNone(propose(image, data))
        self.read.assert_not_called()

    def test_two_matches_cannot_validate_a_grid(self):
        self.read.side_effect = cycle([("231", 95), ("227", 95)] + [("", 0)]*4)
        self.assertIsNone(propose(*sample()))
        self.assertTrue(self.read.called)

    def test_require_time_and_independent_support_in_both_columns(self):
        image, data = sample()
        self.assertIsNone(propose(image, data, budget=-1))
        self.read.assert_not_called()
        self.read.side_effect = cycle([("231", 95), ("227", 54), ("110", 95),
                                       ("", 0), ("469", 95), ("", 0)])
        self.assertIsNone(propose(image, data))
        self.assertTrue(self.read.called)


if __name__ == "__main__":
    unittest.main()
