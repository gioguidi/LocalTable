"""Supplemental measures must not award placement credit for recovered digits."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quality


def reading(values, flags=(), percentages=(), blocks=1):
    percent = [[(r, c) in percentages for c in range(len(row))] for r, row in enumerate(values)]
    return {"result": {"tables": [{}] * blocks},
            "automatic": {"payload": {"values": values, "percent": percent}, "orange": flags}}


class QualityTests(unittest.TestCase):
    case = {"headerRows": 1, "labelColumns": 1,
            "cells": [["Item", "2025", "2024"], ["Sales", "10", "20"], ["Fees", "30", "40"]]}

    def test_reordered_axes_do_not_change_fixed_coordinates(self):
        record = reading([["Item", 2024, 2025], ["Fees", 40, 30], [" Sales ", 20, 10]])
        stats, _, _ = quality.evaluate(self.case, record)
        self.assertEqual((stats["fixed"], stats["anywhere"], stats["covered"], stats["semantic"]), (0, 4, 4, 4))
        # Leaving the labels in place and swapping the amounts must fail.
        record = reading([["Item", 2025, 2024], ["Sales", 40, 30], ["Fees", 20, 10]])
        stats, _, _ = quality.evaluate(self.case, record)
        self.assertEqual((stats["anywhere"], stats["covered"], stats["semantic"]), (4, 4, 0))

    def test_multiset_uses_signed_typed_amounts_and_percentage_scale(self):
        case = {"headerRows": 1, "labelColumns": 1,
                "cells": [["Item", "A", "B", "C", "D", "E"], ["Data", "10", "10", "(3)", "25%", "25%"]]}
        record = reading([["Item", 10, -3, .25, .25, .25], [10, 10, "10", 3, .25, .25]],
                         percentages=[(1, 4)])
        stats, _, _ = quality.evaluate(case, record)
        self.assertEqual((stats["amounts"], stats["anywhere"], stats["fixed"]), (5, 2, 2))

    def test_duplicate_or_blank_axes_and_split_tables_cannot_earn_coverage(self):
        for headers, labels, blocks in [
            (["2025", "2025"], ["Sales", "Fees"], 1),
            ([2025, 2024], ["Sales", "Sales"], 1),
            ([2025, 2024], ["sales", ""], 1),
            ([2025, 2024], ["Sales", "Fees"], 2),
        ]:
            record = reading([["Item", *headers], [labels[0], 10, 20], [labels[1], 30, 40]], blocks=blocks)
            stats, _, _ = quality.evaluate(self.case, record)
            self.assertEqual((stats["fixed"], stats["covered"]), (4, 0))
        ref = dict(self.case, cells=self.case["cells"] + [["Fees", "50", "60"]])
        record = reading([["Item", 2025, 2024], ["Sales", 10, 20], ["Fees", 30, 40]])
        stats, _, _ = quality.evaluate(ref, record)
        self.assertEqual((stats["amounts"], stats["covered"], stats["semantic"]), (6, 2, 2))

    def test_all_heading_levels_must_match(self):
        case = dict(self.case, headerRows=2, cells=[["", "A", "B"], ["", "2025", "2025"], ["Fees", "10", "20"]])
        record = reading([["", "A", "C"], ["", 2025, 2025], ["Fees", 10, 20]])
        stats, _, _ = quality.evaluate(case, record)
        self.assertEqual((stats["covered"], stats["semantic"]), (1, 1))

    def test_lost_flags_are_separate_from_preexisting_unmarked_errors(self):
        before = reading([["Item", 2025, 2024], ["Sales", 11, 20], ["Fees", 31, 40]],
                         [(1, 0), (1, 1), (1, 2), (1, 2)])
        after = reading([["Item", 2025, 2024], ["Sales", 11, 22], ["Fees", 31, 44]], [(2, 2)])
        a, b = quality.paired(self.case, before, after)
        self.assertEqual((a["fixed"], a["flagged"], a["orange"], a["unmarked"]), (2, 1, 3, 1))
        self.assertEqual((b["unmarked"], b["newUnmarked"], b["lostFlag"], b["lostWrongFlag"]), (3, 2, 2, 1))

    def test_failed_reads_stay_in_denominator_and_missing_flags_are_unknown(self):
        stats, _, _ = quality.evaluate(self.case, {"result": {"error": "TimeoutExpired"}})
        self.assertEqual((stats["images"], stats["amounts"], stats["anywhere"], stats["covered"]), (1, 4, 0, 0))
        record = reading([[1]])
        del record["automatic"]["orange"]
        with self.assertRaisesRegex(ValueError, "Missing orange"):
            quality.evaluate(self.case, record)

    def test_cohort_cli_rejects_unpaired_images(self):
        group = ({"one": self.case}, {"one.png": "digest"}, {})
        with patch.object(quality.compare, "load", return_value=group), patch.object(quality.compare, "read", return_value={}):
            with redirect_stdout(StringIO()) as output:
                quality.main(["base", "results", "example"])
            self.assertIn("| Total | 1 | 0/4 (0.0%)", output.getvalue())
        with patch.object(quality.compare, "load", side_effect=[group, (group[0], {"one.png": "other"}, {})]):
            with self.assertRaisesRegex(ValueError, "images differ"):
                quality.main(["base", "results", "example"])


if __name__ == "__main__":
    unittest.main()
