"""Printed row repairs on synthetic observations, without running a recognizer."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image
import printed_bands


ACCOUNTING = [["Site", "East", "", "West", ""], ["Parts", "$", "45", "$", "17"],
              ["Labor", "$", "22", "$", "14"], ["Total", "$", "67", "$", "31"]]
BODY = [["Cash", "18", "25"], ["Inventory", "31", "27"], ["Other", "11", "14"], ["Total", "60", "66"]]
WRAPPED = [["Goods held,", "", ""], ["net of returns", "31", "27"]]


def sample(rows, section="", gap=36, indent=8):
    image = Image.new("L", (380, 200), 255)
    rows = deepcopy(rows)
    lines, rects, boxes = [], [], []

    def mark(text, x, y):
        width = 6*len(text)
        lines.append([text, x+width//2, y+6])
        rects.append([x, y, x+width, y+12])
        for offset in range(0, width, 6):
            image.paste(40, [x+offset, y, x+offset+2, y+10])

    accounting = len(rows[0]) == 5
    starts = (12, 180, 232, 280, 332) if accounting else (12, 180, 280)
    y = 12
    if section:
        mark(section, 12, y)
        y += gap
    for i, row in enumerate(rows):
        top = 10 if not i else y-2
        boxes.append([[8, top, 170, y+14], [170, top, 270, y+14], [270, top, 370, y+14]])
        if not any(row[1:]):
            boxes[-1] = [[8, top, 370, y+14], None, None]
        for j, (text, x) in enumerate(zip(row, starts)):
            if text:
                if not j and i and not any(rows[i-1][1:]):
                    x += indent
                mark(text, x, y)
        y += 16 if not any(row[1:]) else 22
    if section:
        rows[0][0] = section+" "+rows[0][0]
    table = dict(cells=rows, estimated=True) if accounting else dict(cells=rows, boxes=boxes)
    return image, dict(lines=lines, lineRects=rects, tables=[table])


def propose(image, data):
    return printed_bands.propose(image, data, data["tables"])


class PrintedBands(unittest.TestCase):
    def test_accounting_preserves_headers_signs_and_amount_extents(self):
        image, data = sample(ACCOUNTING)
        image.paste(0, [8, 28, 370, 29])  # A thin header rule is not a text line.
        original = deepcopy(data)
        draft = propose(image, data)
        self.assertEqual(data, original)
        self.assertEqual(draft["cells"], [["Site", "East", "West"], ["Parts", "$ 45", "$ 17"],
                                          ["Labor", "$ 22", "$ 14"], ["Total", "$ 67", "$ 31"]])
        self.assertEqual(draft["boxes"][1][1], data["lineRects"][4][:2]+data["lineRects"][5][2:])
        self.assertTrue(draft["layoutWarning"] and draft["recovered"] and draft["estimated"])

    def test_each_lane_needs_three_detached_signs_and_matching_observations(self):
        for row, col, text in ((0, 1, "2024"), (0, 2, "West"), (1, 3, "€"), (2, 4, "14%")):
            rows = deepcopy(ACCOUNTING)
            rows[row][col] = text
            self.assertIsNone(propose(*sample(rows)), text)
        rows = deepcopy(ACCOUNTING)
        rows[1][1:3] = ["", "$ 45"]
        self.assertIsNone(propose(*sample(rows)))
        image, data = sample(ACCOUNTING)
        image.paste(255, [0, 33, image.width, 47])
        self.assertIsNone(propose(image, data))
        image, data = sample(ACCOUNTING)
        data["lines"][-1][0] = "13"
        self.assertIsNone(propose(image, data))

    def test_only_join_an_indented_lowercase_continuation(self):
        rows = [BODY[0]]+WRAPPED+BODY[2:]
        image, data = sample(rows)
        draft = propose(image, data)
        self.assertEqual(draft["cells"], [BODY[0], ["Goods held, net of returns", "31", "27"]]+BODY[2:])
        self.assertEqual(draft["boxes"][1][1:], data["tables"][0]["boxes"][2][1:])
        self.assertLessEqual(draft["boxes"][1][0][2], draft["boxes"][1][1][0])
        self.assertIsNone(propose(*sample(rows, indent=0)))
        rows[2] = ["Net of returns", "31", "27"]
        self.assertIsNone(propose(*sample(rows)))
        self.assertIsNone(propose(*sample(WRAPPED+WRAPPED+BODY)))

    def test_section_needs_a_clear_gap_and_no_competing_wrap(self):
        image, data = sample(BODY, section="Assets")
        draft = propose(image, data)
        self.assertEqual(draft["cells"], [["Assets", "", ""]]+BODY)
        self.assertEqual(draft["boxes"][0], [data["lineRects"][0], None, None])
        self.assertEqual(draft["boxes"][2:], data["tables"][0]["boxes"][1:])
        self.assertIsNone(propose(*sample(BODY, section="Assets", gap=16)))
        self.assertIsNone(propose(*sample(BODY+WRAPPED, section="Assets")))

    def test_masks_and_unaccounted_lines_prevent_repair(self):
        image, data = sample(BODY, section="Assets")
        self.assertIsNone(propose(image, dict(data, lineRects=data["lineRects"][:-1])))
        data["lines"].append(["17", 375, 60])
        data["lineRects"].append([371, 55, 379, 65])
        self.assertIsNone(propose(image, data))
        for image, data in (sample(ACCOUNTING), sample(WRAPPED+BODY), sample(BODY, section="Assets")):
            l, t, r, b = data["lineRects"][-1]
            image.paste(0, [l, t, r, b-2])
            self.assertIsNone(propose(image, data))
        image, data = sample(ACCOUNTING)
        data["tables"][0]["redacted"] = ["2:2"]
        self.assertIsNone(propose(image, data))


if __name__ == "__main__":
    unittest.main()
