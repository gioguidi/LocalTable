"""Small independent checks for physically matched cells and financial proposals."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
from test_annual_grid import sample
import annual_grid
import finance_formats as formats
import layout_choice


class SelectionTests(unittest.TestCase):
    def draft(self):
        image, data, _ = sample()
        table = annual_grid.propose(image, data)
        data["tables"] = [dict(estimated=True, cells=deepcopy(table["cells"]))]
        short = dict(table, cells=table["cells"][1:], boxes=table["boxes"][1:])
        return image, data, short

    def test_restore_heading_keep_body_and_review(self):
        image, data, short = self.draft()
        before = deepcopy(data)
        proposal = layout_choice.preserve_rows(image, data, [short])
        self.assertEqual(data, before)
        self.assertEqual(proposal["cells"], data["tables"][0]["cells"])
        self.assertEqual(proposal["cells"][1:], short["cells"])
        self.assertTrue(proposal["layoutWarning"] and proposal["recovered"])
        self.assertIsNone(proposal["boxes"][-2][1])

    def test_abstain_on_conflict_unmatched_lines_mixed_dates_and_redaction(self):
        image, data, short = self.draft()
        for row, col, text in [(-1, 2, "50"), (0, 0, "USD"), (-2, 1, "0")]:
            changed = deepcopy(short)
            changed["cells"][row][col] = text
            self.assertIsNone(layout_choice.preserve_rows(image, data, [changed]))
        for changes in (dict(factor=2), dict(lines=data["lines"][:-1]), dict(tables=data["tables"] * 2)):
            self.assertIsNone(layout_choice.preserve_rows(image, dict(data, **changes), [short]))
        for flag in ("redacted", "fallback"):
            self.assertIsNone(layout_choice.preserve_rows(image, data, [dict(short, **{flag: True})]))
        image.paste(0, (404, 148, 481, 164))
        self.assertIsNone(layout_choice.preserve_rows(image, data, [short]))

    def test_dollar_scale_proposes_grouping_without_inventing_a_multiplier(self):
        rows = [["", "A", "B"], ["", "$'000", "$'000"], ["Income", "8,210", "7,200"],
                ["Expense", "(3,421)", "(2,310)"], ["Result", "4,789", "4,890"]]
        hints = formats.hints(rows, None)
        self.assertEqual(len(hints["groupingReview"][0]), 6)
        self.assertEqual(hints["rowModes"][2][1:], ["us", "us"])
        self.assertEqual(rows[2][1], "8,210")
        for r, c, value in [(0, 1, "Yield"), (0, 2, "Account ID"), (0, 2, "Employee IDs"),
                            (1, 2, "€000"), (2, 1, "7,20"), (3, 0, "Account number"),
                            (4, 1, "1.200"), (2, 2, "3,100%"), (2, 0, "Ricavi")]:
            changed = deepcopy(rows)
            changed[r][c] = value
            self.assertFalse(formats._scaled_money(changed), value)
        rows[2][1] = ""
        self.assertNotIn("groupingReview", formats.hints(rows, None, [["2:1"]]))


if __name__ == "__main__":
    unittest.main()
