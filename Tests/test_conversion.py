"""Run python3.13 -I -B -S Tests/test_conversion.py after building LocalTableOCR."""
import json
from pathlib import Path
import subprocess
import sys
from decimal import Decimal
import unittest

WORKER = Path(__file__).resolve().parents[1] / ".build/debug/LocalTableOCR"


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Pane"))
import finance_amounts


def convert(cells, numbers="automatic", **hints):
    body = json.dumps(dict(cells=cells, numbers=numbers, **hints)).encode()
    result = subprocess.run([str(WORKER), "convert"], input=body, check=True,
                            capture_output=True, timeout=10)
    return json.loads(result.stdout)


class ConversionTests(unittest.TestCase):
    def test_attached_currency_after_short_group_needs_confirmation(self):
        cells = [["12,32€","(9.10$)","1,20 €","(14) ¥","€1,20"]]
        result = convert(cells, columnModes=["italian","us","italian","us","italian"])
        self.assertEqual(result["values"],[["12,32€","(9.10$)",1.2,-14,1.2]])
        self.assertEqual(convert([["12,32€"]],"italian")["values"],[[12.32]])

    def test_printed_signs_fractional_amounts_and_grouped_spaces(self):
        samples = [["–120", "‒800", "(¥1 250)", "￥３５０", "1 250,40", "£1 200.50"],
                   ["$.50", "-.30", "(.50%)", ",25", "1 000 000", "1 234,567"]]
        result = convert(samples)
        self.assertEqual(result["values"], [[-120, -800, -1250, 350, 1250.4, 1200.5],
                                              [0.5, -0.3, -0.005, 0.25, 1000000, 1234.567]])
        self.assertTrue(result["percent"][1][2])
        self.assertEqual(result["percentDigits"][1][2], 2)
        self.assertEqual(convert(samples, "text")["values"], samples)

    def test_localized_currencies_and_rates(self):
        cells = [["(CHF 1’234.50)", "€2 300,75", "3'920,40 EUR", "PLN 22,05", "₹15,500.25"],
                 ["CHF 1’020’003", "₩500", "₽ 9 125,30", "R$ 1.500,90", "（１２，５０） ％"]]
        result = convert(cells)
        self.assertEqual(result["values"],[[-1234.5,2300.75,3920.4,22.05,15500.25],
                                           [1020003,500,9125.3,1500.90,-.125]])
        self.assertTrue(result["percent"][1][4])
        self.assertEqual(result["percentDigits"][1][4],2)
        self.assertEqual(convert(cells,"text")["values"],cells)

    def test_currency_contract(self):
        cases = json.loads(Path(__file__).with_name("currencies.json").read_text())
        self.assertCountEqual(cases["codes"], finance_amounts._CODES)
        for template, expected, _ in cases["examples"]:
            row = [template.replace("CODE", code) for code in cases["codes"]]
            converted = convert([row])["values"][0]
            for code, raw, actual in zip(cases["codes"], row, converted, strict=True):
                with self.subTest(raw=raw):
                    self.assertEqual(actual, raw if expected is None else expected)
                    amount = finance_amounts.parse(raw, "automatic")
                    if expected is None:
                        self.assertIsNone(amount)
                    else:
                        self.assertEqual((amount[0], amount[2]), (Decimal(str(expected)), code))
        unknown = [code + " 15.55" for code in cases["unsupported"]]
        self.assertEqual(convert([unknown])["values"], [unknown])
        for raw in unknown:
            self.assertIsNone(finance_amounts.parse(raw, "automatic"))

    def test_unrecognized_currency_and_ambiguous_scale_stay_text(self):
        cells = [["CHF 1,250", "NZD123", "usd 5.00", "R$1,20 EUR", "CHF 3.050", "CHF 12 USD",
                  "EUR +SUM(A1)", "€(19,10)%", "1'25", "1’234 500", "（EUR 12）％", "(5%)%"]]
        self.assertEqual(convert(cells)["values"],cells)
        self.assertEqual(convert([["CHF 1,250"]],columnModes=["us"])["values"],[[1250]])

    def test_incomplete_groups_never_concatenate(self):
        cells = [["1 2", "11 22", "1 23 456", "12  300", "2–3", "–", "00 123", "12.34 567",
                  ".123456789012345%"]]
        self.assertEqual(convert(cells)["values"], cells)

    def test_typed_columns(self):
        cells = [["Lot", "Total", "Yield", "Cost", "Reference"],
                 ["0011", "1,234", "4.105%", "1.200", "＝２＋３"],
                 ["1001", "（9,098.16）", "4.080%", "(1.234,50) €", "=1+2"],
                 ["", "0", "40%", "", "０１２"]]
        result = convert(cells, columnModes=["text", "us", "us", "italian", "automatic"])
        self.assertEqual(result["values"], [
            cells[0], ["0011", 1234, 0.04105, 1200, "＝２＋３"],
            ["1001", -9098.16, 0.0408, -1234.5, "=1+2"], ["", 0, 0.4, "", "０１２"]])
        self.assertEqual(result["percent"], [[False] * 5] + [[False, False, True, False, False]] * 3)
        self.assertEqual(result["percentDigits"], [[0, 0, n, 0, 0] for n in (0, 3, 3, 0)])

    def test_stacked_hints_and_explicit_overrides(self):
        cells = [["1,234"], [""], ["1,234"]]
        hints = dict(columnModes=["text"], rowModes=[["us"], ["automatic"], ["italian"]])
        self.assertEqual(convert(cells, **hints)["values"], [[1234], [""], [1.234]])
        self.assertEqual(convert(cells)["values"], cells)
        self.assertEqual(convert(cells, "text", **hints)["values"], cells)
        self.assertEqual(convert(cells, "us", **hints)["values"], [[1234], [""], [1234]])
        self.assertEqual(convert(cells, "italian", **hints)["values"], [[1.234], [""], [1.234]])
        raw = [["（16）", "－001", "40%", ""]]
        self.assertEqual(convert(raw, "text", columnModes=["us"] * 4)["values"], raw)

    def test_invalid_shapes_and_unknown_modes(self):
        for cells in ([], [[]], [["1"], ["2", "3"]]):
            self.assertIn("error", convert(cells))
        for hints in (dict(columnModes=[]), dict(columnModes=["unknown"]), dict(numbers="bad"),
                      dict(rowModes=[["us", "italian"]]), dict(rowModes=[["unknown"]]),
                      dict(rowModes=[["us"], ["us"]]), dict(rowModes=[[False]])):
            self.assertIn("error", convert([["1"]], **hints))


if __name__ == "__main__":
    unittest.main()
