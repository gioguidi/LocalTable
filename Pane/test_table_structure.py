"""Offline projection and fail-closed checks. No trained model required."""
import base64
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from PIL import Image
import table_structure as layout


class FinancialGridTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("L", (300, 120), 255)
        self.tables = [{"cells": [["", "2024 2023"], ["A", "730 200"], ["B", "(60) 402"]]}]
        self.grid = [["", "2024", "2023"], ["Sales", "730", "200"], ["Costs", "(60)", "402"]]
        self.request = dict(tables=self.tables, scanPNG=base64.b64encode(b"test").decode(),
                            lines=[], lineRects=[])
        for i, row in enumerate(self.grid):
            for j, text in enumerate(row):
                if text:
                    x, y = 50 + j * 100, 20 + i * 40
                    self.request["lines"].append([text, x, y])
                    self.request["lineRects"].append([x - 15, y - 6, x + 15, y + 6])
        self.boxes = [["table", [0, 0, 300, 120], .95]]
        for i in range(3):
            self.boxes.append(["row", [0, 40*i, 300, 40*(i+1)], .91])
            self.boxes.append(["column", [100*i, 0, 100*(i+1), 120], .92])

    def project(self):
        return layout.project(self.image, self.request, self.tables, self.boxes)

    def test_only_the_transcript_supplies_figures(self):
        self.assertTrue(layout.eligible(self.request, self.tables))
        table = self.project()
        self.assertEqual(table["cells"], self.grid)
        self.assertEqual(table["boxes"][1][2], [200, 40, 300, 80])
        self.assertTrue(table["layoutWarning"] and table["recovered"] and table["estimated"])
        self.assertFalse(layout.eligible(self.request, [table]))
        self.assertIsNone(layout.project(self.image, self.request, [table], self.boxes))

    def test_title_and_years_in_a_single_band(self):
        self.request["lines"].append(["Fiscal year", 45, 5])
        self.request["lineRects"].append([0, 0, 90, 10])
        self.assertEqual(self.project()["cells"], [["Fiscal year", "", ""]] + self.grid)

    def test_wrapped_labels_do_not_add_rows_to_intact_native_columns(self):
        self.tables[0]["cells"] = [["Item", "One", "Two"], ["Sales", "730", "200"]]
        self.assertIsNone(self.project())
        self.tables[0]["estimated"] = True
        self.assertEqual(self.project()["cells"], self.grid)

    def test_ambiguous_structure_or_multiple_tables_preserves_draft(self):
        self.boxes.append(self.boxes[0])
        self.assertIsNone(self.project())
        self.boxes.pop()
        self.boxes[2][2] = .79
        self.assertIsNone(self.project())
        self.boxes[2][2] = .99
        self.boxes[2][1][2] = 270
        self.assertIsNone(self.project())

    def test_amounts_cannot_merge_or_vanish(self):
        self.tables[0]["cells"] = self.grid + [["Extra", "3", "5"]]
        self.assertIsNone(self.project())
        self.tables[0]["cells"] = [["bad grid"]]
        self.request["lines"].append(["47", 157, 60])
        self.request["lineRects"].append([141, 47, 175, 70])
        self.assertIsNone(self.project())

    def test_protect_masks_and_misaligned_transcripts(self):
        self.tables[0]["boxes"] = [[[100, 40, 200, 80]]]
        self.image.paste(0, (110, 48, 175, 68))
        self.assertIsNone(self.project())
        self.request["lineRects"].pop()
        self.assertFalse(layout.eligible(self.request, self.tables))

    @patch("table_structure.subprocess.run")
    @patch("table_structure.third_reader.available", return_value=True)
    @patch.object(Path, "is_file", return_value=True)
    def test_bounded_optional_worker(self, exists, available, run):
        def try_worker(budget):
            return layout.propose(self.image, self.request, self.tables, time.monotonic() + budget)

        self.assertIsNone(try_worker(2))
        run.assert_not_called()
        run.return_value.stdout = json.dumps(self.boxes).encode()
        self.assertEqual(try_worker(6)["cells"], self.grid)
        args, options = run.call_args
        self.assertEqual(options["input"], b"test")
        self.assertIn("-IBS", args[0])
        self.assertLessEqual(options["timeout"], 2.3)
        self.assertEqual(options["env"]["ORT_DISABLE_TELEMETRY"], "1")
        self.assertNotIn("PYTHONPATH", options["env"])
        run.return_value.stdout = b"invalid"
        self.assertIsNone(try_worker(6))
        run.side_effect = subprocess.TimeoutExpired("worker", 1)
        self.assertIsNone(try_worker(6))
        run.reset_mock()
        available.return_value = False
        self.assertIsNone(try_worker(6))
        run.assert_not_called()


class PeriodAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("L", (500, 125), 255)
        self.current = {"cells": [
            ["", "Jun 30, 2025", "Jun 29, 2024"],
            ["Assets", "1,231", "325"],
            ["Debt", "(42)", "35"],
            ["Fees", "6%", "7%"]]}
        self.request = dict(tables=[self.current], lines=[], lineRects=[])
        for i, row in enumerate([["", "Jun 30,", "Jun 29,"], ["", "2025", "2024"]] +
                                self.current["cells"][1:]):
            for j, value in enumerate(row):
                if value:
                    x = (50, 350, 450)[j]
                    self.add(value, x, 12 + 25*i)

    def add(self, value, x, y):
        self.request["lines"].append([value, x, y])
        self.request["lineRects"].append([x-15, y-6, x+15, y+6])

    def propose(self):
        return layout.aligned_periods(self.image, self.request, [self.current])

    def test_preserves_each_printed_date_line_and_signed_value(self):
        result = self.propose()
        self.assertEqual(result["cells"], [["", "Jun 30,", "Jun 29,"], ["", "2025", "2024"]] +
                         self.current["cells"][1:])
        self.assertTrue(result["layoutWarning"] and result["estimated"] and result["recovered"])
        self.assertEqual(len(result["boxes"]), len(result["cells"]))

    def test_merge_detached_currency_columns_with_only_one_amount_under_each_year(self):
        self.request["lines"][:2] = []
        self.request["lineRects"][:2] = []
        self.add("$", 315, 62)
        self.add("$", 415, 62)
        self.current["cells"] = [["", "2025", "", "2024", ""],
                                 ["Assets", "$", "1,231", "$", "325"],
                                 ["Debt", "", "(42)", "", "35"], ["Fees", "", "6%", "", "7%"]]
        result = self.propose()
        self.assertEqual(result["cells"][1], ["Assets", "$ 1,231", "$ 325"])
        self.assertTrue(result["layoutWarning"])
        self.add("9", 330, 87)
        self.assertIsNone(self.propose())

    def test_no_repair_on_sign_loss_moved_value_or_separate_table(self):
        self.request["lines"][8][0] = "42"
        self.assertIsNone(self.propose())
        self.request["lines"][8][0] = "(42)"
        self.current["cells"][1], self.current["cells"][2] = self.current["cells"][2], self.current["cells"][1]
        self.assertIsNone(self.propose())
        self.request["tables"].append(self.current)
        self.assertIsNone(self.propose())

    def test_no_repair_when_the_first_cut_would_attach_a_sign_to_the_label(self):
        self.add("−", 289, 62)
        for mark in ("−", "-", "+", "(", "$", "%"):
            with self.subTest(mark=mark):
                self.request["lines"][-1][0] = mark
                self.assertIsNone(self.propose())

    def test_no_repair_on_conflicting_years_or_swapped_days(self):
        for header in (["", "Jun 30, 2024", "Jun 29, 2023"],
                       ["", "Jun 29, 2025", "Jun 30, 2024"]):
            self.current["cells"][0] = header
            self.assertIsNone(self.propose())
        self.request["lines"][:2] = []
        self.request["lineRects"][:2] = []
        self.current["cells"][0] = ["", "2024", "", "2025"]
        self.assertIsNone(self.propose())

    def test_no_repair_on_incomplete_date_or_unrelated_caption(self):
        for s in ("Jun", "Sample 30,", "Q2", "2025"):
            self.request["lines"][0][0] = s
            self.assertIsNone(self.propose())
        self.request["lines"][0][0] = "Jun 30,"
        self.request["lines"][3][0] = "2021"
        self.assertIsNone(self.propose())

    def test_no_repair_on_redaction_or_ambiguous_geometry(self):
        self.image.paste(0, (315, 60, 360, 70))
        self.assertIsNone(self.propose())
        self.image.paste(255, (315, 60, 360, 70))
        self.request["lineRects"].pop()
        self.assertIsNone(self.propose())

    def test_already_separate_dates_are_unchanged(self):
        self.current["cells"] = self.propose()["cells"]
        self.assertIsNone(self.propose())


class PrintedHeaderTests(unittest.TestCase):
    @staticmethod
    def sample(*, text="For the years ended", x=400, dates=("2025", "2024"), units="(in millions)"):
        # Vision has kept the body but omitted the spanning period caption.
        rows = [[units, *dates], ["Bonds", "$200", "$198"], ["Fees", "(8)", "(7)"], ["Growth", "7%", "5%"]]
        image = Image.new("L", (500, 120), 255)
        boxes, lines, rects = [], [], []

        def printed(s, cx, cy):
            lines.append([s, cx, cy])
            rects.append([cx-15, cy-6, cx+15, cy+6])
            image.paste(20, (cx-3, cy-5, cx+3, cy+5))

        printed(text, x, 12)
        for i, row in enumerate(rows, 1):
            y = 24*i
            boxes.append([[0, y, 300, y+24], [300, y, 400, y+24], [400, y, 500, y+24]])
            for s, cx in zip(row, (60, 350, 450)):
                if s:
                    printed(s, cx, y+12)
        table = dict(cells=rows, boxes=boxes)
        return image, dict(tables=[table], lines=lines, lineRects=rects), [table]

    def test_restore_only_the_missing_caption_and_require_review(self):
        for heading, periods in (("As of / for the year ended May 31,", ("2025", "2024")),
                                 ("Year ended", ("Dec. 30, 2025", "Dec. 31, 2024"))):
            image, request, tables = self.sample(text=heading, dates=periods)
            result = layout.aligned_periods(image, request, tables)
            self.assertEqual(result["cells"], [["", heading, ""]] + tables[0]["cells"])
            self.assertEqual(result["boxes"][0], [None, [300, 0, 500, 24], None])
            self.assertEqual(result["boxes"][2:], tables[0]["boxes"][1:])
            self.assertTrue(result["layoutWarning"] and result["recovered"])
            self.assertIsNone(layout.aligned_periods(image, request, [result]))

    def test_split_right_aligned_caption_concatenated_with_all_dates(self):
        image, request, tables = self.sample(text="Fiscal year ended", x=450, units="",
                                             dates=("April 30, 2025", "May 1, 2024"))
        tables[0]["cells"][0] = ["Fiscal year ended April 30, 2025 May 1, 2024", "", ""]
        tables[0]["boxes"][0] = [[0, 0, 500, 48], None, None]
        result = layout.aligned_periods(image, request, tables)
        self.assertEqual(result["cells"][:2], [["", "", "Fiscal year ended"],
                                             ["", "April 30, 2025", "May 1, 2024"]])
        self.assertEqual(result["cells"][2:], tables[0]["cells"][1:])
        self.assertTrue(result["layoutWarning"])
        tables[0]["cells"][0][0] += " 105"
        self.assertIsNone(layout.aligned_periods(image, request, tables))

    def test_both_lines_missing_needs_exact_native_and_printed_agreement(self):
        image, request, tables = self.sample()
        original = tables[0]
        body = dict(cells=original["cells"][1:], boxes=original["boxes"][1:])
        self.assertIsNone(layout.aligned_periods(image, request, [body]))
        original["cells"].insert(0, ["", "", "For the years ended", ""])
        result = layout.aligned_periods(image, request, [body])
        self.assertEqual(result["cells"][1:], original["cells"][1:])
        self.assertEqual(result["boxes"][2:], body["boxes"])
        original["cells"][1][2] = "2023"
        self.assertIsNone(layout.aligned_periods(image, request, [body]))

    def test_stacked_dates_still_split_when_a_body_label_wraps(self):
        image, request, tables = self.sample(text="Aug 31,", x=350, units="")
        request["lines"].extend([["Aug 30,", 450, 12], ["Corporate", 60, 50]])
        request["lineRects"].extend([[435, 6, 465, 18], [45, 48, 75, 52]])
        image.paste(20, (447, 7, 453, 17))
        table = tables[0]
        table["cells"][0] = ["", "Aug 31, 2025", "Aug 30, 2024"]
        table["cells"][1][0] = "Corporate Bonds"
        result = layout.aligned_periods(image, request, tables)
        self.assertEqual(result["cells"][:2], [["", "Aug 31,", "Aug 30,"], ["", "2025", "2024"]])
        self.assertEqual(result["cells"][2:], table["cells"][1:])
        self.assertEqual(result["boxes"][2:], table["boxes"][1:])
        self.assertTrue(result["layoutWarning"])
        table["cells"][0][1] = "Aug 30, 2025"
        self.assertIsNone(layout.aligned_periods(image, request, tables))

    def test_spanning_cell_with_unit_and_two_printed_dates(self):
        image, req, tables = self.sample(text="June 30,", x=350)
        req["lines"].append(["June 30,", 450, 12])
        req["lineRects"].append([435, 6, 465, 18])
        image.paste(20, (447, 7, 453, 17))
        title = "(in millions) June 30, June 30, 2025 2024"
        table = tables[0]
        table["cells"][0] = [title, "", ""]
        table["boxes"][0] = [[0,0,500,48], None, None]
        result = layout.aligned_periods(image, req, tables)
        self.assertEqual(result["cells"][:2], [["", "June 30,", "June 30,"], ["(in millions)", "2025", "2024"]])
        self.assertEqual(result["boxes"][2:], table["boxes"][1:])
        self.assertTrue(result["layoutWarning"])
        for mismatch in (title+" 23", title.replace("2024","2023"), title.replace("June","July")):
            table["cells"][0][0] = mismatch
            self.assertIsNone(layout.aligned_periods(image, req, tables))

    def test_section_label_physically_below_years_requires_two_bands(self):
        for label, x, split in (("Expenses", 25, True), ("EQUITY", 60, True),
                                ("Expenses", 60, False), ("USD", 25, False), ("Millions", 25, False),
                                ("Dollars in thousands", 25, False)):
            image, req, tables = self.sample(text="2025", x=350, units=label)
            # Replace the duplicate date on the lower line with its printed upper location.
            req["lines"][2:] = [line for line in req["lines"][2:] if line[2] != 36]
            req["lineRects"][2:4] = []
            req["lines"].append(["2024", 450, 12])
            req["lineRects"].append([435, 6, 465, 18])
            req["lines"][1][1] = x
            req["lineRects"][1] = [x-15, 30, x+15, 42]
            image.paste(255, (0,24,500,48))
            image.paste(20, (x-3,31,x+3,41))
            image.paste(20, (447,7,453,17))
            table = tables[0]
            table["boxes"][0] = [[0,0,300,48], [300,0,400,48], [400,0,500,48]]
            result = layout.aligned_periods(image, req, tables)
            self.assertEqual(bool(result), split, label)
            if split:
                self.assertEqual(result["cells"][:2], [["", "2025", "2024"], [label, "", ""]])
                self.assertEqual(result["boxes"][2:], table["boxes"][1:])
                self.assertTrue(result["layoutWarning"])
                self.assertIsNone(layout.aligned_periods(image, req, [result]))
                image.paste(0, (321,26,365,45))
                self.assertIsNone(layout.aligned_periods(image, req, tables))

    def test_left_period_needs_both_a_complete_date_and_units(self):
        title = "Year ended March 31"
        image, req, tables = self.sample(text=title, x=60)
        result = layout.aligned_periods(image, req, tables)
        self.assertEqual(result["cells"], [[title, "", ""]] + tables[0]["cells"])
        self.assertTrue(result["layoutWarning"])
        for text, unit in (("Years ended", "in millions"), (title, "Operating profit"), (title, "")):
            self.assertIsNone(layout.aligned_periods(*self.sample(text=text, x=60, units=unit)))

    def test_missing_caption_and_units_require_two_observations(self):
        image, req, tables = self.sample(units="")
        table = tables[0]
        # Expand the gap below the year row to fit a centered printed scale.
        target = Image.new("L", (500, 144), 255)
        target.paste(image.crop((0, 0, 500, 48)), (0, 0))
        target.paste(image.crop((0, 48, 500, 120)), (0, 72))
        for band in table["boxes"][1:]:
            for box in band:
                box[1] += 24
                box[3] += 24
        for line, rect in zip(req["lines"], req["lineRects"]):
            if line[2] > 48:
                line[2] += 24
                rect[1] += 24
                rect[3] += 24
        target.paste(20, (397, 55, 403, 65))
        req["lines"].append(["(millions)", 400, 60])
        req["lineRects"].append([385, 54, 415, 66])
        self.assertIsNone(layout.aligned_periods(target, req, tables))
        header = [["", "For the years ended", ""], table["cells"][0], ["", "(millions)", ""]]
        req["tables"] = [dict(cells=header + table["cells"][1:])]
        result = layout.aligned_periods(target, req, tables)
        self.assertEqual(result["cells"][:3], header)
        self.assertEqual(result["boxes"][3:], table["boxes"][1:])
        self.assertTrue(result["layoutWarning"])
        self.assertIsNone(layout.aligned_periods(target, req, [result]))
        req["tables"][0]["cells"][2][1] = "thousands"
        self.assertIsNone(layout.aligned_periods(target, req, tables))

    def test_ambiguous_header_or_mask_keeps_the_prior_grid(self):
        for variation in (dict(text="Trading income"), dict(x=220), dict(text="As of June 35"),
                          dict(dates=("2025", "2020")), dict(dates=("March 1, 2025", "2024"))):
            self.assertIsNone(layout.aligned_periods(*self.sample(**variation)), variation)
        for color, box in ((255, (0, 0, 500, 24)), (255, (400, 24, 500, 48)),
                           (0, (27, 9, 30, 16)), (0, (340, 5, 368, 15)), (0, (402, 58, 428, 68))):
            image, request, tables = self.sample()
            image.paste(color, box)
            self.assertIsNone(layout.aligned_periods(image, request, tables), box)


class BlankBandTests(unittest.TestCase):
    @staticmethod
    def sample(leading):
        rows = ([["", "", ""], ["1", "3.4", "2.5"], ["2", "4.2", "1.1"], ["3", "7.4", "1.2"]]
                if leading else [["", "2024", "2023"], ["Revenue", "", ""], ["", "", ""],
                                 ["Wholesale", "", ""], ["Apples", "20", "17"], ["Oranges", "22", "16"]])
        image = Image.new("L", (500, 144), 255)
        lines, rects, boxes = [], [], []
        y = 0
        for row in rows:
            h = 24 if any(row) else 8
            boxes.append([[0, y, 300, y+h], [300, y, 400, y+h], [400, y, 500, y+h]])
            for text, x in zip(row, (60, 350, 450)):
                if text:
                    cy = y + (2 if text == "Wholesale" else 12)
                    image.paste(20, (x-3, cy-5, x+3, cy+5))
                    lines.append([text, x, cy])
                    rects.append([x-3, cy-5, x+3, cy+5])
            y += h
        if leading:
            image.paste(20, (0, 4, 500, 6))
        tables = [dict(cells=rows, boxes=boxes)]
        return image, dict(tables=tables, lines=lines, lineRects=rects), tables

    def test_reviewed_layout_respects_the_reader_cell_limit(self):
        image = Image.new("L", (72, 1008), 255)
        boxes = [[[x, y, x+12, y+12] for x in range(0, 72, 12)] for y in range(0, 1008, 12)]
        cells = [["1"]*6 for _ in boxes]
        req = dict(lines=[("1", 6, 6)])
        self.assertIsNone(layout.statement_grid.reviewed_grid(image, req, dict(boxes=boxes), cells, boxes))

    def test_numeric_body_can_follow_a_clipped_rule(self):
        image, req, tables = self.sample(True)
        result = layout.aligned_periods(image, req, tables)
        for key in ("cells", "boxes"):
            self.assertEqual(result[key], tables[0][key][1:])
        self.assertTrue(result["layoutWarning"])
        self.assertIsNone(layout.aligned_periods(image, req, [result]))

    def test_competing_ink_and_dates_are_not_a_blank_rule(self):
        for issue in ("clip", "no rule", "discontinuous", "years", "mask", "missing box"):
            image, req, tables = self.sample(True)
            if issue == "clip":
                image.paste(20, (350, 0, 354, 3))
            elif issue == "no rule":
                image.paste(255, (120, 0, 170, 8))
            elif issue == "discontinuous":
                image.paste(255, (120, 0, 170, 8))
                image.paste(0, (120, 1, 170, 3))
            elif issue == "years":
                tables[0]["cells"][1] = ["1", "2024", "2023"]
            elif issue == "mask":
                image.paste(0, (325, 39, 370, 51))
            else:
                tables[0]["boxes"][1][1] = None
            self.assertIsNone(layout.aligned_periods(image, req, tables), issue)

    def test_single_heading_across_a_false_boundary(self):
        image, req, tables = self.sample(False)
        result = layout.aligned_periods(image, req, tables)
        self.assertEqual(result["cells"][2], ["Wholesale", "", ""])
        self.assertEqual(result["boxes"][2][0], [0, 48, 300, 80])
        self.assertEqual(result["boxes"][3:], tables[0]["boxes"][4:])
        self.assertTrue(result["layoutWarning"])
        image.paste(0, (315, 51, 330, 53))
        self.assertIsNone(layout.aligned_periods(image, req, tables))


class NumericLayoutTests(unittest.TestCase):
    """The transcript and the original grid can partition the same ink differently."""

    @staticmethod
    def sample(*extra, headings=None):
        headings = headings or [["", "2024", "2023"]]
        rows = [*headings, *extra, ["Sales", "400", "250"],
                ["Expense", "(80)", "(70)"], ["Balance", "320", "180"]]
        image = Image.new("L", (400, len(rows) * 20), 255)
        boxes, lines, rects = [], [], []
        for i, row in enumerate(rows):
            top = i * 20
            boxes.append([[left, top, right, top+20] for left, right in ((0, 200), (200, 300), (300, 400))])
            for j, text in enumerate(row):
                if not text:
                    continue
                x = (85 if text[:1].islower() else 70) if not j else 150 + 100*j
                lines.append([text, x, top+10])
                rects.append([x-15, top+2, x+15, top+18])
                image.paste(40, (x-9, top+4, x+9, top+16))
        return image, dict(tables=[], lines=lines, lineRects=rects), dict(cells=rows, boxes=boxes)

    @staticmethod
    def merged(table):
        rows, boxes = table["cells"], table["boxes"]
        merged = [" ".join(pair) for pair in zip(rows[1], rows[2])]
        crops = [a[:3] + [b[3]] for a, b in zip(boxes[1], boxes[2])]
        return dict(cells=[rows[0], merged, *rows[3:]], boxes=[boxes[0], crops, *boxes[3:]])

    def test_numeric_rows_override_a_merge_and_keep_signed_print_and_unchanged_crops(self):
        image, req, table = self.sample()
        broken = self.merged(table)
        for prior in ([], [table]):
            repaired = layout.choose_grid(image, req, [broken], prior)
            self.assertEqual(repaired["cells"], table["cells"])
            self.assertEqual(repaired["boxes"][-1], table["boxes"][-1])
            self.assertTrue(repaired["layoutWarning"] and repaired["recovered"])
            self.assertIsNone(layout.choose_grid(image, req, [repaired], prior))
        self.assertEqual(len(broken["cells"]), 3)

    def test_single_printed_row_split_across_two_rows(self):
        image, req, table = self.sample()
        broken = dict(cells=[table["cells"][0], ["Sales", "400", ""], ["", "", "250"],
                             *table["cells"][2:]])
        self.assertEqual(layout.choose_grid(image, req, [broken], [])["cells"], table["cells"])
        broken["cells"][2][2] = "2500"
        self.assertIsNone(layout.choose_grid(image, req, [broken], []))

    def test_abstain_on_conflict_unstable_edges_and_masks(self):
        for issue in ("sign", "order", "mask", "competing", "misaligned", "second grid", "missing point"):
            image, req, table = self.sample()
            broken = self.merged(table)
            prior = []
            if issue == "sign":
                broken["cells"][1][1] = "400 80"
            elif issue == "order":
                broken["cells"][1][1] = "(80) 400"
            elif issue == "mask":
                image.paste(0, (210, 25, 242, 38))
            elif issue == "competing":
                table["cells"][1][0] = "Additional Sales"
                prior = [table]
            elif issue == "misaligned":
                req["lineRects"][-1][2] += 35
            elif issue == "second grid":
                req["tables"] = [table, table]
            else:
                req["lines"].pop()
            self.assertIsNone(layout.choose_grid(image, req, [broken], prior), issue)

    def test_donor_cannot_supply_extra_text_or_sparse_amounts(self):
        image, req, table = self.sample(["Duty", "6", ""])
        broken = self.merged(table)
        with patch.object(layout, "_project_annual", return_value=None):
            self.assertEqual(layout.choose_grid(image, req, [broken], [table])["cells"], table["cells"])
            for unsupported in (["Duty and fees", "6", ""], ["Duty", "6", "7"]):
                table["cells"][1] = unsupported
                self.assertIsNone(layout.choose_grid(image, req, [broken], [table]))

    def test_tightly_aligned_note_belongs_to_single_level_year(self):
        image, req, table = self.sample(["", "", "(Note 2)"])
        adjusted = layout.choose_grid(image, req, [table], [])
        self.assertEqual(adjusted["cells"][0], ["", "2024", "2023 (Note 2)"])
        self.assertEqual(adjusted["boxes"][1:], table["boxes"][2:])
        req["lines"][2][1] -= 40
        self.assertIsNone(layout.choose_grid(image, req, [table], []))
        image, req, table = self.sample(["", "2022", "2021"], ["", "", "(Note 2)"])
        self.assertIsNone(layout.choose_grid(image, req, [table], []))

    def test_missing_scale_requires_an_independent_witness(self):
        image, req, table = self.sample(["", "(in millions)", ""])
        req["lines"][2][1] = 290
        req["lineRects"][2] = [275, 22, 305, 38]
        current = {key: values[:1] + values[2:] for key, values in table.items()}
        self.assertIsNone(layout.choose_grid(image, req, [current], []))
        adjusted = layout.choose_grid(image, req, [current], [table])
        self.assertEqual(adjusted["cells"], table["cells"])
        self.assertTrue(adjusted["layoutWarning"])
        req["lines"][2][0] = "(in thousands)"
        self.assertIsNone(layout.choose_grid(image, req, [current], [table]))

    def test_only_a_proven_blank_or_indented_wrap_can_go(self):
        image, req, table = self.sample(["", "", ""])
        adjusted = layout.choose_grid(image, req, [table], [])
        self.assertEqual(adjusted["cells"][1][0], "Sales")
        image.paste(0, (230, 29, 243, 31))
        self.assertIsNone(layout.choose_grid(image, req, [table], []))
        image, req, table = self.sample(["Income from local", "", ""], ["retail", "8", "7"])
        adjusted = layout.choose_grid(image, req, [table], [])
        self.assertEqual(adjusted["cells"][1], ["Income from local retail", "8", "7"])
        self.assertEqual(adjusted["boxes"][1][1:], table["boxes"][2][1:])
        image.paste(0, (320, 28, 334, 31))
        self.assertIsNone(layout.choose_grid(image, req, [table], []))
        image, req, table = self.sample(["Income from local:", "", ""], ["retail", "8", "7"])
        self.assertIsNone(layout.choose_grid(image, req, [table], []))

    def test_sibling_labels_and_note_markers_do_not_imply_a_wrap(self):
        for label, following in (("domestic", "foreign"), ("(1)", "Sales")):
            image, req, table = self.sample(["Revenue by geography", "", ""],
                                           [label, "20", "16"], [following, "15", "12"])
            if label == "(1)":
                req["lineRects"][3][0] += 10  # Indent even the isolated footnote.
            self.assertIsNone(layout.choose_grid(image, req, [table], []))

    def test_short_label_crop_cannot_hide_a_lower_dash(self):
        for extra in ([["", "", ""]], [["Income from local", "", ""], ["retail", "8", "7"]]):
            image, req, table = self.sample(*extra)
            table["boxes"][1][0][3] -= 4
            image.paste(0, (230, 37, 243, 39))
            self.assertIsNone(layout.choose_grid(image, req, [table], []))

    def test_fragment_requires_a_section_and_clear_gap(self):
        image, req, table = self.sample(["Gross", "21", "42"], ["", "", ""], ["Expenses:", "", ""])
        fragments = [dict(cells=table["cells"][part], boxes=table["boxes"][part],
                          layoutWarning=True, recovered=True, estimated=True)
                     for part in (slice(2), slice(3, None))]
        result = layout.choose_grid(image, req, fragments, fragments)
        self.assertTrue(result["layoutWarning"])
        self.assertEqual(result["cells"], table["cells"][:2] + table["cells"][3:])
        image.paste(0, (210, 43, 251, 58))
        self.assertIsNone(layout.choose_grid(image, req, fragments, fragments))
        image.paste(255, (210, 43, 251, 58))
        for other in (["", "2024", "2023"], ["Cash flows 2022 and 2021", "", ""],
                      ["(in thousands)", "", ""], ["Amounts in millions", "", ""]):
            fragments[1]["cells"][0] = other
            req["lines"][5][0] = other[0]
            self.assertIsNone(layout.choose_grid(image, req, fragments, fragments), other)


class AnnualRepairTests(unittest.TestCase):
    @staticmethod
    def accounting():
        image, req, table = NumericLayoutTests.sample()
        rows = [[label, "", a, "", b] for label, a, b in table["cells"]]
        boxes = [[label, None, a, None, b] for label, a, b in table["boxes"]]
        rows[2][1] = "$"
        boxes[2][1:3] = [[200, 40, 220, 60], [220, 40, 300, 60]]
        req["lines"].append(["$", 210, 50])
        req["lineRects"].append([205, 42, 215, 58])
        image.paste(40, (206, 44, 214, 56))
        req["tables"] = [dict(cells=rows, boxes=boxes)]
        return image, req, req["tables"]

    def test_accounting_keeps_every_token_including_the_signed_amount(self):
        image, req, tables = self.accounting()
        before = json.dumps(req)
        result = layout.financial_grid(image, req, tables)
        self.assertEqual(result["cells"], [["", "2024", "2023"], ["Sales", "400", "250"],
                                          ["Expense", "$ (80)", "(70)"], ["Balance", "320", "180"]])
        self.assertTrue(result["estimated"] and result["recovered"] and result["layoutWarning"])
        self.assertEqual(before, json.dumps(req))
        self.assertIsNone(layout.financial_grid(image, req, [result]))
        self.assertIsNone(layout.financial_grid(*self.intact()))

    @staticmethod
    def intact():
        image, req, table = NumericLayoutTests.sample()
        return image, req, [table]

    def test_no_reflow_when_a_word_sign_order_or_period_would_change(self):
        for issue in ("word", "sign", "order", "period", "mask", "stale", "metadata", "scale"):
            image, req, tables = self.accounting()
            rows = tables[0]["cells"]
            if issue == "word":
                rows[1][0] += " net"
            elif issue == "sign":
                rows[2][2] = "80"
            elif issue == "order":
                rows[1][2], rows[1][4] = rows[1][4], rows[1][2]
            elif issue == "period":
                rows[0][2], rows[0][4] = rows[0][4], rows[0][2]
            elif issue == "mask":
                image.paste(0, (195, 43, 205, 49))
            elif issue == "stale":
                req["lines"][0][1] += 5
            elif issue == "metadata":
                tables[0]["redacted"] = [[2, 1]]
            else:
                req["factor"] = 3
            self.assertIsNone(layout.financial_grid(image, req, tables), issue)

    def test_account_for_a_single_pixel_of_edge_rounding(self):
        image, req, tables = self.accounting()
        last = req["lineRects"][-2]
        last[3] = image.height + 1
        self.assertIsNotNone(layout.financial_grid(image, req, tables))
        self.assertEqual(last[3], image.height + 1)
        last[3] += 1
        self.assertIsNone(layout.financial_grid(image, req, tables))

    def test_split_a_section_with_its_amounts_swallowed_by_the_label(self):
        image, req, table = NumericLayoutTests.sample(["Cash items:", "", ""], ["Fees", "(50)", "49"])
        old = [["", "2024", "2023"], ["Cash items: Fees (50) 49", "", ""], *table["cells"][3:]]
        boxes = [table["boxes"][0], [[0, 20, 400, 60], None, None], *table["boxes"][3:]]
        broken = dict(cells=old, boxes=boxes)
        self.assertEqual(layout.financial_grid(image, req, [broken])["cells"], table["cells"])
        old[1][0] = "Cash items: Fees (50)"
        self.assertIsNone(layout.financial_grid(image, req, [broken]))

    def test_a_full_line_can_wrap_when_the_adjacent_amount_area_is_clear(self):
        first = "Cash provided by ordinary sales of"
        image, req, table = NumericLayoutTests.sample([first, "", ""], ["merchandise", "43", "42"])
        req["lines"][2][1], req["lineRects"][2] = 90, [5, 22, 175, 38]
        req["lines"][3][1], req["lineRects"][3] = 55, [20, 42, 90, 58]
        folded = layout.financial_grid(image, req, [table])
        self.assertEqual(folded["cells"][1], [first + " merchandise", "43", "42"])
        self.assertEqual(folded["boxes"][1][1:], table["boxes"][2][1:])
        self.assertTrue(folded["layoutWarning"])
        image.paste(0, (224, 29, 242, 31))
        self.assertIsNone(layout.financial_grid(image, req, [table]))
        image.paste(255, (224, 29, 242, 31))
        table["cells"][1][0] = req["lines"][2][0] = first + ":"
        self.assertIsNone(layout.financial_grid(image, req, [table]))

    def test_stack_only_complete_dated_periods_under_explicit_titles(self):
        periods = [["", "Year ended", "Four months ended"],
                   ["", "March 31,", "March 31,"], ["", "2024", "2023"]]
        image, req, table = NumericLayoutTests.sample(headings=periods)
        joined = layout.financial_grid(image, req, [table])
        self.assertEqual(joined["cells"][0], ["", "Year ended March 31, 2024", "Four months ended March 31, 2023"])
        self.assertEqual(joined["cells"][1:], table["cells"][3:])
        self.assertEqual(joined["boxes"][1:], table["boxes"][3:])
        self.assertTrue(joined["layoutWarning"])
        self.assertIsNone(layout.financial_grid(image, req, [joined]))
        table["cells"][0][1] = "Quarter ended"
        self.assertIsNone(layout.financial_grid(image, req, [table]))
        image, req, table = NumericLayoutTests.sample(headings=periods[1:])
        self.assertIsNone(layout.financial_grid(image, req, [table]))

    def test_keep_spanning_title_and_check_the_original_crops(self):
        periods = [["", "Fiscal year ended", ""], ["", "May 27", "May 28"], ["", "2024", "2023"]]
        image, req, table = NumericLayoutTests.sample(headings=periods)
        self.assertIsNone(layout.financial_grid(image, req, [table]))
        table["boxes"][0][1:] = [[200, 0, 400, 20], None]
        joined = layout.financial_grid(image, req, [table])
        self.assertEqual(joined["cells"][:2], [periods[0], ["", "May 27 2024", "May 28 2023"]])
        image.paste(0, (205, 24, 230, 32))
        self.assertIsNone(layout.financial_grid(image, req, [table]))

    @staticmethod
    def detached(narrow=False):
        first = ["Assets", "", ""] if narrow else ["", "March 31", "March 31"]
        image, req, table = NumericLayoutTests.sample(["", "", ""], headings=[first, ["", "2024", "2023"]])
        parts = [dict(cells=table["cells"][part], boxes=table["boxes"][part],
                      layoutWarning=True, recovered=True, estimated=True)
                 for part in (slice(2), slice(3, None))]
        if narrow:
            for field in ("cells", "boxes"):
                parts[0][field][0].pop()
                parts[0][field][1].pop(0)
        return image, req, parts

    def test_detached_periods_preserve_the_amounts_and_add_only_empty_padding(self):
        for narrow in (False, True):
            image, req, parts = self.detached(narrow)
            before = json.dumps(parts)
            joined = layout.financial_grid(image, req, parts)
            self.assertEqual(joined["cells"][1], ["", "2024", "2023"])
            self.assertEqual(joined["cells"][2:], parts[1]["cells"])
            self.assertEqual(joined["boxes"][2:], parts[1]["boxes"])
            self.assertTrue(joined["layoutWarning"] and joined["estimated"] and joined["recovered"])
            self.assertEqual(before, json.dumps(parts))

    def test_reject_a_second_scale_after_detached_periods(self):
        periods = [["In thousands", "", ""], ["Year ended May 31", "2024", "2023"]]
        image, req, table = NumericLayoutTests.sample(["", "", ""], ["Revenue", "", ""], headings=periods)
        parts = [dict(cells=table["cells"][part], boxes=table["boxes"][part],
                      layoutWarning=True, recovered=True, estimated=True)
                 for part in (slice(2), slice(3, None))]
        self.assertIsNotNone(layout.financial_grid(image, req, parts))
        for unit in ("In millions", "In euros", "USD", "EUR:", "＄", "%", "Percentages", "In mn"):
            with self.subTest(unit=unit):
                parts[1]["cells"][0][0] = req["lines"][4][0] = unit
                self.assertIsNone(layout.financial_grid(image, req, parts))

    def test_reject_ambiguous_or_misaligned_detached_headers(self):
        for issue in ("gap", "year", "mask", "native", "heading", "shift", "sign"):
            image, req, parts = self.detached()
            if issue == "gap":
                image.paste(40, (60, 44, 80, 52))
            elif issue == "year":
                parts[0]["cells"][1][1] = "2021"
            elif issue == "mask":
                parts[0]["redacted"] = [[0, 1]]
            elif issue == "native":
                parts[1]["recovered"] = False
            elif issue == "heading":
                parts[0]["cells"][0][2] = req["lines"][1][0] = "Forecast"
            elif issue == "shift":
                for i in range(4):
                    req["lines"][i][1] -= 30
                    req["lineRects"][i][0] -= 30
                    req["lineRects"][i][2] -= 30
            else:
                parts[1]["cells"][1][1] = "80"
            self.assertIsNone(layout.financial_grid(image, req, parts), issue)

    @staticmethod
    def fragments():
        image, req, table = NumericLayoutTests.sample(["Gross", "21", "42"], ["", "", ""])
        parts = [dict(cells=table["cells"][part], boxes=table["boxes"][part],
                      layoutWarning=True, recovered=True, estimated=True)
                 for part in (slice(2), slice(3, None))]
        return image, req, parts

    def test_join_only_recovered_fragments_with_one_set_of_periods(self):
        image, req, parts = self.fragments()
        result = layout.financial_grid(image, req, parts)
        self.assertEqual(result["cells"], parts[0]["cells"] + parts[1]["cells"])
        self.assertEqual(result["boxes"], parts[0]["boxes"] + parts[1]["boxes"])
        self.assertTrue(result["layoutWarning"])
        req["factor"] = 3
        req["lineRects"] = [[v*3 for v in b] for b in req["lineRects"]]
        req["lines"] = [[s, x*3, y*3] for s, x, y in req["lines"]]
        self.assertEqual(layout.financial_grid(image, req, parts), result)

    def test_reject_different_units_periods_unmatched_fragments_or_hidden_ink(self):
        for issue in ("ratio", "period", "native", "ink", "currencies"):
            image, req, parts = self.fragments()
            if issue == "native":
                parts[1]["estimated"] = False
            elif issue == "ink":
                image.paste(43, (22, 44, 60, 53))
            else:
                pair = {"ratio": ["40%", "25%"], "period": ["2022", "2021"],
                        "currencies": ["$ 400", "€ 250"]}[issue]
                parts[1]["cells"][0][1:] = pair
                req["lines"][6][0], req["lines"][7][0] = pair
            self.assertIsNone(layout.financial_grid(image, req, parts), issue)


class RuledPhotoTests(unittest.TestCase):
    def setUp(self):
        image = self.image = Image.new("L", (330, 158), 220)
        self.body = [["101", "200", "30"], ["300", "20", "90"],
                     ["808", "72", "33"], ["42", "90", "852"]]
        for x in range(image.width):
            for y in range(8, 149, 35):
                image.putpixel((x, y + round((x-165)/28)), 32)
        for x in (4, 110, 220, 325):
            image.paste(40, (x, 0, x+1, 158))
        native = dict(cells=[["", "", ""]] + self.body, boxes=[], estimated=False)
        lines = [(s, 55 + j*110, 25 + i*35) for i, row in enumerate(self.body)
                 for j, s in enumerate(row)]
        self.req = dict(lines=lines, tables=[native],
                        lineRects=[[x-10, y-5, x+10, y+5] for _, x, y in lines])

    def repair(self):
        return layout.ruled_photo(self.image, self.req, self.req["tables"])

    def test_sloping_borders_confirm_extra_empty_band_and_force_review(self):
        result = self.repair()
        self.assertEqual(self.body, result["cells"])
        self.assertTrue(result["layoutWarning"] and result["recovered"])
        self.assertEqual(5, len(self.req["tables"][0]["cells"]))

    def test_closed_grid_reassembles_fragmented_estimate_only(self):
        data = [v for row in self.body for v in row]
        draft = self.req["tables"][0]
        draft["cells"] = [data[i:i+2] for i in range(0, len(data), 2)]
        self.assertIsNone(self.repair())
        draft["estimated"] = True
        self.assertEqual(self.repair()["cells"], self.body)

        self.req["lineRects"][0][2] = 170
        self.assertIsNone(self.repair())

    def test_outside_amount_duplicate_missing_digit_and_real_heading_block_repair(self):
        for line in (("25", 80, 155), ("other", 80, 25), ("Name", 50, 1)):
            self.req["lines"].append(line)
            self.assertIsNone(self.repair())
            self.req["lines"].pop()
        self.req["tables"][0]["cells"][0][0] = "Item"
        self.assertIsNone(self.repair())
        self.req["tables"][0]["cells"][0][0] = ""
        self.req["lines"].pop()
        self.assertIsNone(self.repair())

    def test_local_slope_and_crop_must_agree_at_the_text(self):
        xs = [(4, 0), (110, 0), (220, 0), (325, 0)]
        ys = [(y, 36) for y in range(8, 149, 35)]
        self.req["lines"][0] = ("101", 12, 29)
        # At x=12 the lower border is at 26, but the crop ends at 31.
        with patch.object(layout, "_rules", side_effect=[ys, xs]):
            self.assertIsNone(self.repair())

    def test_same_digits_different_sign_or_scale_keeps_original(self):
        for value in ("-101", "1.01", "101%", "110"):
            self.req["lines"][0] = (value, 55, 25)
            self.assertIsNone(self.repair())

    def test_redaction_at_either_width_and_open_grid_preserve_original(self):
        self.image.paste(0, (25, 70, 88, 85))
        self.req["tables"][0]["boxes"] = [[[25, 70, 88, 85]]]
        self.assertIsNone(self.repair())
        self.req["tables"][0]["boxes"] = []
        self.image.paste(0, (13, 16, 94, 33))
        self.assertIsNone(self.repair())
        self.image.paste(220, (0, 0, 15, 158))
        self.image.paste(220, (13, 16, 94, 33))
        self.image.paste(220, (25, 70, 88, 85))
        self.assertIsNone(self.repair())


if __name__ == "__main__":
    unittest.main()
