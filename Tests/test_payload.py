"""Check the local conversion service and real staged Swift worker together."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Pane"))
import server


def payload(cells, numbers="automatic", **kwargs):
    body = json.dumps(dict(cells=cells, numbers=numbers, **kwargs)).encode()
    return server.execute(ROOT / "dist/pane/stage", "convert", body, 5)


class PayloadTests(unittest.TestCase):
    costs = [["Item", "Cost"], ["East", "$1,200"], ["West", "300"], ["Total", "$1,500"]]
    rates = [["Issue", "Yield", "Move (bp)"], ["A", "4.105%", "+2,5"], ["B", "4.080%", "-1,3"]]

    def test_override_rechecks_actual_payload(self):
        for mode in ("automatic", "us"):
            result = payload(self.costs, mode, columnModes=["italian"]*2)
            self.assertEqual(result["values"][-1][1], 1500)
            self.assertEqual(result["reports"][0]["exact"], 1)
        result = payload(self.costs, "italian")
        self.assertEqual([row[1] for row in result["values"][1:]], [1.2, 300, 1.5])
        self.assertEqual(result["reports"][0]["issues"], [[3, 1]])
        self.assertEqual(result["reports"][0]["different"], 1)
        text = payload(self.costs, "text")
        self.assertEqual(text["values"], self.costs)
        self.assertEqual(text["reports"][0]["exact"], 0)

    def test_ambiguous_rate_in_mixed_conventions(self):
        result = payload(self.rates, rowModes=[["italian"]*3]*3)
        self.assertEqual(result["values"][1], ["A", "4.105%", 2.5])
        self.assertEqual(result["ambiguous"], 2)
        self.assertEqual(result["reports"][0]["ambiguous"], [[1, 1], [2, 1]])

    def test_stacked_payload_reports_are_table_relative(self):
        rows = [r+[""] for r in self.costs] + [[""]*3] + self.rates
        result = payload(rows, blockHeights=[4, 3])
        first, second = result["reports"]
        self.assertEqual((first["exact"], first["ambiguous"]), (1, []))
        self.assertEqual(second["ambiguous"], [[1, 1], [2, 1]])
        self.assertEqual(result["ambiguous"], 2)

    def test_stacking_sales_does_not_change_exchange_rates(self):
        sales = [["Sales","2024","2025"],["North","$1,200.00","$1,350.00"]]
        rates = [["Exchange rate","2024","2025"],["EUR/USD","1,082","1,053"]]
        independent = payload(rates)
        self.assertEqual(independent["reports"][0]["ambiguous"], [[1,1],[1,2]])
        together = payload(sales + [[""]*3] + rates, blockHeights=[2,2])
        self.assertEqual(together["reports"][1], independent["reports"][0])
        self.assertEqual(together["values"][-2:], independent["values"])

    def test_mixed_units_cannot_change_the_scale(self):
        rows = [["Product","Price"],["A","$1,200.00"],["B","€1.250"],["C","€2.100"]]
        result = payload(rows)
        self.assertEqual(result["values"][1][1], 1200)
        self.assertEqual(result["values"][2:], rows[2:])
        self.assertEqual(result["reports"][0]["ambiguous"], [[2,1],[3,1]])
        rows = [["Product","USD","EUR"],["A","1,200.00","1.250"],["B","2,100.00","2.100"]]
        self.assertEqual(payload(rows)["reports"][0]["ambiguous"], [[1,2],[2,2]])

    def test_revalidate_masked_sections_including_stacked(self):
        tax = [["Tax","2025"],["Current tax",""],["State","20"],["Federal","40"],["Total current tax","60"]]
        self.assertEqual(payload(tax)["reports"][0]["exact"], 1)
        for mode in ("automatic", "us", "italian"):
            result = payload(self.costs + [["",""]] + tax, mode, blockHeights=[4,5], redacted=[[],["1:1"]])
            report = result["reports"][1]
            self.assertEqual((report["exact"], report["rounded"], report["different"]), (0,0,0))
            self.assertEqual(result["values"][6][1], "")
        self.assertEqual(payload(tax, redacted=[["1:1"]])["reports"][0]["exact"], 0)

    def test_numeric_text_and_percentage_warnings_do_not_invent_amounts(self):
        rows = [["Fund","Yield"],["A","5.1%"],["B","4.9%"],["C","6.2"]]
        data = payload(rows)
        self.assertEqual(data["reports"][0]["mixedPercent"], [[3,1]])
        self.assertEqual(data["values"][3][1], 6.2)
        rows = [["Name","Value"],["A","1,25"],["B","2,50"],["Total","3,75"]]
        self.assertEqual(payload(rows)["reports"][0]["exact"], 1)
        result = payload(rows, "us")
        self.assertEqual(result["values"], rows)
        self.assertEqual(result["reports"][0]["unconverted"], [[1,1],[2,1],[3,1]])
        self.assertEqual(payload(rows, "text")["reports"][0]["unconverted"], [])

    def test_normalized_amounts_are_included_in_validation(self):
        for amounts, expected in [(["–120","200","80"], "exact"),
                                  (["$.50","$.30","$1.20"], "different"),
                                  (["1 200,00 €","1 200,00 €","2 400,00 €"], "exact")]:
            rows = [["Item","Value"]] + [list(pair) for pair in zip(("A","B","Total"),amounts)]
            report, = payload(rows)["reports"]
            self.assertEqual(report[expected], 1)
            self.assertFalse(report["unconverted"])


if __name__ == "__main__":
    unittest.main()
