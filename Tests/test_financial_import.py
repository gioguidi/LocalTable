"""Follow synthetic pasted cells through the real pane and converter, up to Excel."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "dist/pane/stage"
sys.path.insert(0, str(STAGE))
import server


def replay(text):
    event = json.dumps({"clipboardTSV": text}).encode()
    scan = server.execute(STAGE, "paste", event, 5)
    # This only simulates the workbook. The pane still has to pass every
    # conversion and review check before the mock counts an insertion.
    return json.loads(subprocess.check_output(
        ["node", ROOT / "Tests/PublicFilings/replay.cjs", sys.executable, STAGE],
        input=json.dumps(scan).encode(), timeout=30))


class FinancialImportTests(unittest.TestCase):
    def test_product_comparison_keeps_quantities_numeric_and_currency_separate(self):
        # A synthetic product schedule with whole-dollar prices only.
        body = ("\tDesk\tShelf\nUnits produced\t7,400\t2,600\nUnit price\t$29\t$41\n"
                "Cost per unit\t$16\t$12\nTotal machine hours\t5,500\t6,400")
        result = replay(body)["automatic"]
        data = result["payload"]
        self.assertEqual([row[1:] for row in data["values"][1:]],
                         [[7400,2600],[29,41],[16,12],[5500,6400]])
        self.assertEqual(data["ambiguous"], 0)
        self.assertEqual(data["reports"][0]["different"], 0)
        self.assertEqual((result["level"], result["writes"]), ("ready", 1))
        self.assertEqual(data["generalFormats"], [
            {"r":r,"c":c,"numFormat":"#,##0"} for r in (1,4) for c in (1,2)])
        self.assertEqual(data["styles"], [
            {"r":r,"c":c,"numFormat":'"$"0'} for r in (2,3) for c in (1,2)])

    def test_aggregate_hours_without_grouped_counts_wait_for_review(self):
        body = ("Work center\tA\tB\nUnit price\t$27\t$15\nCost per unit\t$13\t$9\n"
                "Machine-hours (total)\t2,350\t7,620")
        result = replay(body)
        auto = result["automatic"]
        self.assertEqual(auto["payload"]["values"][-1][1:], ["2,350","7,620"])
        self.assertEqual((auto["level"], auto["writes"]), ("review", 0))
        self.assertEqual(result["us"]["payload"]["values"][-1][1:], [2350,7620])

    def test_mixed_units_in_rows_cannot_rescale_money(self):
        body = ("Metric\tUnits\tValue\nRevenue\tUSD\t$1,023\nCash\tUSD\t$2,873\n"
                "Waste\tkg\t0,50\nScrap\tkg\t0,40")
        result = replay(body)["automatic"]
        self.assertEqual([r[2] for r in result["payload"]["values"][1:]], [1023, 2873, 0.5, 0.4])

    def test_qualified_currency_label_does_not_validate_a_mixed_total(self):
        body = ("Fund\tLocal currency\tNet assets\nA\tUSD\t2025\nB\tEUR\t1060\n"
                "C\tEUR\t1233\nTotal\t\t4318")
        for result in replay(body).values():
            self.assertEqual((result["level"], result["writes"]), ("review", 0))
            report, = result["payload"]["reports"]
            self.assertEqual(report["exact"] + report["rounded"], 0)
        self.assertEqual(replay(body.replace("EUR", "USD"))["automatic"]["writes"], 1)

    def test_preserve_unsupported_payments_for_review(self):
        for text in ("Item\t\tAmount\t\nSales\t$\t900.00\t\nReturns\t(\t125.00\t)",
                     "Item\tAmount\nSales\t900.00\nExpense\t-2.50E+05",
                     "Item\tAmount\nSales\t900.00\nExpense\t(1,250.00) CR"):
            with self.subTest(text=text):
                for result in replay(text).values():
                    self.assertEqual((result["level"], result["writes"]), ("review", 0))
        safe = replay("Item\tAmount\nSales\t900.00\nReturns\t(125.00)")["automatic"]
        self.assertEqual(safe["payload"]["values"][-1][-1], -125)
        self.assertEqual(safe["writes"], 1)

    def test_weights_cannot_rescale_dollars(self):
        for a, b in (("0,000", "0,000"), ("0,750", "0,125"), ("12,25", "14,25")):
            with self.subTest(a=a, b=b):
                result = replay(f"Name\tCost USD\tWeight (kg)\nA\t$1,023\t{a}\nB\t$2,873\t{b}")["automatic"]
                values = result["payload"]["values"]
                self.assertEqual([row[1] for row in values[1:]], [1023, 2873])
                self.assertEqual([row[2] for row in values[1:]],
                                 [float(s.replace(",", ".")) for s in (a, b)])

    def test_title_does_not_hide_a_currency_column(self):
        body = "Item\tCurrency\tAmount\nA\tUSD\t1,200.00\nB\tEUR\t1,023\nC\tEUR\t2,873"
        for title in ("", "Cost by branch\t\t\n"):
            results = replay(title + body)
            self.assertEqual([row[2] for row in results["automatic"]["payload"]["values"][-3:]],
                             [1200, "1,023", "2,873"])
            for result in results.values():
                self.assertTrue(result["payload"]["reports"][0]["mixedCurrency"])
                self.assertEqual((result["level"], result["writes"]), ("review", 0))

    def test_year_like_payment_cannot_validate_a_mixed_currency_sum(self):
        text = ("Branch\tCurrency\tAmount\nA\tUSD\t2025\nB\tEUR\t1060\n"
                "C\tEUR\t1233\nTotal\t\t4318")
        for result in replay(text).values():
            report, = result["payload"]["reports"]
            self.assertIn([1, 2], report["mixedCurrency"])
            self.assertEqual(report["exact"] + report["rounded"], 0)
            self.assertEqual((result["level"], result["writes"]), ("review", 0))
        # Keep legitimate, same-currency financial statements eligible.
        safe = replay(text.replace("EUR", "USD"))["automatic"]
        self.assertEqual(safe["payload"]["reports"][0]["exact"], 1)
        self.assertEqual((safe["level"], safe["writes"]), ("ready", 1))

    def test_account_numbers_remain_text_below_a_title(self):
        result = replay("Retail branches\t\t\nItem\tAccount number\tBalance\n"
                        "A\t123456\t200\nB\t500000\t500")["automatic"]
        self.assertEqual(result["payload"]["values"][-2:],
                         [["A", "123456", 200], ["B", "500000", 500]])


if __name__ == "__main__":
    unittest.main()
