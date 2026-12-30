"""Small printed-row examples. No public reference labels enter the reader."""
from copy import deepcopy
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image
import layout_choice


def sample(caption="Exhibit 2. Current assets", wrapped=False):
    image = Image.new("L", (420, 230), 255)
    rows = [["", "2024", "2023"], ["Cash", "18", "25"], ["Inventory", "31", "27"],
            ["Total", "49", "52"]]
    if wrapped:
        rows[:0] = [["STATEMENT OF", "", ""], ["FINANCIAL POSITION", "", ""]]
    boxes, lines, rects = [], [], []

    def mark(text, x, y):
        width = 6*len(text)
        lines.append([text, x+width//2, y+6])
        rects.append([x, y, x+width, y+12])
        for offset in range(0, width, 6):
            image.paste(40, [x+offset, y, x+offset+2, y+10])

    if caption:
        mark(caption, 12, 12)
    for r, row in enumerate(rows):
        boxes.append([])
        for c, text in enumerate(row):
            x, y = 10+c*135, 44+r*22
            boxes[-1].append([x, y, x+130, y+22])
            if text:
                mark(text, x+2, y+5)

    table = dict(cells=rows, boxes=boxes)
    data = dict(lines=lines, lineRects=rects, tables=[table])
    key = f"{len(rows)-1}:2"
    reading = dict(checks=deepcopy(rows), decisions={key: {"contested": True}},
                   snippets={key: "crop"}, arithmetic={"issues": [[len(rows)-1, 2]]})
    return image, data, table, reading


def choose(image, request, table, reading):
    return layout_choice.choose(image, request, [table], reading, time.monotonic()+2)


class DetachedCaption(unittest.TestCase):
    title = "Consolidated income statements for 2025"

    def setUp(self):
        self.image, self.data, self.table, self.reading = sample(self.title)
        self.table["layoutWarning"] = True
        self.reader = self.enterContext(patch.object(layout_choice.ocr_crops, "line_reader"))
        self.recognize = self.enterContext(patch.object(layout_choice.ocr_crops, "recognize",
                                                       return_value=(self.title, 95)))

    def run_caption(self, budget=1):
        return layout_choice.detached_caption(self.image, self.data, self.table, self.reading,
                                               time.monotonic()+budget)

    def test_caption_preserves_the_entire_source(self):
        before = deepcopy((self.data, self.reading))
        draft, reading = self.run_caption()
        self.assertEqual((self.data, self.reading), before)
        self.assertEqual(draft["cells"], [[self.title, "", ""]]+self.table["cells"])
        self.assertEqual(draft["boxes"][1:], self.table["boxes"])
        self.assertTrue(draft["layoutWarning"] and draft["recovered"])
        self.assertEqual(reading["checks"], [[self.title,None,None]]+self.reading["checks"])
        self.assertEqual(reading["decisions"]["4:2"], {"contested": True})
        self.assertEqual(reading["snippets"], {"4:2":"crop"})
        self.assertEqual(reading["arithmetic"]["issues"], [[4, 2]])
        self.recognize.assert_called_once()

    def test_missing_weak_or_different_title(self):
        for check in ((None, 0), (self.title, 40), (self.title[:-1]+"4", 95), (self.title+" %", 99)):
            self.recognize.return_value = check
            self.assertIsNone(self.run_caption())
        self.data["lines"][0][0] = self.title.replace("income", "incôme")
        self.recognize.return_value = self.title, 95
        draft, checked = self.run_caption()
        self.assertNotEqual(draft["cells"][0][0], checked["checks"][0][0])

    def test_no_read_for_ambiguous_or_masked_grid(self):
        self.assertIsNone(self.run_caption(-1))
        for item, field, value in ((self.data,"factor",2), (self.table,"estimated",True),
                                   (self.table,"recovered",True), (self.reading,"redacted",["2:1"]),
                                   (self.table,"layoutWarning",False), (self.table,"fallback",True)):
            with patch.dict(item, {field:value}):
                self.assertIsNone(self.run_caption())
        with patch.dict(self.data, {"tables":[self.table, self.table]}):
            self.assertIsNone(self.run_caption())
        self.data["lineRects"][0][2] = 100
        self.assertIsNone(self.run_caption())
        self.data["lineRects"][0][2] = 250
        self.data["lineRects"][1][1] = 37
        self.assertIsNone(self.run_caption())
        self.data["lineRects"][1][1] = 49
        self.image.paste(0, [40,12,100,24])
        self.assertIsNone(self.run_caption())
        self.reader.assert_not_called()


class RowAnchors(unittest.TestCase):
    def setUp(self):
        # Isolate the last proposal from earlier full-page OCR strategies.
        for module, method in ((layout_choice.row_alignment, "reflow_heading"),
                               (layout_choice.amount_rows, "propose"), (layout_choice, "_leading")):
            mock = patch.object(module, method, return_value=None)
            mock.start()
            self.addCleanup(mock.stop)

    def test_caption_keeps_body_crops_decisions_and_strict_review(self):
        for caption in ("Exhibit 2. Current assets", "€ million", "Performance"):
            image, data, table, reading = sample(caption)
            before = deepcopy((data, reading))
            draft, verified = choose(image, data, table, reading)
            self.assertEqual((data, reading), before)
            self.assertEqual(draft["cells"], [[caption, "", ""]]+table["cells"])
            self.assertEqual(draft["boxes"][1:], table["boxes"])
            self.assertTrue(draft["layoutWarning"] and draft["recovered"])
            self.assertEqual(verified["checks"][0], [None]*3)
            self.assertEqual(verified["checks"][1:], reading["checks"])
            self.assertEqual(verified["arithmetic"]["issues"], [[4, 2]])
            self.assertTrue(verified["decisions"]["4:2"]["contested"])
            self.assertEqual(verified["snippets"], {"4:2": "crop"})

    def test_wrap_and_abstain_when_disputed(self):
        image, data, table, reading = sample("", wrapped=True)
        draft, verified = choose(image, data, table, reading)
        self.assertEqual(draft["cells"][0], ["STATEMENT OF FINANCIAL POSITION", "", ""])
        self.assertEqual(draft["cells"][1:], table["cells"][2:])
        self.assertEqual(verified["arithmetic"]["issues"], [[4, 2]])
        self.assertEqual(verified["titleOption"], {"count": 1, "lines": ["STATEMENT OF", "FINANCIAL POSITION"]})
        reading["checks"][1][0] = "OTHER POSITION"
        self.assertIsNone(choose(image, data, table, reading))

    def test_require_physical_evidence_and_unambiguous_heading(self):
        image, data, table, reading = sample("€ million")
        data["lines"][0][1] += 270
        data["lineRects"][0] = [282, 12, 336, 24]
        self.assertIsNone(choose(image, data, table, reading))
        for title in ("", "2023", "7.13", "Confidential report", "November"):
            self.assertIsNone(choose(*sample(title)), title)
        image, data, table, reading = sample()
        data["lines"][-1][0] = "535"
        self.assertIsNone(choose(image, data, table, reading))
        image, data, table, reading = sample()
        data["lines"].append(["12", 1, 198])
        data["lineRects"].append([0, 196, 8, 205])
        self.assertIsNone(choose(image, data, table, reading))

    def test_multiple_plausible_continuations_are_not_resolved_by_order(self):
        image, data, table, reading = sample("", wrapped=True)
        table["cells"][1][0] = data["lines"][1][0] = "INCOME AND"
        reading["checks"][1][0] = "INCOME AND"
        table["cells"][2] = reading["checks"][2] = ["EXPENSES", "", ""]
        data["lines"][2:4] = [["EXPENSES", 35, 99]]
        data["lineRects"][2:4] = [[12, 93, 60, 105]]
        self.assertIsNone(choose(image, data, table, reading))

    def test_leave_masks_fallback_and_deadlines_intact(self):
        image, data, table, reading = sample()
        for field in ("fallback", "redacted", "_headerParts", "_image"):
            self.assertIsNone(choose(image, data, dict(table, **{field: True}), reading))
        self.assertIsNone(choose(image, data, table, dict(reading, redacted=["2:1"])))
        self.assertIsNone(choose(image, dict(data, factor=2), table, reading))
        self.assertIsNone(choose(image, dict(data, tables=[table, table]), table, reading))
        self.assertIsNone(layout_choice.choose(image, data, [table], reading, time.monotonic()-1))
        image.paste(0, table["boxes"][1][2])
        self.assertIsNone(choose(image, data, table, reading))


if __name__ == "__main__":
    unittest.main()
