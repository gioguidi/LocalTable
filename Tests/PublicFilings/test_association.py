"""Synthetic counterexamples for association scoring, independent of OCR."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import association


def printed(*rows, top=1, left=1):
    return {"cells": rows, "headerRows": top, "labelColumns": left}


def read(*rows, percent=(), flags=(), display=(), blocks=1):
    pct = [[(r, c) in percent for c in range(len(row))] for r, row in enumerate(rows)]
    return {"result": {"tables": [{}] * blocks},
            "automatic": {"request": {"cells": display}, "orange": flags,
                          "payload": {"values": rows, "percent": pct}}}


class AssociationTests(unittest.TestCase):
    header = ["Assets", "2024", "2023"]
    case = printed(header, ["Cash", "17", "9"], ["Debt", "(4)", "2"])

    def test_title_and_blank_spacers_do_not_change_associations_or_flag_coordinates(self):
        case = printed(["Comparative Statement of Condition", "", ""], *self.case["cells"], top=2)
        record = read(self.header, ["Cash . . •", 17, 9], ["", "", ""], ["Debt", -4, 2],
                      flags=[(1, 1)])
        stats = association.evaluate(case, record)
        self.assertEqual((stats["amounts"], stats["covered"], stats["correct"], stats["flagged"]),
                         (4, 4, 4, 1))

    def test_dropping_heading_with_scale_or_period_blocks_all_credit(self):
        for heading, kind in [("(In thousands of dollars)", "scale"),
                              ("Statement of Condition, December 31, 2024", "period")]:
            case = printed([heading, "", ""], *self.case["cells"], top=2)
            record = read(self.header, ["Cash", 17, 9], ["Debt", -4, 2], flags=[(1, 2)])
            stats, risks = association.assess(case, record)
            self.assertEqual((stats["covered"], stats["correct"], stats["unmarkedValue"]), (0, 0, 0))
            self.assertEqual(risks[kind], {(2, 1), (3, 1), (3, 2)})
            self.assertEqual(risks["context"], risks[kind])

    def test_same_digits_without_their_label_cannot_earn_credit(self):
        for label in ("", "Cash and equivalents", "Cash owed"):
            record = read(self.header, [label, 17, 9], ["Debt", -4, 2])
            stats = association.evaluate(self.case, record)
            self.assertEqual((stats["correct"], stats["unmarked"], stats["unmarkedContext"]), (2, 0, 2))
        record = read(self.header, ["Cash", -4, 2], ["Debt", 17, 9])
        stats = association.evaluate(self.case, record)
        self.assertEqual((stats["covered"], stats["correct"], stats["unmarkedValue"]), (4, 0, 4))

    def test_repeated_axes_in_either_grid_are_ambiguous_even_with_unique_values(self):
        for header, label in [(["Assets", "2024", "2024"], "Debt"), (self.header, "Cash")]:
            ambiguous = read(header, ["Cash", 17, 9], [label, -4, 2])
            self.assertEqual(association.evaluate(self.case, ambiguous)["covered"], 0)
            case = printed(header, ["Cash", "17", "9"], [label, "(4)", "2"])
            self.assertEqual(association.evaluate(case, read(self.header, ["Cash", 17, 9],
                                                            ["Debt", -4, 2]))["covered"], 0)

    def test_period_change_is_local_to_a_dense_column_but_spanning_text_is_shared(self):
        record = read(["Assets", 2024, 2022], ["Cash", 17, 9], ["Debt", -4, 2])
        stats = association.evaluate(self.case, record)
        self.assertEqual((stats["correct"], stats["unmarkedPeriod"]), (2, 2))
        case = printed(["", "Year ended", ""], *self.case["cells"], top=2)
        record = read(["", "Quarter ended", ""], self.header, ["Cash", 17, 9], ["Debt", -4, 2])
        self.assertEqual(association.evaluate(case, record)["covered"], 0)

    def test_centered_title_cannot_distinguish_repeated_periods(self):
        labels = (["", "Year ended", ""], ["Item", "2024", "2024"])
        case = printed(*labels, ["Cash", "17", "9"], top=2)
        record = read(*labels, ["Cash", 17, 9])
        self.assertEqual(association.evaluate(case, record)["covered"], 0)

    def test_preserve_section_and_all_label_columns(self):
        case = printed(["A", "B", "2024"], ["Europe", "", ""], ["Sales", "Retail", "5"], left=2)
        for section, label, correct in [("Europe", "Retail", 1), ("Asia", "Retail", 0),
                                        ("", "Retail", 0), ("Europe", "Wholesale", 0)]:
            record = read(case["cells"][0], [section, "", ""], ["Sales", label, 5])
            self.assertEqual(association.evaluate(case, record)["correct"], correct)

    def test_omitted_cell_currency_and_changed_section_scale_are_risks(self):
        case = printed(["Item", "Q1"], ["USD in millions", ""], ["Sales", "$2"])
        for section, marker in [("USD in billions", "$2"), ("USD in millions", "2")]:
            record = read(["Item", "Q1"], [section, ""], ["Sales", 2], display=[[], [], ["Sales", marker]])
            stats = association.evaluate(case, record)
            self.assertEqual((stats["correct"], stats["unmarkedScale"]), (0, 1))
        record = read(["Item", "Q1"], ["USD in millions", ""], ["Sales", 2], display=case["cells"])
        self.assertEqual(association.evaluate(case, record)["correct"], 1)

    def test_typed_sign_and_percent_and_per_position_new_risks(self):
        case = printed(self.header, ["Change", "(30%)", "25%"])
        first = read(self.header, ["Change", .30, .25], percent=[(1, 1), (1, 2)])
        second = read(self.header, ["Change", -.30, .25], percent=[(1, 1)])
        stats = association.evaluate(case, second)
        self.assertEqual((stats["covered"], stats["correct"], stats["unmarkedValue"]), (2, 1, 1))
        a, b = (association.risks(case, record) for record in (first, second))
        self.assertEqual(a["sign"], {(1, 1)})
        self.assertEqual(b["scale"] - a["scale"], {(1, 2)})

    def test_strict_extras_include_dash_replacements_and_new_rows_but_exclude_flags(self):
        case = printed(self.header, ["Cash", "17", "—"])
        record = read(self.header, ["Cash", -17, 0], ["Added", 5, 6], flags=[(2, 1)])
        stats = association.evaluate(case, record)
        self.assertEqual((stats["unmarkedWrong"], stats["unmarkedExtra"], stats["unmarked"]), (1, 2, 3))

    def test_unsupported_unknown_or_non_numeric_evidence_stays_in_denominator(self):
        for record in ({}, read(self.header, ["Cash", "17", ""], ["Debt", False, "2"]),
                       read(self.header, ["Cash", 17, 9], ["Debt", -4, 2], blocks=2)):
            stats = association.evaluate(self.case, record)
            self.assertEqual((stats["amounts"], stats["correct"]), (4, 0))
        for case in [printed(["17"], top=0, left=0), printed(["Cash", "17"], top=0)]:
            stats = association.evaluate(case, read(["Cash", 17]))
            self.assertEqual((stats["amounts"], stats["covered"]), (1, 0))
        bad = read(self.header)
        del bad["automatic"]["orange"]
        with self.assertRaisesRegex(ValueError, "orange"):
            association.evaluate(self.case, bad)


if __name__ == "__main__":
    unittest.main()
