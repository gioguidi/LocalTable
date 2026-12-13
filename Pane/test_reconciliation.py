"""Exercise OCR decisions independently from the recognizers and a live workbook."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from finance import infer, reconcile, AUTO
from choose_reading import choose


def process(first, alternatives, readings=None, redacted=()):
    checks = [row[:] for row in first]
    decisions = {}
    for (r,c), value in alternatives.items():
        checks[r][c] = value
        decisions[f"{r}:{c}"] = dict(value=first[r][c],reason="Original",uncertain=True,passes=0)
    def recheck(keys):
        return {key: (value,95) for key,value in (readings or {}).items() if key in keys}
    result = reconcile(first,checks,decisions,recheck,redacted)
    return result, {key:item["value"] for key,item in decisions.items()}


class ReconciliationTests(unittest.TestCase):
    def test_never_force_a_tie(self):
        # A more exact candidate exists. Keep the printed value at its precision.
        grid = [["Division","Sales"],["A","33"],["B","33"],["C","33"],["Total","100"]]
        report,v = process(grid,{(4,1):"99"},{(4,1):"99"})
        self.assertEqual(v["4:1"],"100")
        self.assertEqual((report["exact"],report["rounded"],report["different"]),(0,1,0))
        self.assertEqual(report["probes"],0)

    def test_mixed_precision_and_negative_values(self):
        grid = [["Item","A","B","C"],["One","1.50","(1.5)","(10)"],
                ["Two","2.00","(2.00)","8"],["Total","3.51","(3.56)","(2)"]]
        report,v = process(grid,{(3,1):"3.50",(3,2):"(3.50)"},{(3,1):"3.50",(3,2):"(3.50)"})
        self.assertEqual(v,{"3:1":"3.51","3:2":"(3.56)"})
        self.assertEqual((report["exact"],report["rounded"],report["different"]),(1,2,0))

    def test_correct_only_a_unique_printed_alternative_with_confirmation(self):
        grid = [["Region","Amount"],["East","20"],["West","30"],["Total","80"]]
        report,v = process(grid,{(3,1):"50"},{(3,1):"50"})
        self.assertEqual(v["3:1"],"50")
        self.assertEqual(report["exact"],1)
        for options,probes in [({(3,1):"50"},{}),({(3,1):"51"},{(3,1):"50"}),
                               ({(3,1):"50",(2,1):"60"},{(3,1):"50"})]:
            report,v = process(grid,options,probes)
            self.assertEqual(v["3:1"],"80")
            self.assertEqual(report["issues"],[[3,1]])

    def test_blank_or_masked_figure_cannot_be_derived(self):
        for name in ("Customers","Sales:"):
            grid = [["Item","2024"],[name,""],["East","20"],["West","30"],["Total","80"]]
            report,v = process(grid,{}, {(1,1):"30"},["1:1"])
            self.assertEqual(v,{})
            self.assertFalse(report["exact"]+report["rounded"]+report["different"])

    def test_do_not_strip_potential_decimal_points(self):
        for raw in ("99.100","152.705","1.234%","1,230"):
            alternative = raw.replace(".","").replace(",","")
            grid = [["Item","Quote"],["Value",raw]]
            _,v = process(grid,{(1,1):alternative},{(1,1):alternative})
            self.assertEqual(v["1:1"],raw)

    def test_headerless_amount_is_included(self):
        rows = [["East","1,234"],["West","5.01"],["North","6.01"],["Total","1,245.02"]]
        report,v = process(rows,{(3,1):"11.02"},{(3,1):"11.02"})
        self.assertEqual(v["3:1"],"1,245.02")
        self.assertEqual(report["exact"],1)

    def test_ids_do_not_count_as_currency_evidence(self):
        grid = [["Schedule","ID","Amount"],["Opening balance","111","1,100"],
                ["Change","222","1,111"],["Net movement","333","1,111"],
                ["Closing balance","444","2,211"]]
        self.assertEqual(infer(grid),[AUTO,"text",AUTO])

    def test_bad_punctuation(self):
        rows = [["Expenses","Amount"],["A","$1,000.00"],["B","(485"],["C","$9.022.50"]]
        report,v = process(rows,{(2,1):"(485)",(3,1):"$9,022.50"})
        self.assertEqual(v,{"2:1":"(485)","3:1":"$9,022.50"})

    def test_never_substitute_a_third_reading(self):
        rows = [["Amount","YTD"],["A","5.1%"],["B","6.2%"],["C","1.1%"],["D","4.0%"],["E","4.5"]]
        report,v = process(rows,{}, {(5,1):"4.5%"})
        self.assertEqual(report["caution"],[[5,1]])
        self.assertEqual(v,{})

    def test_percent_is_preserved_only_if_actually_seen(self):
        peers = ("Yield","2.4%","3.7%","4.2%","5.0%")
        self.assertEqual(choose("4.1","4.1%",90,peers=peers)["value"],"4.1%")
        self.assertEqual(choose("4.1","4.1",90,peers=peers)["value"],"4.1")


if __name__ == "__main__":
    unittest.main()
