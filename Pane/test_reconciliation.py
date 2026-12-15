"""Exercise OCR decisions independently from the recognizers and a live workbook."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from finance import infer, reconcile, AUTO
from choose_reading import choose, record_confirmation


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
    def test_exact_iso_heading_supports_an_observed_currency_only(self):
        for symbol,code in [("¥","JPY"),("$","USD"),("£","GBP"),("€","EUR")]:
            amount = symbol+"7,456"
            item = choose("·7,456",amount,88,heading=code)
            self.assertEqual(item["value"],amount)
            self.assertTrue(item["uncertain"])
        for heading,other,score in [("Sales","¥7,456",90),("JPY","$7,456",90),("JPY","¥7.456",90),
                                    ("JPY","¥7,457",90),("JPY","¥7,456",63),("JPY","-¥7,456",89)]:
            self.assertEqual(choose("·7,456",other,score,heading=heading)["value"],"·7,456")

    def test_original_accent_survives_an_english_only_crop(self):
        for first,second in [("Bogotá","Bogota"),("Zürich","Zurich"),("São Paulo","Sao Paulo")]:
            item = choose(first,second,94,local=second)
            self.assertEqual(item["value"],first)
            self.assertTrue(item["uncertain"])
        self.assertEqual(choose("Zürich","Zurich 4",94,local="Zurich 4")["value"],"Zurich 4")

    def test_a_damaged_dollar_sign_requires_exact_cents_and_a_statement_context(self):
        neighbors = ["Opening balance","($564.90)"]
        peers = ["2024","$600.01","($145.78)"]
        result = choose("S314.67","$314.67",91,local="S314.67",peers=peers,neighbors=neighbors)
        self.assertEqual(result["value"],"$314.67")
        self.assertTrue(result["uncertain"])
        for second,row,column in [
            ("$314.68",neighbors,peers), ("$314.67",neighbors,["$321.00"]),
            ("$314.67",["Serial","$129.00"],peers), ("$314.67",["Opening balance","800"],peers),
            ("€314.67",neighbors,peers), ("($314.67)",neighbors,peers),
        ]:
            result = choose("S314.67",second,91,local="S314.67",peers=column,neighbors=row)
            self.assertEqual(result["value"],"S314.67")

    def test_a_shared_crop_can_miss_the_crossbar_in_a_statement_label(self):
        for text in ("Revenue", "Total liabilities", "Totale", "Opening balance"):
            cropped = text.replace("e","c",1)
            decision = choose(text,cropped,94,cropped,91,cropped,neighbors=["4,200"])
            self.assertEqual(decision["value"],text)
            self.assertFalse(decision["uncertain"])
        for text,cropped,neighbors,fallback in [
            ("Reference","Refcrence",["300"],False),
            ("Revenue","Rcvenuc",["300"],False),
            ("Revenue","Rcvenue",["Notes"],False),
            ("Revenue","Rcvenue",["300"],True),
            ("Revenue 2","Revenuc 2",["300"],False),
        ]:
            with self.subTest(text=text,cropped=cropped):
                decision = choose(text,cropped,94,cropped,91,cropped,neighbors=neighbors,fallback=fallback)
                self.assertEqual(decision["value"],cropped)

    def test_fallback_cannot_count_the_first_crop_as_its_own_confirmation(self):
        decision = choose("48,000", "45,000", 92, "48,000", 89, fallback=True)
        self.assertEqual(decision["passes"], 0)
        self.assertTrue(decision["uncertain"])
        self.assertIn("disagree", decision["reason"])
        confirmed = choose("48,000", "45,000", 92, "48,000", 89, "45,000", fallback=True)
        self.assertEqual((confirmed["passes"], confirmed["value"]), (1, "45,000"))
        self.assertTrue(confirmed["uncertain"])

    def test_retries_do_not_clear_printed_conflicts(self):
        conflicts = [("14", "(14)"), ("14", "14%"), ("36", "39"), ("120", "1200"),
                     ("5.10", "5,10"), ("12", "−12"), ("£4", "$4"), ("12", "012"),
                     (".2", "2"), ("12", "12M"), ("10", "10 bps"), ("—", "0"), ("-", "16"),
                     ("–", "(16)"), ("-", "-16"), ("%", "14%"),
                     ("10m²","10m2"), ("12¹","121"), ("24.5*","25.5*"), ("1.2(a)","(1.2)(a)"),
                     ("12.4%[1]","12.4[1]"), ("2.50†","2.50"), ("34–","34+"), ("10 25","1025"),
                     ("12 million","12 billion"), ("12m/s","12km/s"), ("15 bps*","15%*"), ("5M","5m"),
                     ("FY 2024A","FY 2024E"), ("2024F","2024"), ("2025E","2026E"), ("Q1 2025","Q2 2025"),
                     ("USD 100","EUR 100"), ("4 CAD","4 AUD"), ("¥ 4","$ 4"), ("₹40","¥40"), ("1$2","12"),
                     ("USD","EUR"), ("$mm","$bn"), ("%","bps"), ("−","+"), ("£","€"), ("¥","¥14"),
                     ("Sales ($mm)","Sales ($bn)"), ("(in millions)","(in thousands)"),
                     ("2022","M22"), ("2022","P23"), ("2.2","().2")]
        for a, b in conflicts:
            for first, second in ((a,b), (b,a)):
                for retry, local in ((first, None), (first, first), (second, second)):
                    with self.subTest(first=first, second=second, retry=retry, local=local):
                        choice = choose(first, second, 91, retry, 80, local)
                        self.assertTrue(choice["uncertain"])
                        grid = [["Item","Amount"],["North",first]]
                        checks = [["Item","Amount"],["North",second]]
                        reconcile(grid, checks, {"1:1":choice}, lambda _: {})
                        self.assertIn(choice["value"], (first,second))
                        record_confirmation(choice, first, second, choice["value"])
                        self.assertTrue(choice["corroborated"])
                        self.assertTrue(choice["uncertain"])

    def test_equivalent_formats_and_confirmed_garbled_text(self):
        for first, second in (("$ 4","4"), ("$ (14)","−14"), ("(12%)","-12%"),
                              ("１４","14"), ("1 245.88","1245.88"), ("1’234","1'234"),
                              ("1 250 000","1250000"), ("￥ (12)","-12"), ("(4£)","−4"),
                              ("FY 2024A","fy2024a"), ("A 103","A103")):
            self.assertFalse(choose(first, second, 91, first, 80)["uncertain"])
        for first, second in (("2022","P22"), ("0.2","().2")):
            choice = choose(first, second, 91, first, 80)
            self.assertTrue(choice["uncertain"])
            record_confirmation(choice, first, second, first)
            self.assertTrue(choice["corroborated"])
            self.assertTrue(choice["uncertain"])
        choice = choose("", "20", 91)
        record_confirmation(choice, "", "20", "20")
        self.assertFalse(choice["uncertain"])

    def test_third_reading_can_contest_but_never_replace_the_choice(self):
        choice = choose("—", "20", 91, "—", 80)
        record_confirmation(choice, "—", "20", "20")
        self.assertTrue(choice["contested"])
        self.assertTrue(choice["uncertain"])
        self.assertEqual(choice["value"], "—")
        record_confirmation(choice, "—", "20", "21")
        self.assertEqual(choice["value"], "—")

    def test_crop_currency_conflicts_survive_even_when_digits_agree(self):
        grid = [["Branch","Value"],["East","$20"],["West","$15"],["Total","$55"]]
        for crop,expected in [("€20",[[1,1]]),("USD 20",[]),("20",[])]:
            report,decisions = process(grid,{}, {(1,1):crop})
            self.assertEqual(report["caution"],expected)
            self.assertEqual(decisions,{})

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

    def test_mixed_year_notes_and_padding_are_not_amounts(self):
        rows = [["Category","Notes","2024","2023A",""],["East","4","10","12",""],
                ["West","7","20","19",""],["Total","6","30","31",""]]
        report,_ = process(rows,{})
        self.assertEqual((report["exact"],report["different"]),(2,0))
        rows[3][3] = "35"
        report,_ = process(rows,{})
        self.assertEqual(report["issues"],[[3,3]])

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
