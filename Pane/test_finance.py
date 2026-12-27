"""Exercise the local financial checks without OCR, a running helper, or Excel."""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from finance import (AUTO, IT, US, balance, convention, hints, infer, parse,
                     reconcile, relations, validate_converted)
from finance_formats import _quantity_heading, _unit_count_heading


def fixture(name):
    return json.loads((HERE.parent / "Tests" / (name + ".json")).read_bytes())["cells"]


# Two signed operands followed by the printed result.
SUM = ((0, 0, 1), (0, 1, 1), (0, 2, -1))


class AmountTests(unittest.TestCase):
    def test_unit_count_headings(self):
        for heading in ("1 units", "12,000 units", "1" * 250 + " units"):
            self.assertTrue(_unit_count_heading(heading), heading)
        for heading in (" units", "0 units", "01 units", "١ units", "1.5 units",
                        "1  units", "12 units sold", "1" * 250 + " unitX"):
            self.assertFalse(_unit_count_heading(heading), heading)

    def test_quantity_headings(self):
        for heading in ("qd", "qs", "quantity", "total quantity", "quantity requested",
                        "total quantity supplied", "a" * 246 + " quantity"):
            self.assertTrue(_quantity_heading(heading), heading)
        for heading in ("q", "qds", "quantity2", "net total quantity", "quantity per item",
                        "α quantity", "quantity  supplied", "a" * 246 + " quantitx"):
            self.assertFalse(_quantity_heading(heading), heading)

    def test_section_qualifier_can_be_absent_from_total(self):
        rows = [["Taxes", "2025"], ["Current tax (benefit)", ""],
                ["Local", "4"], ["Federal", "5"], ["Total current tax", "9"]]
        self.assertIn(((2,1,1),(3,1,1),(4,1,-1)),list(relations(rows)))
        self.assertEqual(list(relations(rows, masked_rows={1})), [])

    def test_printed_units_and_precision(self):
        for raw, mode, number, half, unit in [
            ("0", AUTO, "0", ".5", ""),
            ("$ (126)", AUTO, "-126", ".5", "$"),
            ("(€1.250,30)", IT, "-1250.30", ".005", "€"),
            ("−4,20", AUTO, "-4.20", ".005", ""),
            ("（2.30％）", US, "-2.30", ".005", "%"),
            ("1,000", US, "1000", ".5", ""),
            ("1,000", IT, "1", ".0005", ""),
            ("+4.105%", US, "4.105", ".0005", "%"),
            ("–120", AUTO, "-120", ".5", ""),
            ("(¥1 200)", AUTO, "-1200", ".5", "¥"),
            ("1 234,50 €", AUTO, "1234.50", ".005", "€"),
            ("$.50", AUTO, ".50", ".005", "$"),
            ("–,25%", AUTO, "-.25", ".005", "%"),
        ]:
            with self.subTest(raw=raw, mode=mode):
                self.assertEqual(parse(raw, mode), (Decimal(number), Decimal(half), unit))

    def test_never_guess(self):
        for raw in ["", "  ", "—", "N/A", "1,234", "4.105%", "007", "1,2,3",
                    "(123", "(-3)", "=10+1", "1234567890123456", "0" * 65]:
            with self.subTest(raw=raw):
                self.assertIsNone(parse(raw, AUTO))
        self.assertIsNone(parse("100", "text"))
        self.assertIsNone(parse("1,23", US))
        self.assertIsNone(parse("1.23", IT))

    def test_rounding_depends_on_each_printed_place(self):
        # For 1.5 + 2.00 the tolerance including a two-place result is
        # .05 + .005 + .005 = .06, inclusive at either boundary.
        for left, right, accepted, rejected in [
            ("1.5", "2.00", "3.56", "3.57"),
            ("1.5", "2.00", "3.44", "3.43"),
            ("(1.5)", "(2.00)", "(3.56)", "(3.57)"),
            ("1.0", "2.0", "3.10", "3.11"),
            ("1.049", "2.400", "3.5", "3.6"),
            ("10", "(2)", "7", "6"),
            ("1.00", "2.00", "3.01", "3.02"),
        ]:
            for result, expected in [(accepted, "rounded"), (rejected, "different")]:
                with self.subTest(terms=(left, right, result)):
                    self.assertEqual(balance([[left, right, result]], SUM, [US]*3), expected)
        self.assertEqual(balance([["0.1", "0.2", "0.30"]], SUM, [US]*3), "exact")

    def test_small_fraction_does_not_disappear_in_a_large_balance(self):
        cells = [["999999999999999","0.00000000000001","999999999999999"]]
        self.assertEqual(balance(cells, SUM, [US]*3), "rounded")

    def test_no_missing_term_or_mixed_unit_arithmetic(self):
        for row in [["", "2", "2"], ["1", "—", "1"], ["3", "(3)", ""],
                    ["1", "2%", "3"], ["$1", "€2", "3"], ["1,000", "2", "3"]]:
            with self.subTest(row=row):
                self.assertIsNone(balance([row], SUM, [AUTO]*3))
        self.assertEqual(balance([["$1", "2", "$3"]], SUM, [AUTO]*3), "exact")

    def test_hypothetical_edit_does_not_rewrite_source(self):
        rows = [["1,23", "(0.01)", "1.72"]]
        modes = [IT, US, US]
        self.assertEqual(balance(rows, SUM, modes), "different")
        self.assertEqual(balance(rows, SUM, modes, (0, 2, "1.22")), "exact")
        self.assertEqual(balance(rows, SUM, modes, (0, 2, "1.23")), "rounded")
        self.assertEqual(rows, [["1,23", "(0.01)", "1.72"]])


class RelationshipTests(unittest.TestCase):
    def test_labelled_subtotals_and_grand_total(self):
        rows = [["Metric", "2023"], ["Current:", ""], ["A", "12"], ["B", "8"],
                ["Total current", "20"], ["Deferred:", ""], ["C", "5"], ["D", "10"],
                ["Total deferred", "15"], ["Grand total", "35"]]
        equations = list(relations(rows))
        self.assertEqual([[r for r, _, _ in eq] for eq in equations],
                         [[2, 3, 4], [6, 7, 8], [4, 8, 9]])
        self.assertTrue(all(balance(rows, eq, [AUTO]*2) == "exact" for eq in equations))

    def test_blank_or_redacted_amount_cannot_turn_into_a_partial_subtotal(self):
        rows = [["Item", "2024"], ["A", "33"], ["B", ""], ["C", "10"],
                ["D", "15"], ["Total", "30"]]
        for eq in relations(rows):
            self.assertIsNone(balance(rows, eq, [AUTO]*2))
        rows = [["Item", "2023", "2022"], ["A", "", "11"], ["B", "6", "4"],
                ["Total", "10", "15"]]
        self.assertCountEqual([balance(rows, eq, [AUTO]*3) for eq in relations(rows)],
                              [None, "exact"])

    def test_no_arbitrary_subset_or_direction(self):
        for rows in [[], [["Only"]], [["A", "B", "C"], ["1", "2", "3"]],
                     [["In", "Out", "Net"], ["11", "3", "8"]],
                     [["In", "Out", "In", "Net"], ["11", "-3", "11", "8"]]]:
            with self.subTest(rows=rows):
                self.assertEqual(list(relations(rows)), [])

    def test_signed_variance_and_italian_balances(self):
        rows = fixture("AutomaticFixtures/budget")
        self.assertEqual([balance(rows, eq, infer(rows)) for eq in relations(rows)], ["exact"]*7)
        rows = [["Metric", "2024"], ["Saldo iniziale", "200,00"], ["A", "10,00"],
                ["B", "(23,00)"], ["Saldo finale", "187,00"]]
        eq, = relations(rows)
        self.assertEqual(balance(rows, eq, infer(rows)), "exact")

    def test_cash_uses_only_populated_equations(self):
        rows = fixture("ReaderFixtures/cash")
        equations = list(relations(rows))
        self.assertEqual(convention(rows, equations), US)
        self.assertEqual(infer(rows), [US]*4)
        outcomes = Counter(balance(rows, eq, infer(rows)) for eq in equations)
        self.assertEqual(outcomes["exact"], 11)
        self.assertEqual(outcomes["rounded"] + outcomes["different"], 0)

    def test_sparse_activity_is_not_summed_as_zero(self):
        rows = fixture("AutomaticFixtures/financing")
        eqs = list(relations(rows))
        self.assertEqual([[r for r, _, _ in eq] for eq in eqs], [[1, 7, 8]]*4)
        self.assertEqual(infer(rows)[1:], [US]*4)
        self.assertTrue(all(balance(rows, eq, infer(rows)) == "exact" for eq in eqs))

    def test_uniform_scaling_alone_cannot_disambiguate_a_rollforward(self):
        rows = fixture("AutomaticFixtures/financing")
        for mode, separator in [(US, ","), (IT, ".")]:
            with self.subTest(mode=mode):
                table = [[s.replace(",", separator) for s in row] for row in rows]
                self.assertEqual(infer(table)[1:], [mode]*4)
                # Opening + movement = closing holds under both conventions.
                # Removing every ungrouped payment removes the evidence for scale.
                summary = [table[i] for i in (0, 1, 7, 8)]
                self.assertIsNone(convention(summary, relations(summary)))
                self.assertEqual(infer(summary)[1:], [AUTO]*4)

    def test_independent_and_unopposed_locale_evidence(self):
        rows = [["In", "Out", "Net"], ["100", "(1,200)", "(1,100)"],
                ["200", "(1,500)", "(1,300)"], ["100", "(1.200)", "(1.100)"]]
        a, b, opposite = relations(rows)
        self.assertIsNone(convention(rows, [a]))
        self.assertIsNone(convention(rows, [a, a]))
        self.assertEqual(convention(rows, [a, b]), US)
        self.assertIsNone(convention(rows, [a, b, opposite]))
        mirrored = [[s.replace(",", ".") for s in row] for row in rows[:3]]
        self.assertEqual(convention(mirrored, relations(mirrored)), IT)


class StatementTests(unittest.TestCase):
    def report(self, rows):
        original = [row[:] for row in rows]
        result = reconcile(rows, original, {}, lambda targets: {})
        self.assertEqual(rows, original)
        return result

    def check_counts(self, rows, exact=0, rounded=0, different=0):
        result = self.report(rows)
        self.assertEqual((result["exact"],result["rounded"],result["different"]),
                         (exact,rounded,different), result)
        return result["issues"]

    def test_signed_and_unsigned_costs_mixed_headers_and_declining_sales(self):
        rows = [["P&L", "Notes", "FY 2025E", "2024A"],
                ["Revenue", "13", "120", "100"], ["Revenue YoY growth", "4", "20%", ""],
                ["COGS", "1", "(48)", "40"], ["Gross profit", "2", "72", "60"],
                ["Gross margin (%)", "3", "60%", "60%"],
                ["Total operating expenses", "", "(12)", "10"],
                ["Operating income", "9", "60", "50"], ["Operating margin", "5", "50%", "50%"]]
        self.check_counts(rows, exact=9)
        rows[3][2] = "(58)"
        self.assertEqual(self.check_counts(rows, exact=8, different=1), [[4,2]])
        table = [["Metric","2023","2024E"],["Net sales","200","150"],["Growth","","(25%)"]]
        self.check_counts(table, exact=1)
        table[2][2] = "25%"
        self.assertEqual(self.check_counts(table, different=1), [[2,2]])

    def test_itemized_operating_expenses_only_when_all_terms_known(self):
        rows = [["Metric","2025"],["Gross profit","140"],["R&D","(10)"],
                ["SG&A","30"],["Income from operations","100"]]
        self.check_counts(rows, exact=1)
        rows[3][1] = "36"
        self.check_counts(rows, different=1)
        rows[3][0] = "Acquisition headcount"
        self.check_counts(rows)

    def test_do_not_deduct_opex_twice_when_a_total_is_printed(self):
        rows = [["Metric","2025"],["Gross profit","140"],["R&D","(10)"],
                ["SG&A","(30)"],["Total operating expenses","(40)"],
                ["Operating profit","100"]]
        self.check_counts(rows, exact=1)
        rows[-1][1] = "60"
        self.assertEqual(self.check_counts(rows, different=1), [[5,1]])

    def test_existing_financial_examples(self):
        self.check_counts(fixture("ReaderFixtures/pnl"), exact=4)
        self.check_counts(fixture("ReaderFixtures/us-grid"), rounded=7)
        self.check_counts(fixture("ReaderFixtures/it-grid"), rounded=3)

    def test_ratio_uses_precision_of_both_amounts_and_the_percentage(self):
        # 33.7% is plausible when both amounts are rounded to whole units.
        rows = [["Item","2024"],["Revenue","100"],["Gross profit","33"],
                ["Gross margin","33.7%"]]
        self.check_counts(rows, rounded=1)
        rows[1][1] = "100.00"
        rows[2][1] = "33.00"
        self.assertEqual(self.check_counts(rows, different=1), [[3,1]])
        rows[2][1],rows[3][1] = "(33.33)", "(33.3%)"
        self.check_counts(rows, rounded=1)
        rows[3][1] = "(33.33%)"
        self.check_counts(rows, exact=1)

    def test_growth_precision_and_no_arbitrary_period_pairing(self):
        rows = [["Fiscal year","FY2022","FY2023","FY2025"],["Revenue","150","200","201"],
                ["Sales growth","","33.3%","50%"]]
        self.check_counts(rows, rounded=1)
        for headings in [["2023A","2023E","2024E"], ["Q1 2023","Q2 2023","Q1 2024"],
                         ["Budget","Actual","Change"], ["2023","2025","2027"]]:
            with self.subTest(headings=headings):
                rows[0][1:] = headings
                self.check_counts(rows)

    def test_skip_invalid_rates_denominators_missing_or_conflicting_labels(self):
        for denominator,numerator,margin in [
                ("0","20","10%"), ("(50)","20","10%"), ("$100","€20","10%"),
                ("100","20","10"), ("100","20%","10%"), ("","10","30%")]:
            with self.subTest(denominator=denominator,numerator=numerator,margin=margin):
                self.check_counts([["Item","2024"],["Revenue",denominator],
                                   ["EBITDA",numerator],["EBITDA margin",margin]])
        self.check_counts([["Item","2024"],["Revenue","200"],["Net sales","400"],
                           ["COGS","80"],["Gross profit","90"],["Gross margin","33%"]])
        self.check_counts([["Item","2024"],["Revenue","200"],["COGS","80"],
                           ["Restructuring","15"],["Gross profit","105"]])

    def test_balance_sheet_partial_data_and_separate_minority_interest(self):
        rows = [["Balance sheet","2025"],["Assets",""],["Current assets","100"],
                ["Non-current assets","20"],["Total assets","120"],["Total liabilities","40"],
                ["Total shareholders’ equity","80"],["Total liabilities & equity","120"]]
        self.check_counts(rows, exact=3)
        rows[5][1] = "49"
        self.assertEqual(self.check_counts(rows, exact=2, different=1), [[7,1]])
        rows.insert(7, ["Non-controlling interests", "5"])
        self.check_counts(rows, exact=2)
        self.check_counts([["Metric","2024"],["Assets","101"],["Liabilities","120"],
                           ["Equity","(20)"]], rounded=1)
        self.check_counts([["Metric","2024"],["Total liabilities","120"],["Equity","(20)"],
                           ["Total liabilities and equity","100"]], exact=1)

    def test_rollforward_and_previous_year_tie_both_directions(self):
        rows = [["Cash flows","FY2024","FY2023"],["Opening balance","110","100"],
                ["Receipts","60","50"],["Payments","40","(40)"],["Closing balance","130","110"]]
        self.check_counts(rows, exact=3)
        reverse = [[name,b,a] for name,a,b in rows]
        self.check_counts(reverse, exact=3)
        reverse[1][2],reverse[4][2] = "120","140"
        self.assertEqual(self.check_counts(reverse, exact=2, different=1), [[1,2]])
        reverse[0][2] = "FY2026"
        self.check_counts(reverse, exact=2)

    def test_cash_flow_uses_reported_movement_and_fx_once(self):
        rows = [["Cash flows","2025"],["Cash and cash equivalents, beginning of year","100"],
                ["Operating cash flow","60"],["Investing activities","(20)"],
                ["Net change in cash","40"],["FX effect","(3)"],
                ["Cash and cash equivalents, end of year","137"]]
        self.check_counts(rows, exact=1)
        rows[5][1] = ""
        self.check_counts(rows)

    def test_closeup_cannot_force_exact_margin_when_rounding_explains_it(self):
        rows = [["Item","2024"],["Sales","100"],["EBITDA","33"],["EBITDA margin","33.7%"]]
        second = [row[:] for row in rows]
        second[3][1] = "33.0%"
        choices = {"3:1":{"value":"33.7%", "uncertain":True, "passes":0}}
        result = reconcile(rows,second,choices,lambda cells: {p:("33.0%",99) for p in cells})
        self.assertEqual(result["rounded"],1)
        self.assertEqual(result["probes"],0)
        self.assertEqual(choices["3:1"]["value"],"33.7%")


class FormatTests(unittest.TestCase):
    def test_fx_ignores_unrelated_amounts_in_same_year_column(self):
        for rate in ("EUR/USD","EURUSD","FX rate","Exchange rate","Tasso di cambio"):
            rows = [["Metric","2023","2024"],["Net income","1,200.00","1,300.00"],
                    [rate,"1,082","1,053"]]
            self.assertEqual(infer(rows)[1:], [AUTO,AUTO])
        rows = [["Currency","Rate"],["USD/EUR","1,082"],["USD/CAD","1.23456"],["USD/JPY","152.15"]]
        self.assertEqual(infer(rows)[1],AUTO)

    def test_currency_marker_alone_cannot_override_conflicting_decimals(self):
        rows = [["Product","Unit price ($)","Discount"],["A","$1,250","2,5%"],["B","$2,100","3,5%"]]
        self.assertEqual(infer(rows)[1],AUTO)

    def test_one_damaged_group_cannot_choose_the_scale_for_an_entire_currency_table(self):
        for code,mark in [("JPY","¥"),("GBP","£"),("EUR","€")]:
            cells = [[code,"FY 2023","FY 2024"],["A",mark+"125,600",mark+"204,100"],
                     ["B",mark+"900,700","·960,500"],["Total",mark+"1.026.300","·1,164,600"]]
            modes = hints(cells,None)["rowModes"]
            self.assertEqual(modes[1][1:],["text","text"])
            self.assertEqual(modes[2][1],"text")
            report = validate_converted(cells,cells,[[False]*3 for _ in cells],AUTO)[0]
            self.assertIn([1,1],report["scaleRisk"])
            self.assertIn([2,2],report["unconverted"])
            self.assertIn([3,2],report["unconverted"])

    def test_amount_evidence_stays_local_and_preserves_conflicting_text(self):
        rows = [["Metric","2023","2024"],["Cash","12,340","10,880"],
                ["Inventories","13,400","14.870"],["Payables","24,890","30,220"],
                ["Total assets","330,111","400,500"],["EUR/USD","1,082","1,053"]]
        result = hints(rows,None)["rowModes"]
        self.assertEqual(result[1][1:], [US,US])
        self.assertEqual(result[2][1:], [US,"text"])
        self.assertEqual(result[5][1:], [AUTO,AUTO])
        # Similar-looking price quotes alone provide no evidence of grouping.
        quotes = [["Type","2023","2024"],["A","12,340","10,880"],
                  ["B","13,400","14,870"],["C","24,890","30,220"]]
        self.assertEqual(hints(quotes,None)["columnModes"],[AUTO]*3)

    def test_repeated_broken_groups_expose_fragment_column(self):
        cells = [["Statement","2024","","2023"],["Cash","10,","123","12,876"],
                 ["Payables","4.","111","18,240"],["Net income","9","28,901","15,567"]]
        report, = validate_converted(cells,cells,[[False]*4 for _ in cells],AUTO)
        self.assertEqual(report["scaleRisk"], [[1,1],[1,2],[2,1],[2,2],[3,1]])
        self.assertEqual(hints(cells,None)["rowModes"][3][1],"text")

    def test_ambiguous_yields_never_borrow_grouping_from_other_columns(self):
        for rate,change,change2,mode in [("4.105%", "+2,5", "-1,3", IT),
                                         ("4,105%", "+2.5", "-1.3", US),
                                         ("（４．１０５％）", "+2,5", "-1,3", IT)]:
            with self.subTest(rate=rate):
                rows = [["Issue","Yield","Move (bp)"],["A",rate,change],["B",rate,change2]]
                self.assertEqual(infer(rows)[1:], [AUTO,mode])
        self.assertEqual(infer([["Name","Amount","Yield"],["A","$500","4,105%"],
                                ["B","$200","4,080%"]])[2], AUTO)
        self.assertEqual(infer([["Name","Yield","Move"],["A","4,105%","2,5"],
                                ["B","4,080%","1,3"]])[1], IT)

    def test_mixed_currency_columns_do_not_use_each_others_grouping(self):
        rows = [["Item","EUR","USD"],["A","€1.234","$1,220.00"],["B","€3.200","$3,370.00"]]
        self.assertEqual(infer(rows)[1:], [AUTO,US])
        rows.append(["C","€5.105,30","$5,310.00"])
        self.assertEqual(infer(rows)[1:], [IT,US])

    def test_stacked_year_block_cannot_turn_a_rate_into_thousands(self):
        rows = [["Sales", "1,234.56"], ["",""], ["Issue","2024"],
                ["A","4,105%"],["B","4,080%"]]
        self.assertEqual(hints(rows,[1,3])["rowModes"][-1][1], AUTO)

    def test_ambiguous_columns_and_identifiers(self):
        rows = [["ID", "US", "Italy", "Unknown"], ["00520", "1,234.56", "1.234,56", "3,520"],
                ["12", "1,234", "1.234", "0.100"]]
        self.assertEqual(hints(rows, None), {"columnModes": ["text", US, IT, AUTO]})
        self.assertEqual(infer([["Code", "Price"], ["1,234.56", "1,234"]]), ["text", AUTO])
        self.assertEqual(infer(fixture("ReaderFixtures/sparse"))[1:], ["text", AUTO, AUTO, AUTO])
        self.assertEqual(infer(fixture("AutomaticFixtures/invoices"))[0], "text")
        self.assertEqual(infer(fixture("AutomaticFixtures/spreads"))[1:3], [US, US])
        self.assertEqual(infer(fixture("ReaderFixtures/fx"))[1:3], [US, US])

    def test_stacked_tables_preserve_distinct_styles(self):
        rows = [["Item", "Value"], ["A", "1,024.80"], ["", ""],
                ["Fattura", "Valore"], ["0030", "1.024,80"], ["", ""],
                ["Item", "2024"], ["B", "1,200"], ["C", "2,300"]]
        self.assertEqual(hints(rows, [2, 2, 3])["rowModes"],
                         [[US, US]]*2 + [[AUTO, AUTO]] + [["text", IT]]*2 + [[AUTO, AUTO]]*4)

    def test_year_headings_alone_do_not_justify_borrowing_a_style(self):
        first = [["Value", "1,024.80"], ["", ""]]
        for companion in [
            [["Item", "2024"], ["A", "1,234"], ["B", "2,300"]],
            [["Item", "2024"], ["A", "1,234"]],
            [["Item", "Price"], ["A", "1,234"], ["B", "2,300"]],
            [["Item", "2024"], ["A", "1.234"], ["B", "2.300"]],
            [["Item", "2024"], ["A", "1,234"], ["B", "2,300"], ["C", "12,20"]],
            [["ID", "2024"], ["1,234", "2,300"]],
        ]:
            with self.subTest(companion=companion):
                result = hints(first + companion, [1, len(companion)])
                self.assertEqual(result["rowModes"][-1][-1], AUTO)

    def test_annual_accounting_line_uses_its_own_evidence(self):
        rows = [["Item","2022","2023","2024"],["Operating income","8,540","13,430","10,500"]]
        self.assertEqual(infer(rows)[1:], [US]*3)
        for name in ("Net margin","Revenue per unit","USD/JPY","Exchange rate","Other"):
            rows[1][0] = name
            self.assertEqual(infer(rows)[1:], [AUTO]*3)

    def test_attribution_requires_the_same_literal_income_kind(self):
        base, other = "Comprehensive", "Other comprehensive"
        for title, minority, parent, expected in [
                (base, base, base, US), (other, other.upper(), other, US),
                (other, base, other, AUTO), (other, other, base, AUTO), (base, other, other, AUTO),
                ("Comprehens.ve", base, base, AUTO), (base, base + "?", base, AUTO),
                (base, base, base + "|", AUTO)]:
            with self.subTest(title=title, minority=minority, parent=parent):
                heading = title + " income (loss), net of taxes"
                rows = [[heading, "", ""], [heading, "1,550", "(1,310)"],
                        [minority + " (income) loss attributable to non-controlling interests", "(200)", "120"],
                        [parent + " income (loss) attributable to Example", "1,350", "(1,190)"]]
                self.assertEqual(hints(rows, [4])["rowModes"][-1][1:], [expected, expected])

    def test_same_column_different_currency_and_id_rows(self):
        for rows in [
                [["Price","Cost"],["A","$1,200.00"],["B","€1.250"]],
                [["Currency","Cost"],["USD","1,200.00"],["EUR","1.250"]],
                [["Product","Currency","Cost"],["A","USD","1,200.00"],["B","EUR","1.250"]]]:
            self.assertEqual(infer(rows)[-1], AUTO)
        rows = [["Item","2023","2024"],["Code","1.200","1.100"],["Price","$1,200.00","$1,300.00"]]
        self.assertEqual(hints(rows,None)["rowModes"][1], ["text"]*3)

    def test_invalid_masks_cannot_reach_conversion(self):
        rows = [["Item","2025"],["A",""]]
        for masks in [[],[1],[["1:2"]],[["1:0"]],[["-1:1"]],[["1:1"],[]]]:
            with self.subTest(masks=masks), self.assertRaises(ValueError):
                hints(rows,None,masks)

    def test_boundaries_must_match_blank_separators(self):
        for sizes in [[1, 1], [True, 1], [0, 2], [1, 2], "abc"]:
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                hints([["A"], ["not blank"], ["B"]], sizes)


class StatementFormatTests(unittest.TestCase):
    @staticmethod
    def report(rows,values):
        return validate_converted(rows,values,[[False]*len(row) for row in rows],AUTO,
                                  inferred=hints(rows,None))[0]

    def test_reviewed_dollar_amount_still_checks_the_actual_gross_profit(self):
        rows = [["","2025","2024"],["Revenue","$ 900 $","850"],
                ["Cost of sales","200","200"],["Gross profit","600","650"]]
        values = [["",2025,2024],["Revenue",900,850],["Cost of sales",200,200],["Gross profit",600,650]]
        report = self.report(rows,values)
        self.assertEqual(report["issues"],[[3,1]])
        self.assertEqual((report["exact"],report["different"]),(1,1))
        self.assertEqual(report["groupingReview"],[[1,1]])
        self.assertEqual(rows[1][1],"$ 900 $")
        rows[3][1], values[3][1] = "700", 700
        report = self.report(rows,values)
        self.assertEqual(report["exact"],2)
        self.assertEqual(report["groupingReview"],[[1,1]])
        self.assertNotIn("balanced",report)

    def test_grouped_draft_is_block_local_and_never_corroboration(self):
        pairs = [["Zone","Fee"],["A","6,325"],["B","5,470"],["C","4,615"],["D","3,710"]]
        stacked = [["Item","Code"],["One","0123"],["",""]] + pairs
        inferred = hints(stacked,[2,5])
        points = [[r,1] for r in range(1,5)]
        self.assertEqual(inferred["groupingReview"], {3:points})
        self.assertEqual([line[1] for line in inferred["rowModes"][4:]], [US]*4)
        converted = [row[:] for row in stacked]
        for r,c in points:
            converted[3+r][c] = int(pairs[r][c].replace(",",""))
        for mode in (AUTO,IT,US,"text"):
            a,b = validate_converted(stacked,converted,[[False]*2]*8,mode,[2,5],inferred=inferred)
            self.assertFalse(a.get("groupingReview"))
            self.assertEqual(b.get("groupingReview"),points if mode==AUTO else None)
            self.assertFalse(b.get("balanced") or b.get("groupedUS"))
        self.assertNotIn("groupingReview", hints(pairs+[["E",""]],None,[["5:1"]]))
        self.assertNotIn("groupingReview",hints([["Group","Fees (USD millions)"]]+pairs[1:],None))
        for raw in ("8,40","9.90","EUR 8,500","8,500%"):
            self.assertNotIn("groupingReview", hints(pairs+[["E",raw]],None),raw)
        self.assertNotIn([5,1],hints(pairs+[["E","| 9,745"]],None).get("groupingReview",{}).get(0,[]))

    def test_annual_draft_needs_multiple_distinct_matching_rows(self):
        body = [[letter,f"{i},240",f"{i},550"] for i,letter in enumerate("ABCDE",1)]
        def reviewed(title,rows):
            return hints([title]+rows,None).get("groupingReview",{}).get(0,[])
        years = ["Region","2019","2020"]
        self.assertEqual(len(reviewed(years,body)),10)
        for other in ("Weight (kg)","Exchange rates","IDs","SKU","EUR","Yields","Price per unit"):
            self.assertFalse(reviewed([other]+years[1:],body),other)
        self.assertFalse(reviewed(["Zone","2019","2019"],body))
        self.assertFalse(reviewed(years,body[:-1]))
        self.assertFalse(reviewed(years,body[:-1]+[["E","8,551","4,280"]]))
        self.assertFalse(reviewed(years,body[:-1]+[["EUR/USD","8,550","4,280"]]))

    def test_suggested_amounts_cannot_resolve_a_margin(self):
        rows = [["Region","2019","2020"],["A","1,240","1,550"],["B","2,240","2,550"],
                ["C","3,240","3,550"],["Sales","6,220","7,230"],["Cost of sales","1,220","2,220"],
                ["Gross margin","5,000","5,010"]]
        inferred = hints(rows,None)
        self.assertEqual(len(inferred["groupingReview"][0]),10)
        self.assertEqual(inferred["rowModes"][-1],[AUTO]*3)

    def test_schedule_requires_independent_carry_and_excludes_quotes(self):
        rows = [["Period","Opening balance","Tax expense","Cash, closing","Interest rate"],
                ["1","22,650","2,450","20,200","4,850%"],
                ["2","20,200","2,550","17,650","4,750%"],
                ["3","17,650","2,650","15,000","4,650%"],
                ["4","15,000","2,750","12,250","4,550%"]]
        expected = [[r,c] for r in range(1,5) for c in (1,2,3)]
        self.assertEqual(hints(rows,None)["groupingReview"][0],expected)
        for gap in (" ", "  ", "\t\u00a0  ", " " * 180):
            title = [*rows[0][:2],"Tax" + gap + "@ 6.25% rate",*rows[0][3:]]
            self.assertEqual(hints([title]+rows[1:],None)["groupingReview"][0],expected)
        for head in ("Tax rate","Tax code","Tax per unit","Tax @ 6% per unit","Cash, closing",
                     "Tax" + " " * 180 + "@ 6.25% per unit", "Tax@ 6.25% rate",
                     "Tax (in thousands)","Tax in EUR","Exchange rate"):
            with self.subTest(head=head):
                title = [*rows[0][:2],head,*rows[0][3:]]
                self.assertNotIn("groupingReview",hints([title]+rows[1:],None))
        for raw in ("2,55","2.550,00","2.550","EUR 2,550","2,550%","255O"):
            with self.subTest(raw=raw):
                damaged = [row[:] for row in rows]
                damaged[2][2] = raw
                self.assertNotIn("groupingReview",hints(damaged,None))
        rows[3][1] = "54,500"
        rows[2][3] = "15,000"
        self.assertNotIn("groupingReview",hints(rows,None))

    def test_cash_schedule_does_not_confirm_the_suggested_scale(self):
        rows = [["Date","Cash paid @ 6%","Interest income @ 5% rate","Principal","Carrying Value"],
                ["Jan 1","","","","$25,800"],
                ["Jul 1","5,000","3,800","1,200","24,600"],
                ["Jan 2","5,000","3,700","1,300","23,300"],
                ["Jul 2","5,000","3,600","1,400","21,900"],
                ["Jan 3","5,000","3,500","1,500","20,400"]]
        values = [rows[0]] + [[date]+[int(s.strip("$").replace(",","")) if s else "" for s in fields]
                             for date,*fields in rows[1:]]
        report = self.report(rows,values)
        self.assertEqual(report["groupingReview"],[[r,c] for r in range(2,6) for c in (1,2,3)])
        self.assertFalse(report.get("balanced"))
        self.assertTrue(report.get("groupedUS"))
        self.assertTrue(all(c == 4 for r,c in report["groupedUS"]))
        self.assertNotIn("groupingReview",hints(rows,None,[["1:1"]]))

    def test_financial_subtotal_needs_complete_independent_columns(self):
        rows = [["Interest income","2025","2024"],["Cash interest","2,356","3,249"],
                ["Other income","5,615","5,667"],["Fees","103","(1,100)"],
                ["","8,074","7,816"]]
        points = hints(rows,None)["groupingReview"][0]
        self.assertEqual(len(points),7)
        self.assertIn([3,2],points)
        self.assertNotIn([3,1],points)
        for raw in ("","7,817","7.816","7,816%","€7,816","7,816*"):
            with self.subTest(raw=raw):
                self.assertNotIn("groupingReview",hints(rows[:-1]+[["","8,074",raw]],None))
        for a,b in (("2025","FY 2025"),("Price","Cost"),("2025","ID"),("USD","EUR")):
            self.assertNotIn("groupingReview",hints([["Income",a,b]]+rows[1:],None))

    def test_trial_balance_only_proposes_clean_reconciled_side(self):
        rows = [["Account","Debit","Credit"],["Cash","4,650",""],["Rent expense","2,450",""],
                ["Equipment","7,500",""],["Income","","6,800"],["Accounts payable","","2,800"],
                ["Equity","","5,000"],["Total","14,600","14,600"]]
        for table in (rows,rows[1:]):
            self.assertEqual(len(hints(table,None)["groupingReview"][0]),8)
        rows[1][2] = "|"
        self.assertEqual(hints(rows,None)["groupingReview"][0],[[r,1] for r in (1,2,3,7)])
        rows[1][2] = "1.200,50"
        self.assertNotIn("groupingReview",hints(rows,None))
        rows[1][2] = "3,150"
        self.assertNotIn("groupingReview",hints(rows,None))
        rows[1][2] = ""
        rows[3][1] = "7,501"
        self.assertNotIn("groupingReview",hints(rows,None))

    def test_european_and_mixed_statements_do_not_borrow_english_grouping(self):
        rows = [["Inkomen","2026","2025"],["Kasopbrengsten","2,123","1,565"],
                ["Uitgaven","1,034","1,022"],["Tax","1,206","1,508"],
                ["Totaal","4,363","4,095"]]
        self.assertNotIn("groupingReview",hints(rows,None))
        amounts = [["Interest income","2025","2024"],["Cash interest","2,356","3,249"],
                   ["Other income","5,615","5,667"],["Fees","103","(1,100)"],
                   ["","8,074","7,816"]]
        for heading in ("EUR","Bedragen in euro","Thousands","CHF","USD/EUR","USD per share"):
            with self.subTest(heading=heading):
                self.assertNotIn("groupingReview",hints([[heading,"2025","2024"]]+amounts[1:],None))
        combined = amounts+[[""]*3]+rows
        self.assertEqual(list(hints(combined,[5,5])["groupingReview"]),[0])

    def test_numeric_currency_field_is_not_a_column_heading(self):
        body = [["Cash","1,300"],["Fees","3,550"],["Sales","3,225"],["Commissions","2,440"]]
        for heading in ("$42","$0","$000","2025 $000's","$1,200"):
            self.assertNotIn("groupingReview",hints([["",heading]]+body,None),heading)
        merged = [["","Fees ($)","2025 $000's"]]+[row+["1,200"] for row in body]
        self.assertNotIn("groupingReview",hints(merged,None))
        self.assertEqual(len(hints([["","Fees ($)"]]+body,None)["groupingReview"][0]),4)

    def test_calendar_counts_are_not_measurements_or_identifiers(self):
        rows = [["Year","Number of visits"],["2022","4,510"],["2023","4,144"],
                ["2024","5,800"],["2025","7,160"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[r,1] for r in range(1,5)]})
        for heading in ("Number of hours","Number of tons","Number of visits per day",
                        "Number of visits (%)","Number of IDs","Count of visits in thousands"):
            self.assertNotIn("groupingReview",hints([["Year",heading]]+rows[1:],None),heading)
        self.assertNotIn("groupingReview",hints([rows[0],["Unknown","3,810"]]+rows[2:],None))

    def test_grouped_price_schedules_require_complete_independent_support(self):
        rows = [["Price","Quantity requested","Quantity available"],["$1.25","7,700","1,200"],
                ["$1.50","7,100","2,300"],["$1.75","5,400","4,200"],
                ["$2.00","4,100","6,500"],["$2.25","3,800","8,600"]]
        points = [[r,c] for r in range(1,6) for c in (1,2)]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:points})
        self.assertEqual(hints([["Price","Qd","Qs"]]+rows[1:],None)["groupingReview"],{0:points})
        for r,c,value in [(0,1,"Quantity kg"),(0,1,"Quantity ID"),(0,2,"Quantity per unit"),
                          (0,2,"Quantity (%)"),(2,0,"$1.25"),(2,0,"€1,50"),(1,0,"1.25"),
                          (2,1,""),(2,1,"07,100"),(2,1,"7.100"),(2,1,"7,120"),(2,1,"(7,100)")]:
            changed = [row[:] for row in rows]
            changed[r][c] = value
            self.assertNotIn("groupingReview",hints(changed,None),value)

    def test_count_proposals_are_local_to_explicit_quantity_columns(self):
        rows = [["Item","Quantity","Cost"],["Alpha","3,420","$2.65"],["Beta","7,110","2.85"],
                ["Gamma","1,250","1.20"],["Delta","2,880","1.55"]]
        expected = [[r,1] for r in range(1,len(rows))]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:expected})
        for head in ("Item ID","Weight (kg)","Unit price","Quantity in thousands","Quantity per unit","Year"):
            with self.subTest(head=head):
                self.assertNotIn("groupingReview",hints([["Item",head,"Cost"]]+rows[1:],None))
        for amount,price in (("3,421","$2.65"),("03,420","$2.65"),("3.420","$2.65"),("3,420","2.65"),
                             ("3,420","$2,65"),("3,420","$2.650"),("3,420","€2.65"),("3,420%","$2.65")):
            with self.subTest(amount=amount,price=price):
                self.assertNotIn("groupingReview",hints([rows[0],["Alpha",amount,price]]+rows[2:],None))
        counts = [["District","Population"],["North","3,455"],["East","2,339"],
                  ["South","5,845"],["West","4,115"]]
        self.assertEqual(hints(counts,None)["groupingReview"],{0:expected})
        mixed = [row+[fee] for row,fee in zip(counts,["Fees","1,240","5,730","4,950","3,810"])]
        self.assertEqual(hints(mixed,None)["groupingReview"],{0:[[r,c] for r in range(1,5) for c in (1,2)]})
        for title in ("Population density","Population in millions","Account number","Postal code","Units"):
            self.assertNotIn("groupingReview",hints([["District",title]]+counts[1:],None))

    def test_complete_sections_require_explicit_captions_and_exact_totals(self):
        rows = [["","2025","2024"],["Expenses","",""],["Travel","5,325","1,650"],
                ["Supplies","(1,040)","1,300"],["","4,285","2,950"]]
        points = [[r,c] for r in range(2,5) for c in (1,2)]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:points})
        for raw in ("4,284","4,286","4.285","€4,285","4,285%","04285",""):
            with self.subTest(raw=raw):
                self.assertNotIn("groupingReview",hints(rows[:-1]+[["",raw,"2,950"]],None))
        for title in ("Costs per unit","Discount rate","Expenses (EUR)","Expenses in thousands","Expenses ID"):
            self.assertNotIn("groupingReview",hints([rows[0],[title,"",""]]+rows[2:],None))
        merged = [rows[0],["Expenses Travel","5,325","1,650"]]+rows[3:]
        self.assertNotIn("groupingReview",hints(merged,None))
        damaged = [row[:] for row in rows]
        damaged[3][1] = ""
        self.assertNotIn("groupingReview",hints(damaged,None,[["3:1"]]))

    def test_horizontal_sums_do_not_establish_a_scale(self):
        rows = [["Expenses","","",""],["Rent","6,510","5,525","12,035"],
                ["Supplies","1,050","1,450","2,500"],["Travel","3,050","1,700","4,750"]]
        values = [rows[0]] + [[s]+[int(x.replace(",","")) for x in a] for s,*a in rows[1:]]
        report = self.report(rows,values)
        self.assertEqual(report["groupingReview"],[[r,c] for r in (1,2,3) for c in (1,2,3)])
        self.assertFalse(report.get("groupedUS") or report.get("balanced"))
        for raw in ("4,751","4,749","4,75","4.750",""):
            self.assertNotIn("groupingReview",hints(rows[:-1]+[[*rows[-1][:-1],raw]],None))
        years = [["","2023","2024","2025"]]+rows
        self.assertNotIn("groupingReview",hints(years,None))
        self.assertNotIn("groupingReview",hints(rows[:2]+rows[1:2]*2,None))
        self.assertNotIn("groupingReview",hints([["Expenses per share","","",""]]+rows[1:],None))

    def test_spacing_needs_independent_matching_decimal_format(self):
        rows = [["8.24","2. 30"],["7.93","5. 45"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[0,1],[1,1]]})
        for raw in ("8. 24","8.2","8,24","8.24%","08.24","2024.01","ID","$8.24","7.93",""):
            with self.subTest(raw=raw):
                self.assertNotIn("groupingReview",hints([[raw,rows[0][1]],rows[1]],None))
        for raw in ("2 30","2. 300","2.  30","2.3 0","2, 30","02. 30","2. 30%","2. 30€",
                    "2. 30\t","2024. 03","=2. 30","+2. 30+2","12, 340","12. 340"):
            with self.subTest(raw=raw):
                self.assertNotIn("groupingReview",hints([[rows[0][0],raw],rows[1]],None))

    def test_decimal_spacing_checks_only_the_final_separator(self):
        for token in ("0"*32, "0"*33, "5,."*9+". 30", "2. ３0", "2. 30.", "2., 30", "+. 30", "2. 30%%"):
            with self.subTest(token=token):
                self.assertNotIn("groupingReview",hints([["8.24",token],["7.93","5. 45"]],None))
        for first,second in (("+2. 30%","-5. 45%"),("+2, 30%","-5, 45%")):
            mark = first[2]
            rows = [["8"+mark+"24%",first],["7"+mark+"93%",second]]
            self.assertEqual(hints(rows,None)["groupingReview"],{0:[[0,1],[1,1]]})

    def test_receipt_requires_consistent_tax_and_change(self):
        rows = [["Subtotal","25,000"],["Tax 8%","2,000"],["Total","27,000"],["Cash","35,000"],["Change","8,000"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[r,1] for r in range(5)]})
        for r,c,value in [(1,0,"Tax 108%"),(1,0,"Tax 7%"),(1,1,"2.000"),(2,1,"€27,000"),
                          (0,1,"025,000"),(4,1,"8,001"),(3,1,"35,050"),(0,0,"Unit price")]:
            altered = [row[:] for row in rows]
            altered[r][c] = value
            with self.subTest(value=value):
                self.assertNotIn("groupingReview",hints(altered,None))
        rounded = [rows[0],["Tax","2,001"],rows[2],["Paid","27,000"]]
        self.assertEqual(len(hints(rounded,None)["groupingReview"][0]),4)
        self.assertNotIn("groupingReview",hints(rounded[:-1],None))
        self.assertNotIn("groupingReview",hints(rounded[:1]+[["Tax","2,002"]]+rounded[2:],None))

    def test_item_table_needs_quantities_round_lots_and_distinct_names(self):
        rows = [["2","Tea","11,000"],["1","Rice","24,000"],["3","Soup","15,000"]]
        for sample in (rows,[[name,q,p] for q,name,p in rows]):
            self.assertEqual(hints(sample,None)["groupingReview"],{0:[[0,2],[1,2],[2,2]]})
        for first in (["2","Tea","11,010"],["3","Tea","11,000"],["01","Tea","11,000"],
                      ["2","Price per kg","11,000"],["2","Rice","11,000"],["2","Item ID","11,000"],
                      ["2","Tea","11.000"],["2","Tea","011,000"],["7%","1 Tea","11,000"]):
            self.assertNotIn("groupingReview",hints([first]+rows[1:],None),first)
        masked = [["","Tea","11,000"]]+rows[1:]
        self.assertNotIn("groupingReview",hints(masked,None,[["0:0"]]))

    def test_statement_amounts_require_exact_components_not_just_labels(self):
        margin = [["Sales","$17,000"],["Variable costs","5,300"],["Contribution margin","$11,700"]]
        self.assertEqual(hints(margin,None)["groupingReview"],{0:[[2,1]]})
        for last in ("$11,701","($11,700)","€11,700","11,700%","$11.700"):
            self.assertNotIn("groupingReview",hints(margin[:2]+[["Contribution margin",last]],None))
        split = [["Sales","$15,000"],["Credit sales (40%)","6,000"],["Cash sales (60%)","9,000"]]
        self.assertEqual(hints(split,None)["groupingReview"],{0:[[0,1],[1,1],[2,1]]})
        for name,value in (("Cash sales (60%)","9,001"),("Cash sales (61%)","9,000"),
                           ("Sales per unit (60%)","9,000"),("Cash sales (60%)","9.000")):
            self.assertNotIn("groupingReview",hints(split[:2]+[[name,value]],None))
        self.assertNotIn("groupingReview",hints([["In millions",""]]+split,None))

    def test_earnings_numerator_is_not_a_per_share_rate(self):
        rows = [["Net income","12,000"],["Less: minority","(2,500)"]]
        last = ["Net income used in diluted earnings per share","$9,500"]
        self.assertEqual(hints(rows+[last],None)["groupingReview"],{0:[[0,1],[1,1],[2,1]]})
        for title in ("Net income per share","Net income (EPS)","Net income per unit","Net income margin"):
            self.assertNotIn("groupingReview",hints(rows+[[title,last[1]]],None),title)
        self.assertNotIn("groupingReview",hints([rows[0],["Less: minority","2,500"],last],None))

    def test_factor_requires_the_same_product_in_every_row_with_printed_precision(self):
        rows = [["Year","Cash flow ($)","PV Factor (10%)","PV ($)"],["0","-90,000","1.000","-90,000"],
                ["1","20,000","0.909","18,182"],["2","30,000","0.826","24,793"]]
        self.assertEqual(hints(rows,None)["groupingReview"],
                         {0:[[1,1],[1,2],[1,3],[2,1],[2,3],[3,1],[3,3]]})
        for last in ("24,800","24,793%","24,79","24.793","(24,793)"):
            self.assertNotIn("groupingReview",hints(rows[:-1]+[[*rows[-1][:-1],last]],None),last)

    def test_parallel_amounts_require_independent_evidence(self):
        changes = [["Case","Price","Cash flow ($)","Change in Cash flow"],["Base","$45","24,000","—"],
                   ["A","$30","12,000","-12,000"],["B","$55","30,000","6,000"]]
        self.assertEqual(hints(changes,None)["groupingReview"],{0:[[1,2],[2,2],[2,3],[3,2],[3,3]]})
        self.assertNotIn("groupingReview",hints(changes[:-1]+[["B","$55","30,000","6,001"]],None))
        prices = [["Class","Quantity","Market price","Market value"],["Bond","2,500","$120","$300,000"],
                  ["Equity","8,000","$225","$1,800,000"],["Preferred","1,500","$100","$150,000"]]
        self.assertEqual(hints(prices,None)["groupingReview"],{0:[[1,1],[2,1],[3,1]]})
        for title in ("ID","Account number","Quantity (kg)","Quantity in thousands"):
            self.assertNotIn("groupingReview",hints([["Class",title,*prices[0][2:]]]+prices[1:],None))
        rows = [["Project","A ($)","B ($)","Sum ($)"],["A","-27,000","32,000","5,000"],
                ["B","-32,000","38,000","6,000"],["C","-75,000","85,000","10,000"]]
        self.assertEqual(len(hints(rows,None)["groupingReview"][0]),9)
        self.assertNotIn("groupingReview",hints(rows[:-1]+[["C","75,000","85,000","10,000"]],None))

    def test_paired_cash_flow_checks_both_periods_and_both_totals(self):
        rows = [["","2024","2023"],["Cash flows","",""],["Operating cash","5,031","3,000"],
                ["Investing cash","(3,200)","7,000"],["Financing cash","1,100","(2,500)"],
                ["Increase in cash","2,931","7,500"],["Beginning cash balance","8,000","1,300"],
                ["Ending cash balance","10,931","8,800"]]
        self.assertEqual(len(hints(rows,None)["groupingReview"][0]),12)
        for r,c,value in [(3,1,"3,200"),(4,0,"IDs"),(5,2,"7,502"),(6,1,"8,001"),(7,1,"10,899")]:
            altered = [row[:] for row in rows]
            altered[r][c] = value
            self.assertNotIn("groupingReview",hints(altered,None),value)
        self.assertNotIn("groupingReview",hints([["Sales","1,200","4,800"]]+rows,None))

    def test_paired_amounts_require_a_complete_unshifted_section(self):
        rows = [["","","(In thousands)"],["Revenues","",""],["Licenses","75,134","81,230"],
                ["Rent","3,428","5,552"],["Other","1,250","1,877"],["","79,812","88,659"]]
        self.assertEqual(len(hints(rows,None)["groupingReview"][0]),8)
        for prefix in (["Earnings","1,002","1,234"],["Revenue and","",""],["Expenses per share","",""]):
            self.assertNotIn("groupingReview",hints([prefix]+rows,None))
        self.assertNotIn("groupingReview",hints(rows[:-1]+[["","79,811","88,659"]],None))

    def test_decimal_spacing_respects_column_units_and_the_whole_grid_separator(self):
        for mark in (".",","):
            rows = [[s.replace(".",mark) for s in row] for row in
                    [["15.0","2. 50%"],["3.1","1. 55%"],["4.92","—"]]]
            self.assertEqual(hints(rows,None)["groupingReview"],{0:[[0,1],[1,1]]})
            self.assertNotIn("groupingReview",hints(rows[:2],None))
            for last in (["4"+mark+"92","1"],["4"+mark+"92%","—"],["004"+mark+"92","—"]):
                self.assertNotIn("groupingReview",hints(rows[:2]+[last],None))

    def test_receipt_quantities_attached_to_names_never_supply_missing_units(self):
        rows = [["","1 Apricot bun","9,000"],["","2 Olive roll","32,000"],["","3 Scone","24, 000"],
                ["","1 Coffee","6,500"],["","Cup","2,000"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[r,2] for r in range(4)]})
        for row in (["","1 Bag","€9,000"],["","1 Voucher","9.000"],["","1 Bread","9,010"],
                    ["","1 Weight (kg)","9,000"],["","1 Item ID","9,000"],["01","Cookie","9,000"]):
            self.assertNotIn("groupingReview",hints([row]+rows[1:],None),row)
        self.assertNotIn("groupingReview",hints(rows,None,[["1:0"]]))
        sparse = [["","Tea","11,000"],["1","Rice","24,000"],["1","Soup","15,000"],["1","Bread","18,000"]]
        self.assertNotIn("groupingReview",hints(sparse,None))

    def test_price_proposals_preserve_count_and_currency_context(self):
        rows = [["Item","Qty.","Charges"],["Belt","2","1,250"],["Cap","1","120"],["Ring","2","250"],
                ["Filter","1","1,640"],["Plug","3","1,290"],["Light","1","2,460"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[r,2] for r in (1,4,5,6)]})
        for title in ("Charge per unit","Charges kg","Euro Price","Amount ID","Exchange rate"):
            self.assertNotIn("groupingReview",hints([["Item","Qty.",title]]+rows[1:],None),title)
        for raw in ("2,46","2.460","€2,460","2,460%","02,460"):
            self.assertNotIn("groupingReview",hints(rows[:-1]+[["Light","1",raw]],None),raw)
        products = [["Product","Quantity","Unit Price"],["A","8,400","$8.90"],["B","6,710","$6.25"],
                    ["C","950","$7.50"],["D","4,510","$9.80"]]
        self.assertEqual(hints(products,None)["groupingReview"],{0:[[1,1],[2,1],[4,1]]})
        self.assertNotIn("groupingReview",hints(products[:-1]+[["D","4,510","$9,80"]],None))

    def test_repeated_prices_cannot_lend_support_to_other_quantity_columns(self):
        rows = [["Product","Unit Price","Unit Sales","Unit Price","Unit Sales"],
                ["First","$6.85","3,241","$6.99","4,568"],["Second","$8.69","5,540","$8.85","4,122"],
                ["Third","$5.25","2,300","$5.95","2,407"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[r,c] for r in range(1,4) for c in (2,4)]})
        rows[1][1] = ""
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[r,4] for r in range(1,4)]})

    def test_grouped_count_requires_matching_multiplication_in_all_rows(self):
        rows = [["Units Sold","Total Costs","Per Unit Cost"],["1","$22","$22"],
                ["5,000","$45,000","$9.00"],["3,000","$31,500","$10.50"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[2,0],[3,0]]})
        for raw in ("$31,501","$31.500","($31,500)","€31,500","31,500"):
            self.assertNotIn("groupingReview",hints(rows[:-1]+[["3,000",raw,"$10.50"]],None),raw)

    def test_period_costs_do_not_set_a_rate_or_measurement_convention(self):
        rows = [["Period","Total Costs","Machine hours"]]+[
            [name,f"${n*100:,}",f"{n:,}"] for name,n in zip("ABCDEF",(8600,7520,6300,5820,6800,3900))]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[r,2] for r in range(1,7)]})
        for head in ("Machine hours per unit","Hours (thousands)","Weight","Revenue growth","ID"):
            self.assertNotIn("groupingReview",hints([["Period","Total Costs",head]]+rows[1:],None),head)
        for amount,qty in (("390,000","3,900"),("$390,000","3,901"),("$390,000","3.900"),("€390,000","3,900")):
            self.assertNotIn("groupingReview",hints(rows[:-1]+[["F",amount,qty]],None))

    def test_cash_flows_require_consistent_periods_and_signed_dollar_series(self):
        rows = [["Year","0","1","2","3"],["North ($)","(31,000)","4,500","6,000","6,500"],
                ["East ($)","(25,000)","2,000","3,000","5,000"],["West ($)","(11,000)","2,000","4,000","4,000"]]
        self.assertEqual(len(hints(rows,None)["groupingReview"][0]),12)
        for r,c,value in ((0,3,"4"),(1,0,"ID"),(1,0,"Unit price ($)"),(1,0,"North (€)"),
                          (2,1,"25,000"),(2,2,"2.000"),(3,3,"4000%"),(3,3,"(4,000)")):
            changed = [row[:] for row in rows]
            changed[r][c] = value
            self.assertNotIn("groupingReview",hints(changed,None),value)

    def test_itemized_summary_requires_exact_balance_and_printed_tax(self):
        rows = [["Meals","41,000"],["Drinks","5,000"],["Extras","4,000"],
                ["Subtotal","50,000"],["Service charge","5,000"],["VAT 8%","4,400"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[r,1] for r in range(6)]})
        for r,c,value in ((0,1,"41,001"),(4,1,"5,100"),(5,1,"4,401"),(5,0,"VAT 108%"),(0,0,"Price per kg")):
            changed = [row[:] for row in rows]
            changed[r][c] = value
            self.assertNotIn("groupingReview",hints(changed,None),value)
        fees = [["Subtotal","","25,000"],["Service","8.00%","2,000"],["Tax","5%","1,350"],["Total","","28,350"]]
        self.assertEqual(hints(fees,None)["groupingReview"],{0:[[r,2] for r in range(4)]})
        self.assertNotIn("groupingReview",hints(fees[:-1]+[["Total","","28,351"]],None))
        self.assertNotIn("groupingReview",hints(fees[:-1],None))
        self.assertNotIn("groupingReview",hints([fees[0],["Service fee","8","2,000"]]+fees[2:],None))
        assets = [["Assets","Value"],["Cash","1,200"],["Equities","6,500"],["Bonds","2,100"],
                  ["Loan","(1,300)"],["Total value","8,500"]]
        self.assertEqual(hints(assets,None)["groupingReview"],{0:[[r,1] for r in range(1,6)]})
        self.assertNotIn("groupingReview",hints(assets[:-1]+[["Total value","8,499"]],None))

    def test_repeated_grouping_and_decimal_spaces_keep_malformed_tokens_unchanged(self):
        rows = [["1, 150, 500",""],["2, 200, 400","(3, 500)"],["1, 900, 600","1, 000"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[0,0],[1,0],[1,1],[2,0],[2,1]]})
        self.assertNotIn("groupingReview",hints(rows[:1]+[["2. 200. 400","(3, 500)"]]+rows[2:],None))
        self.assertNotIn("groupingReview",hints(rows[:1]+[["1, 000","(3, 500)"],["3, 000","1, 000"]],None))
        first = [["1,150,500",""]]
        self.assertEqual(hints(first+rows[1:],None)["groupingReview"],{0:[[1,0],[1,1],[2,0],[2,1]]})
        grid = [["0. 40","1. 55"],["1. 90","2. 70"],["0. 50","1. 55"]]
        for extra in ("1. 235","1. EUR","1. 23 0, 30","1. USD","1. -5"):
            sample = [row+[""] for row in grid]
            sample[-1][-1] = extra
            self.assertNotIn("groupingReview",hints(sample,None),extra)
        self.assertEqual(len(hints(grid,None)["groupingReview"][0]),6)
        for row in (["0, 40","1. 55"],["00. 40","1. 55"],["ID","1. 55"],["0. 40","1. 55%"]):
            self.assertNotIn("groupingReview",hints([row]+grid[1:],None))
        self.assertNotIn("groupingReview",hints([["-0.8","0.1","0.2","0. 8"]],None))
        self.assertNotIn("groupingReview",hints([["1","2","3","4"],["-0.8","0.1","0.2","0. 8"]],None))

    def test_explicit_dollars_can_follow_a_percent_axis_with_independent_scale_evidence(self):
        rows = [["Rate","Debt","Value"],["5%","$8 500","$11"],["10%","$3,500","$101"],
                ["15%","$7,200","$1,520"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[2,1],[3,1],[3,2]]})
        for r,c,s in [(1,1,"$8,500"),(1,1,"$8.500"),(3,2,"€1,520"),(2,2,"$1,01"),
                      (2,1,"$03,500"),(0,1,"Unit price"),(0,1,"Code"),(3,0,"Margin 15%")]:
            changed = [row[:] for row in rows]
            changed[r][c] = s
            self.assertNotIn("groupingReview",hints(changed,None),s)
        self.assertNotIn("groupingReview",hints([row+[""] for row in rows],None,[["1:3"]]))

    def test_percentages_only_corroborate_their_own_exact_dollar_breakdown(self):
        rows = [["Region","Amount ($)","%"],["A","12,500","50%"],["B","7,500","30"],
                ["C","5,000","20"],["Total","25,000","100"]]
        points = [[r,1] for r in range(1,5)]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:points})
        for r,c,s in [(2,1,"7,499"),(2,2,""),(2,2,"29.99"),(4,2,"101"),(4,1,"25,001"),(0,1,"Unit price ($)")]:
            changed = [row[:] for row in rows]
            changed[r][c] = s
            self.assertNotIn("groupingReview",hints(changed,None),s)
        paired = [row+row[1:] for row in rows]
        paired[2][3] = "7,501"
        self.assertEqual(hints(paired,None)["groupingReview"],{0:points})

    def test_signed_balance_requires_the_same_equation_in_three_distinct_rows(self):
        rows = [["Desk","Budget ($)","Rate","Actual ($)","Variance"],
                ["A","20,000","12.5%","22,000","(2,000)"],["B","18,000","4.0%","14,500","3,500"],
                ["C","13,625","9.2%","17,600","(3,975)"]]
        points = [[r,c] for r in range(1,4) for c in (1,3,4)]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:points})
        for r,c,s in [(3,4,"3,975"),(3,4,"(3,974)"),(2,1,"18.000"),(0,1,"Budget"),
                      (0,4,"Margin"),(0,3,"Price ($)"),(0,4,"Account number")]:
            changed = [row[:] for row in rows]
            changed[r][c] = s
            self.assertNotIn("groupingReview",hints(changed,None),s)
        self.assertNotIn("groupingReview",hints(rows[:3]+[rows[1]],None))

    def test_split_date_needs_single_scale_distinct_years_and_clean_amounts(self):
        rows = [["","January 31,",""],["(In thousands)","2025","2024"],["Profit","12,450","7,900"],
                ["Costs","2,250","1,250"],["Taxes","(1,930)","(1,150)"]]
        points = [[r,c] for r in range(2,5) for c in (1,2)]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:points})
        for r,c,s in [(0,1,"31 January"),(0,1,"January"),(1,0,"Units in thousands"),(1,0,""),
                      (1,1,"2024"),(1,1,"2025 2024"),(2,1,"12.450"),(3,1,"2,25"),
                      (4,0,"Tax (millions)"),(4,1,"€1,930")]:
            changed = [row[:] for row in rows]
            changed[r][c] = s
            self.assertNotIn("groupingReview",hints(changed,None),s)
        rows[3][0] = "Rate"
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[2,1],[2,2],[4,1],[4,2]]})

    def test_count_axis_can_ground_fraction_repairs_but_not_ambiguous_three_places(self):
        for mark in (".",","):
            rows = [[s.replace(".",mark) for s in row] for row in
                    [["4","0. 234","0.55"],["6","0. 482","0.76"],["12","0. 915","0. 42"]]]
            points = [[0,1],[1,1],[2,1],[2,2]]
            self.assertEqual(hints(rows,None)["groupingReview"],{0:points})
            for raw in ("2. 400","2, 400","00. 400","-0. 400","0. 10 0. 20","0. 40%"):
                self.assertNotIn([3,1],hints(rows+[["19",raw,""]],None).get("groupingReview",{}).get(0,[]))
            self.assertNotIn("groupingReview",hints([["ID","",""]]+rows,None))
            self.assertNotIn("groupingReview",hints([["007","",""]]+rows,None))
            self.assertNotIn("groupingReview",hints([row[:2] for row in rows],None))

    def test_scaled_subtotals_need_two_independent_exact_periods(self):
        rows = [["(Thousands of dollars)","",""],["","2025","2024"],
                ["West","1,860","3,310"],["East","2,165","1,720"],
                ["South","(1,225)","(1,180)"],["Total","2,800","3,850"]]
        points = [[r,c] for r in range(2,6) for c in (1,2)]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:points})
        for r,c,value in [(0,0,"Thousands"),(0,0,"Dollars per share in thousands"),(1,1,"2024"),
                          (2,1,"€1,860"),(2,0,"Unit price"),(2,1,"1.860"),(2,1,"01,860"),
                          (3,1,"2,165%"),(3,0,"SKU"),(4,2,"1,180"),(5,2,"3,851"),(5,1,"")]:
            changed = [row[:] for row in rows]
            changed[r][c] = value
            self.assertNotIn("groupingReview",hints(changed,None),value)
        self.assertNotIn("groupingReview",hints(rows,None,[["1:0"]]))

    def test_damaged_period_cannot_supply_a_subtotal_or_inherit_its_neighbours(self):
        rows = [["In thousands","July 15, 2025","July 15, 2024","July 15, 2023"],
                ["North","$1,860","$3,310","$2,190"],["South","2,165","1,720","5,070"],
                ["West","(1,225)","(1,180)","900"],["Subtotal","2,800","3,850","8.160"]]
        inferred = hints(rows,None)
        self.assertEqual(inferred["groupingReview"],{0:[[r,c] for r in range(1,5) for c in (1,2)]})
        self.assertEqual(inferred["rowModes"][4][3],"text")
        rows[3][2] = "(1,181)"
        self.assertNotIn("groupingReview",hints(rows,None))

    def test_trailing_currency_mark_requires_adjacent_consistent_period_and_unit(self):
        rows = [["","2025","2024"],["Balance","$ (2,500) $","(5,250)"]]
        self.assertEqual(hints(rows,None)["groupingReview"],{0:[[1,1]]})
        for r,c,value in [(0,1,"2024"),(0,2,"Balance"),(0,0,"Unit price"),(1,0,"ID"),
                          (1,0,"Yield"),(1,1,"$ (02,500) $"),(1,1,"$ (2,500 $"),
                          (1,1,"$ (2,500) €"),(1,1,"$ (2.500) $"),(1,1,"$ 2 50 $"),
                          (1,2,""),(1,2,"$ 5,250"),(1,2,"5,25"),(1,2,"2.510"),(1,2,"120")]:
            changed = [row[:] for row in rows]
            changed[r][c] = value
            self.assertNotIn("groupingReview",hints(changed,None),value)

    def test_horizontal_checks_keep_rounding_and_conflicts_separate(self):
        rows = [["Region","West","East","Total"],["A",20,30,50],["B",30,20,51],
                ["C",10,30,45],["D","",20,20]]
        def check(values):
            return self.report([list(map(str,row)) for row in values],values)
        result = check(rows)
        self.assertEqual([result[k] for k in ("exact","rounded","different")],[1,1,1])
        self.assertEqual(result["issues"],[[3,3]])
        self.assertEqual(check([row+[""] for row in rows])["issues"],[[3,3]])
        self.assertFalse(check([rows[0]+[""]]+[row+[42] for row in rows[1:]])["issues"])
        self.assertFalse(result.get("balanced"))
        for name in ("Margin","Unit price","ID","Weight","West","Subtotal",""):
            result = check([["Group","West",name,"Total"]]+rows[1:])
            self.assertFalse(result["exact"] or result["rounded"] or result["different"],name)

        for table in ([["Line","A (millions)","B (thousands)","Total"],["Ohio",2,3,5]],
                      [["Line","A","B","Total"],["EUR/USD",2,3,5]],
                      [["Weight (kg)","North","South","Total"],["Ohio",2,3,5]]):
            self.assertFalse(check(table)["exact"])

    def test_row_sum_alone_cannot_set_scale_or_waive_confirmation(self):
        rows = [["Region","First","Second","Row Total"],["A","1,205","2,863","4,068"],
                ["B","2,502","3,356","5,858"],["C","4,076","3,706","7,782"]]
        self.assertNotIn("groupingReview",hints(rows[:3],None))
        self.assertNotIn("groupingReview",hints(rows[:3]+[rows[1]],None))
        values = [rows[0]]+[[name]+[int(s.replace(",","")) for s in fields]
                             for name,*fields in rows[1:]]
        result = self.report(rows,values)
        self.assertEqual(result["exact"],3)
        self.assertEqual(len(result["groupingReview"]),9)
        conflict = [["Item","Fees","Tuition","Total"]] + rows[1:] + [["D","5,010","6,990","12"]]
        self.assertNotIn("groupingReview",hints(conflict,None))
        self.assertFalse(result.get("balanced") or result.get("groupedUS"))

    def test_dollar_scale_needs_whole_amounts_and_distinct_periods(self):
        rows = [["USD millions","FY 2025","FY 2024"],["Cash","4,876","3,876"],
                ["Land","1,005","(1,500)"],["Inventory","2,109","2,304"],
                ["Reserves","607","(31)"],["Goodwill","198","214"]]
        for title in (rows[0],["In thousands","Oct 12, 2025","Oct 14, 2024"]):
            modes = hints([title] + rows[1:],None)["rowModes"]
            self.assertEqual(modes[1:4],[[AUTO,US,US]]*3)
            self.assertEqual(modes[4:],[[AUTO]*3]*2)
        for title in (["Millions","2025","2024"], ["USD","2025","2024"],
                      ["USD millions","2024","2024"], ["EUR millions","2025","2024"],
                      ["USD thousands","2025","ID"], ["USD millions","2025","2024 2023"]):
            with self.subTest(title=title):
                result = hints([title]+rows[1:],None)
                self.assertEqual(result["columnModes"][1],AUTO)
        # Uniform three-place numbers can still be decimal amounts.
        self.assertEqual(hints(rows[:4],None)["columnModes"],[AUTO]*3)
        self.assertEqual(hints(rows[:5],None)["columnModes"],[AUTO]*3)

    def test_scale_cannot_hide_mixed_units_or_decimal_evidence(self):
        rows = [["Dollars in millions","2025","2024"],["Assets","1,234","2,345"],
                ["Software","3,450","3,518"],["Equipment","3,212","(4,803)"],
                ["Insurance","81","67"],["Vehicles","930","948"]]
        for extra in (["Invoice ID","1,234","3,890"], ["Net margin","1,234","3,890"],
                      ["Quantity","5,512","5,445"], ["EUR/USD","1,228","1,290"],
                      ["Holding","1,45",""], ["Department","EUR 63","61"],
                      ["Tax","12%",""], ["","88",""]):
            with self.subTest(extra=extra):
                result = hints(rows+[extra],None)
                self.assertEqual((result.get("columnModes") or result["rowModes"][1])[1],AUTO)

    def test_inconsistent_thousands_groups_do_not_scale_ambiguous_peers(self):
        for separator,mode in ((",",US),(".",IT)):
            other = "." if separator == "," else ","
            value = "12"+separator+"345"
            total = "1"+separator+"234"+separator+"567"
            rows = [["Portfolio","Jun 2023","Jun 2024","Jun 2025"],["North",value,value,value],
                    ["South",value,value,""],["Balance",total,total.replace(separator,other),total]]
            modes = hints(rows,None)["rowModes"]
            self.assertEqual(modes[1][1:],[mode,"text",mode])
            self.assertEqual(modes[2][2],"text")
            self.assertEqual(modes[3][2],IT if mode == US else US)
            report, = validate_converted(rows,rows,[[False]*4 for _ in rows],AUTO)
            self.assertEqual(report["scaleRisk"],[[1,2],[2,2]])

    def test_supported_negative_group_keeps_rounding_and_scale_warning(self):
        for printed,mode in [("19,500",IT),("19,501",IT),("19,502","text"),("21,498","text")]:
            rows = [["Item","2022","2023"],["Cash","$ 21,400","$ 21,500"],
                    ["Receivables","3,800","(2.000)"],["Total assets","25,200",printed]]
            self.assertEqual(hints(rows,None)["rowModes"][2][2],mode)
        rows[-1][-1] = "19,501"
        report = self.report(rows,[rows[0],["Cash",21400,21500],["Receivables",3800,-2000],
                                   ["Total assets",25200,19501]])
        self.assertEqual(report["scaleRisk"],[[2,2]])
        self.assertEqual(report["rounded"],1)
        self.assertNotIn("balanced",report)

    def test_cancelling_marks_are_not_independent_evidence(self):
        rows = [["Item","2022","2023"],["Cash","$ 21,400","$ 21,500"],["Receivables","3,800","(2.000)"],
                ["Inventories","8,000","2.000"],["Total assets","33,200","21,500"]]
        modes = hints(rows,None)["rowModes"]
        self.assertEqual((modes[2][2],modes[3][2]),("text","text"))
        rows[3][2] = "4.000"
        rows[-1][-1] = "23,500"
        modes = hints(rows,None)["rowModes"]
        self.assertEqual((modes[2][2],modes[3][2]),(IT,IT))
        rows[1][1] = ""
        self.assertEqual(hints(rows,[5],[["1:1"]])["rowModes"][2][2],"text")

    def test_attribution_needs_two_distinct_independent_periods_and_currency(self):
        rows = [["Comprehensive income","20,000","14.000","15,700"],
                ["Comprehensive (income) loss attributable to noncontrolling interests","(1,500)","(130)","(300)"],
                ["Comprehensive income attributable to Parent","$ 18,500","13.870","15.400"]]
        self.assertEqual([line[1] for line in hints(rows,None)["rowModes"]],[US]*3)
        for row in rows:
            row[3] = row[2]
        self.assertEqual([line[1] for line in hints(rows,None)["rowModes"]],["text"]*3)
        rows[2][1] = "18,500"
        self.assertNotEqual(hints(rows,[3])["rowModes"][2][1],US)

    def test_gross_amount_requires_independent_periods_and_cannot_be_a_rate(self):
        rows = [["Item","2022","2023"],["Revenue","$ 21,400","$ 21,500"],
                ["Cost of sales","3,800","2,000"],["Gross margin","17,600","19,501"]]
        self.assertEqual(hints(rows,None)["rowModes"][-1][1:],[US,US])
        # The same raw text could mean 20.000% of 100,000.
        rows[1][1],rows[2][1],rows[3][1] = "$ 100,000","80,000","20,000"
        self.assertEqual(hints(rows,None)["rowModes"][-1][1:],[AUTO,AUTO])

    def test_matching_component_labels_across_adjacent_breakdowns(self):
        rows = [["Item","2022","2023"],["Sales:","",""],["A","$ 21,400","$ 21,500"],
                ["B","10,600","14,500"],["Total sales","32,000","36,000"],["","",""],
                ["Cost of sales:","",""],["A","10,000","11,000"],["B","8,000","10,000"],
                ["Total cost of sales","18,000","21,000"],["Gross margin","14,000","15,000"]]
        self.assertEqual(hints(rows,[5,5])["rowModes"][-1][1:],[US,US])
        rows[7][0] = "Unrelated"
        self.assertEqual(hints(rows,[5,5])["rowModes"][-1][1:],[AUTO,AUTO])

    def test_three_place_yields_do_not_override_mixed_percentages(self):
        rows = [["Bond yields","2024","2023"],["A","3.890%","0.500%"],
                ["B","5.100%","2.420%"],["C","7.120%","3.842%"]]
        self.assertEqual(hints(rows,None)["rowModes"][1][1:],[US,US])
        italian = [[s.replace(".",",") for s in row] for row in rows]
        self.assertEqual(hints(italian,None)["rowModes"][1][1:],[IT,IT])
        for name,value in (("Bond yields","2,034%"),("Growth","1.500%"),("Bond yields","")):
            rows[0][0],rows[3][2] = name,value
            self.assertEqual(hints(rows,[4])["rowModes"][1][1:], [AUTO,AUTO])

    def test_uniformly_scaled_sums_keep_review_even_when_exact(self):
        rows = [["In millions","2025","2024"],["A","15,000","11,000"],
                ["B","9,000","11,000"],["Total sales","24,001","22,000"]]
        self.assertEqual(hints(rows,None)["rowModes"][-1][1:],[US,US])
        report = self.report(rows,[rows[0],["A",15000,11000],["B",9000,11000],
                                   ["Total sales",24001,22000]])
        self.assertEqual((report["exact"],report["rounded"]),(1,1))
        self.assertTrue(report["scaleRisk"])
        self.assertNotIn("balanced",report)
        rows[-1][1] = "24,200"
        self.assertEqual(hints(rows,[4])["rowModes"][-1][1:],[AUTO,AUTO])

    def test_only_exact_signed_nonzero_printed_values_provide_evidence(self):
        rows = [["Item","Amount"],["A","$1,200"],["B","$ (1,000)"],["Total","200"]]
        report = self.report(rows,[rows[0],["A",1200],["B",-1000],["Total",200]])
        self.assertEqual(report["balanced"],[[1,1],[2,1],[3,1]])
        self.assertEqual(report["groupedUS"],[[1,1],[2,1]])
        for a,b,total in ((1200,-1000,201),(1200,1000,2200),(1000,-800,200),(1200,0,1200)):
            report = self.report(rows,[rows[0],["A",a],["B",b],["Total",total]])
            self.assertNotIn("balanced",report)


class InternationalTests(unittest.TestCase):
    def test_currency_and_grouping_precision(self):
        for raw,number,half,unit in [
            ("CHF 1’245.60", "1245.60", ".005", "CHF"),
            ("1'245,600 EUR", "1245.600", ".0005", "EUR"),
            ("(1'000 CHF)", "-1000", ".5", "CHF"),
            ("R$ 12.230,15", "12230.15", ".005", "R$"),
            ("₹ 1,200.00", "1200", ".005", "₹"),
            ("₽ 4 860,00", "4860", ".005", "₽"),
            ("−₩ 1 500", "-1500", ".5", "₩"),
            ("(1,50) %", "-1.50", ".005", "%"),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(parse(raw,AUTO),(Decimal(number),Decimal(half),unit))
        for raw in ("CHF001", "USD 004", "ABC 200", "CHF 12 USD", "₽12 EUR", "R$ 8%",
                    "R$ 1.500", "euR 5", "1’203'309", "2 20'900", "(7%) %", "11'20"):
            self.assertIsNone(parse(raw,AUTO),raw)

    def test_currency_equivalence_and_incompatible_reporting_units(self):
        self.assertEqual(balance([["EUR 12,40","€0,30","12,70 EUR"]],SUM,[AUTO]*3),"exact")
        self.assertEqual(balance([["BRL 4,00","R$ 1,00","BRL 5,00"]],SUM,[AUTO]*3),"exact")
        self.assertIsNone(balance([["USD 12.40","R$ 0.30","USD 12.70"]],SUM,[AUTO]*3))
        for name in ("Währung","Moneda","Devise","Moeda"):
            cells = [["ID",name,"Amount"],["001","EUR","12,50"],["002","CHF","20.00"]]
            flags = [[False]*3 for _ in cells]
            report, = validate_converted(cells,cells,flags,AUTO)
            self.assertEqual(report["mixedCurrency"],[[1,2],[2,2]])

    def test_translated_income_statements_use_the_printed_percentage(self):
        for sales,cost,profit,margin in [
            ("Fatturato","Costo del venduto","Utile lordo","Margine lordo"),
            ("Chiffre d’affaires","Coût des ventes","Résultat brut","Marge brute"),
            ("Umsatzerlöse","Umsatzkosten","Bruttoergebnis","Bruttomarge"),
            ("Ventas","Coste de ventas","Beneficio bruto","Margen bruto"),
            ("Receita líquida","Custo das vendas","Lucro bruto","Margem bruta"),
        ]:
            rows = [["Item","2025"],[sales,"1.200,00"],[cost,"(900,00)"],
                    [profit,"300,00"],[margin,"25,00 %"]]
            self.assertEqual([balance(rows,eq,[AUTO]*2) for eq in relations(rows)],["exact"]*2)
            rows[-1][-1] = "25,50 %"
            self.assertEqual([balance(rows,eq,[AUTO]*2) for eq in relations(rows)],["exact","different"])

    def test_localized_ids_subtotals_and_measurements(self):
        for name in ("Kontonummer","Código","Référence","NÚMERO DE CONTA"):
            rows = [[name,"EUR"],["123","1.200,00"],["456","100,00"],["Summe","1.300,00"]]
            self.assertEqual(infer(rows)[0],"text")
            eq, = relations(rows)
            self.assertEqual(balance(rows,eq,infer(rows)),"exact")
        rows = [["Item","2023","2024"],["Receita","EUR 1.200,00","EUR 1.300,00"],
                ["Preis","EUR 1.230","EUR 1.450"]]
        self.assertEqual(hints(rows,None)["rowModes"][-1][1:],[AUTO,AUTO])

    def test_dash_never_supplies_a_term_or_a_scale(self):
        title = "Other comprehensive income (loss)"
        rows = [[title,"","",""],["Translation","130","(1,810)","1,400"],
                ["Hedges","(10)","—","(100)"],["Other","20","20","7"],["Tax","30","90","30"],
                [title,"170","(1,700)","1,337"],
                ["Other comprehensive (income) loss attributable to noncontrolling interests","30","200","100"],
                ["Other comprehensive income (loss) attributable to Parent","200","(1,500)","1,437"]]
        def hint():
            return hints(rows,[len(rows)])["rowModes"][1][2]
        self.assertEqual(hint(),US)
        self.assertEqual(rows[2][2],"—")
        for r,c,replacement in [(2,2,""),(2,2,"100"),(2,3,"(180)"),(1,1,""),(3,2,"—")]:
            old = rows[r][c]
            rows[r][c] = replacement
            self.assertEqual(hint(),AUTO)
            rows[r][c] = old


class ConvertedTests(unittest.TestCase):
    def test_grouping_evidence_requires_the_exact_signed_number_and_inference(self):
        rows = [["Item","Amount"],["A","$1,250.00"],["B","(3,200)"]]
        inferred = hints(rows,None)
        for value,percent,eligible in [(-3200,False,True),(-3.2,False,False),(3200,False,False),
                                       ("(3,200)",False,False),(-3200,True,False)]:
            with self.subTest(value=value,percent=percent):
                values = [rows[0],["A",1250],["B",value]]
                flags = [[False,False],[False,False],[False,percent]]
                report, = validate_converted(rows,values,flags,AUTO,inferred=inferred)
                self.assertEqual(report.pop("groupedUS",[]),[[2,1]] if eligible else [])
                self.assertEqual(report,validate_converted(rows,values,flags,AUTO)[0])

    @staticmethod
    def reports(cells, values, numbers=AUTO, heights=None, percent=None):
        if percent is None:
            percent = [[False]*len(row) for row in cells]
        return json.loads(json.dumps(validate_converted(cells,values,percent,numbers,heights)))

    def test_use_actual_signed_numbers_including_explicit_overrides(self):
        rows = [["Period","In","Out","Net"],["April","100","(1,200)","(1,100)"]]
        for mode,amounts,expected in [
                (US,[100,-1200,-1100],"exact"), (IT,[100,-1.2,-1.1],"different"),
                (AUTO,[100,-1200,-1100],"exact"), (AUTO,[100,-1.2,-1.1],"different"),
                (US,[100,1200,-1100],"different")]:
            with self.subTest(mode=mode, amounts=amounts):
                result, = self.reports(rows,[rows[0],["April"]+amounts], mode)
                self.assertEqual(result[expected],1)
                self.assertEqual(result["issues"],[[1,3]] if expected=="different" else [])
                self.assertEqual(result["caution"],[])

    def test_rounded_tolerance_comes_from_raw_not_json_precision(self):
        values = [["Metric",2024],["A",1.5],["B",2],["Total",3.56]]
        for raw,expected in [("1.5","rounded"),("1.50","different")]:
            rows = [["Metric","2024"],["A",raw],["B","2.00"],["Total","3.56"]]
            report, = self.reports(rows,values)
            self.assertEqual(report[expected],1)

    def test_warn_on_mixed_rate_scales_in_columns_and_rows(self):
        for rows, values, warning in [
            ([["Fund","Yield"],["A","4%"],["B","5"]], [["Fund","Yield"],["A",.04],["B",5]], [[2,1]]),
            ([["Period","2023","2024"],["Growth","4%","5"]],
             [["Period",2023,2024],["Growth",.04,5]], [[1,2]]),
            ([["Fund","NAV","1M","3M","6M","1Y"],["A","105","2%","3%","4%","5%"]],
             [["Fund","NAV","1M","3M","6M","1Y"],["A",105,.02,.03,.04,.05]], []),
        ]:
            flags = [["%" in s for s in row] for row in rows]
            self.assertEqual(self.reports(rows,values,percent=flags)[0]["mixedPercent"], warning)

    def test_currency_warnings_use_amount_coordinates_in_each_block(self):
        for rows in [
                [["Product","Amount"],["A","$10"],["B","€20"]],
                [["Currency","Amount"],["USD","10"],["EUR","20"]],
                [["Price","CCY","Amount"],["A","USD","10"],["B","EUR","20"]]]:
            c = len(rows[0])-1
            for mode in (AUTO,US,IT):
                self.assertEqual(self.reports(rows,rows,mode)[0]["mixedCurrency"], [[1,c],[2,c]])
            self.assertEqual(self.reports(rows,rows,"text")[0]["mixedCurrency"], [])
        rows = [["Price","USD","EUR"],["A","$10","€20"]]
        self.assertEqual(self.reports(rows,rows)[0]["mixedCurrency"],[])
        self.assertEqual(self.reports([["$10"],["€10"]],[[10],[10]])[0]["mixedCurrency"],[[0,0],[1,0]])

    def test_cross_currency_sum_cannot_appear_verified(self):
        rows = [["Region","Currency","Amount"],["A","USD","120"],["B","EUR","100"],["Total","","220"]]
        values = [rows[0],["A","USD",120],["B","EUR",100],["Total","",220]]
        report, = self.reports(rows,values)
        self.assertEqual(report["mixedCurrency"],[[1,2],[2,2]])
        self.assertEqual(report["exact"]+report["rounded"]+report["different"],0)

    def test_local_currency_and_reporting_currency_totals(self):
        rows = [["Fund","Local currency","Net assets"],["A","USD","2025"],["B","EUR","1060"],
                ["C","EUR","1233"],["Total","","4318"]]
        values = [rows[0]] + [[a,b,int(c)] for a,b,c in rows[1:]]
        for mode in (AUTO,US,IT):
            report, = self.reports(rows,values,mode)
            self.assertEqual(report["mixedCurrency"], [[1,2],[2,2],[3,2]])
            self.assertEqual(report["exact"]+report["rounded"]+report["different"],0)
        rows[0][2] = "Net assets (USD)"
        report, = self.reports(rows,values)
        self.assertEqual(report["mixedCurrency"],[])
        self.assertEqual(report["exact"],1)
        rows[2][2] = "€1060"  # The printed symbol conflicts with the reporting heading.
        report, = self.reports(rows,values)
        self.assertIn([2,2],report["mixedCurrency"])
        self.assertEqual(report["exact"],0)

    def test_measurement_plus_currency_is_not_a_verified_sum(self):
        rows = [["Metric","Units","Value"],["Cash","USD","120"],["Waste","kg","50"],["Total","","170"]]
        values = [rows[0]] + [[a,b,int(c)] for a,b,c in rows[1:]]
        report, = self.reports(rows,values)
        self.assertEqual(report["mixedCurrency"], [[1,2],[2,2],[3,2]])
        self.assertEqual(report["exact"],0)
        self.assertEqual(self.reports(rows[:3],values[:3])[0]["mixedCurrency"],[])

    def test_year_like_payment_cannot_be_dropped_from_currency_check(self):
        rows = [["Branch","Currency","Amount"],["A","USD","2025"],["B","EUR","1060"],
                ["C","EUR","1233"],["Total","","4318"]]
        values = [rows[0]] + [[a,b,int(c)] for a,b,c in rows[1:]]
        for mode in (AUTO,US,IT):
            report, = self.reports(rows,values,mode)
            self.assertEqual(report["mixedCurrency"], [[1,2],[2,2],[3,2]])
            self.assertEqual(report["exact"]+report["rounded"]+report["different"],0)
        # Year-like payments in the first line of a headerless table matter too.
        report, = self.reports([["USD","2025"],["EUR","1100"]],[["USD",2025],["EUR",1100]])
        self.assertEqual(report["mixedCurrency"], [[0,1],[1,1]])

    def test_titled_checks_keep_original_coordinates_and_rounding(self):
        rows = [["Branch report",""],["Amount","2025"],["A","1.5"],["B","2.00"],["Total","3.56"]]
        values = [rows[0],["Amount",2025],["A",1.5],["B",2],["Total",3.56]]
        self.assertEqual(self.reports(rows,values)[0]["rounded"],1)
        rows[-1][1],values[-1][1] = "3.66",3.66
        self.assertEqual(self.reports(rows,values)[0]["issues"],[[4,1]])
        rows = [["Item","USD","EUR"],["A","2025","2024"],["B","1000","1000"]]
        self.assertEqual(infer(rows),[AUTO,AUTO,AUTO])

    def test_multi_group_outlier_is_not_silently_scaled(self):
        for sep,other in ((",", "."), (".", ",")):
            rows = [["Item","Value"],["A",f"40{sep}123{sep}456"],
                    ["B",f"60{sep}034{other}216"],["C",f"90{sep}654{sep}321"]]
            self.assertEqual(hints(rows,None)["rowModes"][2][1],"text")
            for mode in (AUTO,US,IT):
                self.assertEqual(self.reports(rows,rows,mode)[0]["scaleRisk"],[[2,1]])
            self.assertEqual(self.reports(rows,rows,"text")[0]["scaleRisk"],[])

    def test_unconverted_markers_exclude_codes_and_preserve_source(self):
        rows = [["ID","Amount"],["0001","1 20"],["2002","$2.003.00"],["003","—"]]
        report, = self.reports(rows,rows)
        self.assertEqual(report["unconverted"],[[1,1],[2,1]])
        report, = self.reports(rows,rows,"text")
        self.assertFalse(report["unconverted"] or report["mixedPercent"])

    def test_rate_storage_fraction_and_display_precision(self):
        rows = [["P&L","2024","2025"],["Sales","100.00","150.00"],
                ["Growth","","50.00%"],["EBITDA","(30.00)","45.00"],
                ["EBITDA margin","(30.0%)","30.0%"]]
        values = [["P&L",2024,2025],["Sales",100,150],["Growth","",0.50],
                  ["EBITDA",-30,45],["EBITDA margin",-0.30,0.30]]
        flags = [["%" in s for s in row] for row in rows]
        report, = self.reports(rows,values,percent=flags)
        self.assertEqual(report["exact"],3)
        values[4][2] = 0.3004
        report, = self.reports(rows,values,percent=flags)
        self.assertEqual(report["rounded"],1)
        values[2][2] = 50
        report, = self.reports(rows,values,percent=flags)
        self.assertEqual(report["issues"],[[2,2]])

    def test_ignore_blanks_text_ids_and_incompatible_currency(self):
        rows = [["Metric","ID","2024","2025","2026","2027"],
                ["A","100","","€10","10","5"],["B","200","25","$20","20","4"],
                ["Total","99","30","40","30","9"]]
        values = [["Metric","ID",2024,2025,2026,2027],["A",100,"",10,"10",5],
                  ["B",200,25,20,20,4],["Total",99,30,40,30,9]]
        report, = self.reports(rows,values,US)
        self.assertEqual((report["exact"],report["different"]),(1,0))
        report, = self.reports(rows,rows,"text")
        self.assertEqual(report["exact"]+report["rounded"]+report["different"],0)

    def test_separate_stacked_coordinates_and_blank_padding(self):
        rows = [["Item","Notes","2024"],["A","4","10"],["B","7","20"],
                ["Total","","30"],["","",""],["Item","2024",""],
                ["A","9",""],["B","6",""],["Total","45",""]]
        values = [[int(s) if s.isdigit() else s for s in row] for row in rows]
        one,two = self.reports(rows, values, heights=[4,4])
        self.assertEqual(one["exact"],1)
        self.assertEqual(one["issues"],[])
        self.assertEqual(two["issues"],[[3,1]])
        values[4][1] = 0
        with self.assertRaises(ValueError):
            self.reports(rows, values, heights=[4,4])

    def test_damaged_mark_in_amount_column_preserves_text_and_warns(self):
        cells = [["Item", "Amount ($)"], ["A", "· 123"], ["B", "·1,234"], ["C", "· note"]]
        warnings = validate_converted(cells, cells, [[False]*2 for _ in cells], AUTO)[0]
        self.assertEqual(warnings["unconverted"], [[1,1], [2,1]])

    def test_independent_blocks_do_not_clear_each_others_warnings(self):
        rows = [["In millions","2023","2024"],["Assets","",""],["Current assets","",""],
                ["Cash","$21","$30"],["Receivables","49","50"],["Total current assets","70","80"],
                ["","",""],["Property (in thousands)","14","17"],["Goodwill","22","9"],["Total assets","$106","$107"]]
        values = [[int(s.strip("$")) if s.strip("$").isdigit() else s for s in row] for row in rows]
        current, total = validate_converted(rows,values,[[False]*3 for _ in rows],AUTO,[6,3])
        self.assertEqual(current["exact"],2)
        self.assertEqual(total["different"],2)

    def test_invalid_shapes_and_modes(self):
        with self.assertRaises(ValueError):
            validate_converted([[""]],[[0]],[[False]],AUTO,redacted=[["0:0"]])
        for data,flags,mode,heights in [
            ([[""]],[[False]],"bad",None), ([[1]],[[False]],US,[True]),
            ([],[[False]],US,None), ([[1]],[[0]],US,None), ([[1,2]],[[False]],US,None),
            ([[1]],[[True,True]],US,None), ([[1]],[[False]],US,[1,1]),
        ]:
            with self.subTest(data=data,flags=flags,mode=mode), self.assertRaises(ValueError):
                validate_converted([["1"]],data,flags,mode,heights)


if __name__ == "__main__":
    unittest.main()
