"""Offline synthetic checks for bounded disagreement verification."""
import copy
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
sys.path[:0] = [str(PANE), str(PANE.parent / "dist/pane/stage/ocr-vendor")]
import ocr_crops as crops
import ocr_verification as verify
import second_reader as reader
from PIL import Image


def decision(value):
    return dict(value=value, passes=1, uncertain=True, reason="Original")


def preview(size=(85,24)):
    image = Image.new("L",size,224)
    image.paste(42,(22,5,27,18))
    image.paste(66,(32,5,37,18))
    return "data:image/png;base64," + crops.encode(image)


def apply(a,b,votes,extra=None,*,chosen=None,confidence=16):
    first = [["Item","2024","2023"],["A","1,003","933"],["B","30","450"],
             ["C","123","(10)"],["D",a,"$ 82.6"]]
    checks = copy.deepcopy(first)
    checks[4][1] = b
    item = decision(a if chosen is None else chosen)
    verify.verify_disputes(first,checks,{"4:1":item},{"4:1":votes},{"variant/4:1":extra},{"4:1":confidence})
    return item,checks[4][1]


class DigitViewTests(unittest.TestCase):
    def retry(self, a="10.00", b="19.99", *, response="10.00", label="Sales",
              amount="Revenue", peer="25.00", seconds=3, extra=None, **table):
        grid = [["Item",amount,"Prior"],[label,a,peer]]
        checks = [grid[0], [label,b,peer]]
        item = {**decision(b), "cropRepeat":b, **(extra or {})}
        result = dict(checks=checks, decisions={"1:1":item}, snippets={"1:1":preview()})
        answers = {(0,"1:1"):response} if response else {}
        source = dict(cells=grid, **table)
        with patch.object(verify.third_reader,"available",return_value=True), \
             patch.object(verify.third_reader,"confirm",return_value=answers) as confirm:
            verify.corroborate([source], [result], time.monotonic()+seconds)
        self.assertEqual(source, dict(cells=grid, **table))
        self.assertEqual((grid[1][1], checks[1][1]), (a,b))
        self.assertEqual(confirm.call_count, 1)
        return item, confirm.call_args.args[0]

    def test_exact_independent_match_keeps_dispute_and_both_printed_strings(self):
        for a,b in [("10.00","19.99"),("$ 6,300","$ 6,388"),("2.7%","2.1%"),("358","356")]:
            item,jobs = self.retry(a,b,response=a)
            self.assertEqual(jobs, {(0,"1:1"):crops.encode(crops.verification_views(preview())[-1])})
            self.assertEqual(item["value"],a)
            self.assertTrue(item["reviewConflict"] and item["targetedRetry"] and item["uncertain"])
            self.assertNotIn("cropRepeat",item)
            self.assertEqual(item["passes"],2)
        for response in ("10.01","19.99","10.0","-10.00","10.00%",None):
            self.assertEqual(self.retry(response=response)[0]["value"],"19.99")

    def test_layout_warning_preserves_digit_check_and_review(self):
        a, b = "2,542,676", "2,042,676"
        for response in (a, b, None):
            with self.subTest(response=response):
                item, jobs = self.retry(a, b, response=response, layoutWarning=True)
                self.assertEqual((item, jobs), self.retry(a, b, response=response))
                self.assertEqual(item["value"], a if response == a else b)
                if response == a:
                    self.assertTrue(item["reviewConflict"] and item["targetedRetry"] and item["uncertain"])

    def test_two_columns_require_matching_label_distinct_peers_and_exact_confirmation(self):
        def retry(label="North", check="North", heading="Revenue", peer="75", response="$320"):
            first = [["Item",heading], ["East","25"], [label,"$320"], ["West",peer]]
            checks = copy.deepcopy(first)
            checks[2] = [check,"$329"]
            item = decision("$329")
            result = dict(checks=checks, decisions={"2:1":item}, snippets={"2:1":preview()})
            with patch.object(verify.third_reader,"available",return_value=True), \
                 patch.object(verify.third_reader,"confirm",return_value={(0,"2:1"):response}) as confirm:
                verify.corroborate([{"cells":first}], [result], time.monotonic()+3)
            self.assertEqual(list(confirm.call_args.args[0]), [(0,"2:1")])
            self.assertEqual((first[2][1], checks[2][1]), ("$320","$329"))
            return item

        item = retry()
        self.assertEqual(item["value"], "$320")
        self.assertTrue(item["reviewConflict"] and item["targetedRetry"] and item["uncertain"])
        for options in [dict(check="South"), dict(label="",check=""), dict(label="17",check="17"),
                        dict(heading="SKU"), dict(peer=""), dict(peer="$25.00"), dict(peer="(25)"),
                        dict(response="320"), dict(response="$329"), dict(response="$328")]:
            with self.subTest(options=options):
                self.assertEqual(retry(**options)["value"], "$329")

    def test_digit_review_cannot_change_symbols_signs_precision_or_codes(self):
        for a,b in [("19","1.9"),("9.10","9,10"),("19","-19"),("$19","€19"),("19","19%"),
                    ("19","(19)"),("2025","2026"),("19","78"),("108","197"),("128","0128"),
                    ("11.00","11.0"),("11","1¹"),("10","1O"),("","19")]:
            with self.subTest(a=a,b=b):
                self.assertFalse(verify._digit_pair(a,b))
        for options in [dict(estimated=True),dict(recovered=True),dict(seconds=.1),
                        dict(peer=""),dict(amount="SKU"),dict(label="Invoice"),dict(extra={"previousCheck":"12"}),
                        dict(extra={"reviewConflict":True}),dict(extra={"cropConfirmed":True}),
                        dict(extra={"crossCheck":"19.99"}),dict(extra={"targetedRetry":True})]:
            with self.subTest(options=options):
                self.assertEqual(self.retry(**options)[0]["value"],"19.99")

    def test_digit_review_respects_existing_capacity_and_arithmetic(self):
        n = 12
        first = [["Item"]+["Amount"]*n, ["A"]+["106"]*n]
        checks = [first[0], ["A"]+["196"]*n]
        shots = {f"1:{c}":preview() for c in range(1,n+1)}
        jobs = {(0,k):v.split(",")[1] for k,v in shots.items()}
        result = dict(checks=checks,snippets=shots,decisions={k:decision("196") for k in shots})
        def retries(**opts):
            return verify._digit_views([{"cells":first}], [{**result,**opts}], jobs, time.monotonic()+3)
        self.assertFalse(retries(redacted=["1:2"]))
        self.assertFalse(retries(checks=[first[0], [None]+["196"]*n]))
        with patch.object(verify.third_reader,"MAX_BYTES",1):
            self.assertFalse(retries())
        with patch.object(crops,"verification_views",side_effect=ValueError("invalid")):
            self.assertFalse(retries())
        with patch.object(verify.finance,"relations",return_value=[((1,1,1),(1,3,-1))]):
            targets = retries()
        self.assertEqual(len(targets),8)
        self.assertEqual(len(jobs),n)
        self.assertFalse(targets.intersection({(0,"1:1"),(0,"1:3")}))

    def test_stacked_identifiers_and_row_totals_are_not_candidates(self):
        for grid in [
            [["Sales report","",""], ["Name","SKU","Prior"], ["West","170","41"]],
            [["Region","North","South","Total"], ["West","170","41","211"]],
        ]:
            checks = copy.deepcopy(grid)
            checks[-1][1] = "190"
            key = f"{len(grid)-1}:1"
            result = dict(checks=checks, snippets={key:preview()}, decisions={key:decision("190")})
            jobs = {(0,key):preview().split(",")[1]}
            self.assertFalse(verify._digit_views([{"cells":grid}], [result], jobs, time.monotonic()+3))

    def test_detached_rule_and_attached_unit_require_all_original_digits(self):
        def choose(raw,crop):
            first = [["Item","Price"],["A","20"],["B","25"],["C",raw]]
            checks = first[:-1]+[["C",crop]]
            item = decision(crop)
            verify.prefer_grid_amount({"cells":first}, checks, {"3:1":item}, {"3:1":crop})
            self.assertEqual((first[3][1],checks[3][1]),(raw,crop))
            return item
        for raw,crop in [("$ 352","| $352"), ("€ 4.20","€4.20 |")]:
            item = choose(raw,crop)
            self.assertEqual(item["value"],raw)
            self.assertTrue(item["uncertain"] and item["targetedRetry"])
        for crop in ("| $353","| $3 52","|$352","| -$352","| €352","| 352","| $3.52"):
            self.assertEqual(choose("$ 352",crop)["value"],crop)


class VerificationTests(unittest.TestCase):
    def test_ruled_views_need_a_separate_full_height_line_at_the_correct_edge(self):
        cell = Image.new("L", (80, 28), 245)
        cell.paste(50, (23, 6, 32, 21))
        def views(token):
            return crops.verification_views("data:image/png;base64," + crops.encode(cell), ruled=token)
        self.assertFalse(views("|8"))
        cell.paste(30, (2, 0, 4, 28))
        self.assertEqual(len(views("|8")), 2)
        first = [["Count"], ["3"], [""], ["5"]]
        snippet = "data:image/png;base64," + crops.encode(cell)
        with patch.object(crops, "line_reader"), patch.object(crops, "recognize", return_value=("8", 90)):
            for enabled in (False, True):
                queries = {}
                verify.read_variants(first, [["Count"], ["3"], ["|8"], ["5"]], {"2:0":snippet},
                                     queries, [0, 10000], [1, 1], time.monotonic()+5, ruled=enabled)
                self.assertEqual("ruled/2:0" in queries, enabled)
        self.assertFalse(views("8 |"))
        self.assertFalse(views("| 8 |"))
        self.assertFalse(views("| 0"))  # Solid ink isn't a zero.
        cell.paste(40, (76, 0, 78, 28))
        self.assertEqual(len(views("| 8 |")), 2)
        cell.paste(30, (4, 10, 12, 11))
        self.assertFalse(views("|8"))

    def test_ruled_retry_uses_original_digits_and_requires_independent_agreement(self):
        def retry(a, b, answer, *, votes=None, header="Amount", peers=("13", "28")):
            first = [["Item", header], ["A", peers[0]], ["B", peers[1]], ["C", a]]
            checks = copy.deepcopy(first)
            checks[3][1] = b
            item = decision(b)
            verify.verify_disputes(first, checks, {"3:1":item},
                                   {"3:1":votes or [(answer, 91), (answer, 89)]},
                                   {"ruled/3:1":answer}, {})
            return item, checks[3][1]

        for a, b, amount in [("29", "|29", "29"), ("$83.00", "| $83.00 |", "$83.00"), ("", "7 |", "7")]:
            item, check = retry(a, b, amount)
            self.assertEqual((item["value"], check), (amount, b if a else amount))
            self.assertTrue(item["targetedRetry"] and item["uncertain"])
            if not a:
                self.assertEqual(item["previousCheck"], b)
        item, check = retry("$ 83.00", "| $83.00", "$83.00")
        self.assertEqual((item["value"], check), ("$ 83.00", "| $83.00"))
        self.assertTrue(item["targetedRetry"] and item["uncertain"])
        for a, b, answer in [("29", "|29", "28"), ("$ 8 3", "| $83", "$83"), ("", "|37", "37"), ("29", "2|9", "29"),
                             ("29", "|-29", "-29"), ("$29", "|29", "29"), ("", "|7", "1")]:
            self.assertNotIn("targetedRetry", retry(a, b, answer)[0])
        for options in ({"votes":[("7", 94)]}, {"votes":[("1", 94)]*2},
                        {"peers":("1", "")}, {"header":"SKU"}):
            self.assertNotIn("targetedRetry", retry("", "| 7", "7", **options)[0])

    def test_currency_stroke_needs_matching_digits_units_and_repeat(self):
        for amount in ("6.3", "315", "2,420", "1,850.90"):
            dollar = "$ " + amount
            item, check = apply("S " + amount, dollar, [(dollar, 93)]*2)
            self.assertEqual((item["value"], check), (dollar, dollar))
            self.assertTrue(item["targetedRetry"] and item["uncertain"])
        for a,b,extra in [("S 15","$ 16",None), ("S 15","€ 15",None), ("S 15","$ 15","S 15"),
                          ("S 015","$ 015",None), ("S (15)","$ (15)",None), ("S 1,5","$ 1,5",None)]:
            item, check = apply(a,b,[(b,97)]*2,extra)
            self.assertEqual((item["value"], check), (a,b))
        self.assertEqual(apply("S 16","$ 16",[("$ 16",94)])[0]["value"], "S 16")

    def test_dollar_retry_respects_currency_evidence_from_either_reading(self):
        for label,neighbor,header in [("Sales (EUR)","$ 16","2024"),
                                      ("Sales","€ 16","2024"),("Sales","$ 16","EUR")]:
            first = [["Item","2024","2023"],[label,"S 15",neighbor]]
            checks = [["Item",header,"2023"],["Sales","$ 15","$ 16"]]
            item = decision("S 15")
            verify.verify_disputes(first,checks,{"1:1":item},{"1:1":[("$ 15",95)]*2},{},{"1:1":16})
            self.assertEqual(item["value"],"S 15")

    def test_detached_currency_needs_a_full_match_in_two_crops(self):
        readings = [("$ 7,950",89),("$ 7,950",85)]
        for alternate in ["$ 7.950","S 7,950","S$ 7,950"]:
            item,check = apply("7,950",alternate,readings)
            self.assertEqual((item["value"],check),("$ 7,950","$ 7,950"))
            self.assertEqual(item["previousCheck"],alternate)
            self.assertTrue(item["uncertain"] and item["targetedRetry"])
        for other,votes in [("€ 7,950",readings),("S 7,951",readings),("-7,950",readings),
                            ("S 7,950",readings[:1]),("S 7,950",[("$ 7.950",96)]*2),
                            ("S 7,950",[("$ 7,950",90),("$ 7,950",74)])]:
            item,check = apply("7,950",other,votes)
            self.assertEqual((item["value"],check),("7,950",other))
        views = crops.verification_views(preview(),detached=True)
        self.assertEqual(len({view.size for view in views}),3)

    def test_accounting_boundaries_must_keep_every_number_and_symbol(self):
        boxes = [[0,0,90,22],[90,0,180,22]]
        image = Image.new("L",(180,22),255)
        for x in [5,31,40,49,58,78,133,142,151,160]:
            image.paste(25,(x,6,x+5,16))
        self.assertEqual(crops.accounting_edges(image,boxes), [[0,0,70,22],[70,0,180,22]])
        image.paste(25,(59,8,78,10))
        self.assertIsNone(crops.accounting_edges(image,boxes))
        first = [["Sales","$ 8,825 $","5,670"]]
        for a,b,score,accepted in [
                ("$ 8,825","$ 5,670",90,True),("$ 8,825","$ 5,870",90,False),
                ("$ 8,825","$ 5,670",79,False),("$ 8,825","$ 5.670",90,False),
                ("($ 8,825)","$ 5,670",90,False),("$ 8,825","£ 5,670",90,False)]:
            choices = {"0:1":decision(first[0][1]),"0:2":decision(first[0][2])}
            verify.confirm_accounting(first,[["Sales",a,b]],choices,[(0,1,(score,)),(0,2,(92,))])
            for col,key in enumerate(("0:1","0:2"),1):
                self.assertEqual("targetedRetry" in choices[key],accepted)
                self.assertEqual(choices[key]["value"],(a,b)[col-1] if accepted else first[0][col])
                self.assertTrue(choices[key]["uncertain"])

    def test_faint_rule_cannot_supply_zero_evidence(self):
        image=Image.new("L",(80,20),255)
        for shade in (0,170):
            image.paste(shade,(0,19,80,20))
            png="data:image/png;base64,"+crops.encode(image)
            self.assertFalse(crops.verification_views(png,isolated=True,zero=True))
        image.paste(25,(35,4,42,16))
        self.assertFalse(crops.hollow_glyph(image))
        image.paste(255,(37,6,40,14))
        self.assertTrue(crops.hollow_glyph(image))
        image.paste(0,(34,9,43,11))
        self.assertFalse(crops.hollow_glyph(image))

    def test_views_bounded_and_different(self):
        variants=crops.verification_views(preview())
        self.assertEqual(len(variants),3)
        self.assertEqual(len(set(im.size for im in variants)),3)
        for im in variants:
            self.assertLessEqual(im.width,1400)
        for size in [(385,24),(120,97),(8,12)]:
            self.assertEqual(crops.verification_views(preview(size)),[])

    def test_deadline_cell_count_and_query_budget(self):
        first=[["Item","Amount"],["A","30"],["B","50"]]
        checks=[["Item","Amount"],["A","3O"],["B","5O"]]
        snippets={"1:1":preview(),"2:1":preview()}
        deadline=time.monotonic()+10
        with patch.object(crops.tesserocr,"PyTessBaseAPI") as api, \
                patch.object(crops,"recognize",return_value=("30",90)) as ocr:
            for until,allowance in [(0,[3,1]),(deadline,[0,1]),(deadline,[3,.01])]:
                self.assertFalse(verify.read_variants(first,checks,snippets,{},[0,10000],allowance,until))
            api.assert_not_called()
            allowance,queries=[1,1],{}
            for i in range(2):
                verify.read_variants(first,checks,snippets,queries,[0,0],allowance,deadline)
            self.assertEqual(allowance[0],0)
            self.assertFalse(queries)
            self.assertEqual(ocr.call_count,2)

    def test_repeat_supports_only_the_exact_selected_value(self):
        repeat=[("7,950",76),("7,950",90)]
        item,check=apply("7,950","7.950",repeat,"7,950")
        self.assertEqual(item["cropRepeat"],"7,950")
        self.assertEqual(item["crossCheck"],"7,950")
        self.assertTrue(item["uncertain"])
        self.assertEqual(check,"7.950")
        for votes in [repeat[:1],repeat+[("7,960",93)],repeat+[("(7,950)",93)],
                      [("7,950",74),("7,950",90)],[("7,950",80),("7,950",84)],
                      [("7.950",90),("7.950",92)]]:
            item,_=apply("7,950","7.950",votes,"7.950")
            self.assertNotIn("cropRepeat",item)
            self.assertNotIn("crossCheck",item)
            self.assertEqual(item["value"],"7,950")

    def test_faint_paper_recovery_keeps_differences_and_needs_independent_agreement(self):
        plain,_=apply("S 872.5","Net sales",[("$ 872.5",96)]*2,"$ 872.5",confidence=84)
        self.assertNotIn("targetedRetry",plain)
        for a,b,target in [("S 872.5","Noi se","$ 872.5"),("I,4xy..","","2,476.1")]:
            votes=[(target,95),(target,87)]
            item,check=apply(a,b,votes,target)
            self.assertEqual((item["value"],check),(target,target))
            self.assertEqual(item["previousCheck"],b)
            self.assertTrue(item["targetedRetry"] and item["uncertain"])
            for weak,cross in [(votes[:1],target),(votes,""),(votes,"-"+target)]:
                plain,check=apply(a,b,weak,cross)
                self.assertEqual((plain["value"],check),(a,b))
                self.assertNotIn("targetedRetry",plain)
        target="2,476.1"
        for a,b in [("1,4xy..",""),("I,3xy..",""),("-I,4xy..",""),("I,4xy..","USD"),
                    ("(I,4xy)",""),("I,4xy%",""),("2,470.1",""),("I,4xy..","7")]:
            item,_=apply(a,b,[(target,92)]*2,target)
            self.assertEqual(item["value"],a)

    def test_observed_split_repaired_only_with_repeated_digits_and_unit(self):
        for original,other,expected in [("$ 74,209 $","$ 74,209","$ 74,209"),
                                        ("153,970","153.97 0","153,970")]:
            item,check=apply(original,other,[(expected,97)]*2,expected,chosen=other if original==expected else original)
            self.assertEqual(item["value"],expected)
            self.assertTrue(item["targetedRetry"] and item["uncertain"])
            self.assertEqual(check,other)
        for other in ["153.96 0","-153.97 0","153.97 0%","153.970","$ 153.97 0"]:
            item,_=apply("153,970",other,[("153,970",95)]*2,"153,970",chosen=other)
            self.assertEqual(item["value"],other)

    def test_adjacent_amounts_under_a_caption_still_need_separate_periods(self):
        for header,ok in [(["Item","2025","2024"],True),(["Item","2025","Change"],False)]:
            rows=[["Period ended June 30", "", ""],header,["Sales","$ 6,412 $ 9,853",""]]
            checks=rows[:2]+[["Sales","$ 6412","S 9.853"]]
            items={"2:1":decision(rows[-1][1]),"2:2":decision(checks[-1][2])}
            verify.paired_currency(rows,checks,items,{"2:1":[("$ 6,412",97)],"2:2":[("S 9,853",95)]})
            self.assertEqual(checks[-1][1:]==["$ 6,412","$ 9,853"],ok)

    def test_adjacent_amounts_require_both_observed_crops(self):
        def pair(b="S 2.851",crop="S 2,851",right="",period="2023"):
            first=[["Area","2024",period],["East","$ 3,407 $ 2,851",right]]
            checks=[first[0],["East","$ 3407",b]]
            items={"1:1":decision(first[1][1]),"1:2":decision(b)}
            votes={"1:1":[("$ 3,407",95)],"1:2":[(crop,88)]}
            verify.paired_currency(first,checks,items,votes)
            return checks[1],items
        checks,items=pair()
        self.assertEqual(checks[1:],["$ 3,407","$ 2,851"])
        self.assertTrue(all(d["targetedRetry"] and d["uncertain"] for d in items.values()))
        for options in [dict(b="S 2.857"),dict(crop="S 2,855"),dict(right="100"),
                        dict(period="Rate"),dict(b="(2,851)"),dict(b="€ 2,851")]:
            _,items=pair(**options)
            self.assertFalse(any(d.get("targetedRetry") for d in items.values()))

    def test_isolated_strokes_keep_their_brackets_and_require_two_models(self):
        first=[["Item","2024","2023"],["Profit","(87)","(90)"],["Loss","(73)","(25)"],
               ["Other","","115"],["Balance","84","40"]]
        for third in [None,"11","(10)","(11)"]:
            checks=copy.deepcopy(first)
            checks[3][1]="(il)"
            item=decision("")
            with patch.object(verify.third_reader,"confirm",return_value={"3:1":third}):
                verify.isolated_strokes(first,checks,{"3:1":item},{"3:1":[]},{"variant/3:1":"image"},
                                        {"variant/3:1":"(11)"},time.monotonic()+3)
            self.assertEqual(item["value"],"(11)" if third=="(11)" else "")
            self.assertTrue(item["uncertain"])

    def test_dash_stroke_requires_separate_ocr_and_excludes_gridlines(self):
        box=[0,0,110,24]
        image=Image.new("L",(110,24),255)
        image.paste(35,(65,11,80,13))
        image.paste(0,(0,23,110,24))
        with patch.object(crops,"recognize",return_value=("—",82)) as ocr:
            self.assertEqual(crops.confirmed_dash(None,image,box),("—",82))
            ocr.side_effect = [("—",55), ("—",84)]
            self.assertEqual(crops.confirmed_dash(None,image,box),("—",84))
            ocr.side_effect = [("—",65), ("0",95)]
            self.assertIsNone(crops.confirmed_dash(None,image,box))
            ocr.side_effect = None
            ocr.return_value=("0",93)
            self.assertIsNone(crops.confirmed_dash(None,image,box))
            ocr.reset_mock()
            for region in [(4,11,108,13),(70,4,72,20),(58,10,60,14)]:
                noise=image.copy()
                noise.paste(20,region)
                self.assertIsNone(crops.confirmed_dash(None,noise,box))
            ocr.assert_not_called()


class GridReviewTests(unittest.TestCase):
    def sample(self, secondary="Ja", side="left"):
        pixels = Image.new("L", (80, 28), 245)
        pixels.paste(50, (24, 6, 34, 21))
        if side:
            x = 2 if side == "left" else 76
            pixels.paste(10, (x, 0, x+2, 28))
        table = {"cells":[["Item", "Count"], ["A", "43"]]}
        result = {"checks":[["Item", "Count"], ["A", secondary]], "decisions":{"1:1":decision("43")},
                  "snippets":{"1:1":"data:image/png;base64," + crops.encode(pixels)}}
        return table, result

    def test_detached_border_requires_measured_pixels_and_exact_print(self):
        def measure(token, side="left", heading="Amount", seconds=3, **flags):
            table, result = self.sample(token, side)
            table["cells"][0][1] = heading
            table["cells"].append(["B", "39"])
            result["checks"].append(["B", "39"])
            item = result["decisions"]["1:1"]
            item.update(flags)
            before = dict(item)
            with patch.object(crops, "line_reader") as reader:
                verify.review_grid_amounts([table], [result], time.monotonic()+seconds, [0, 0])
                reader.assert_not_called()
            measured = item.pop("detachedRule", None)
            self.assertEqual(item, before)
            return measured

        self.assertEqual(measure("| 43"), "| 43")
        self.assertEqual(measure("43 |", side="right"), "43 |")
        for token in ("43 |", "|43", "| 43 |", "| 44", "| -43", "| 43%", "| 043", "43"):
            self.assertIsNone(measure(token), token)
        for options in [dict(side=None), dict(seconds=0), dict(heading="SKU"), dict(contested=True),
                        dict(previousCheck="43"), dict(reviewConflict=True), dict(targetedRetry=True)]:
            self.assertIsNone(measure("| 43", **options), options)

    def test_detached_border_cannot_override_a_conflicting_amount(self):
        for original, conflict in [("(345)", "345"), ("12%", "12"), ("$36", "$38")]:
            item = decision(original)
            verify.check_review_conflict(item, original, "| "+original, conflict)
            self.assertTrue(item["reviewConflict"])
        table, result = self.sample("| 43")
        table["cells"].append(["B","39"])
        result["checks"].append(["B","39"])
        with patch.object(crops, "line_reader"), patch.object(
                crops, "recognize", side_effect=[("43", 92), ("143", 90)]):
            verify.review_grid_amounts([table], [result], time.monotonic()+5, [1, .8])
        item = result["decisions"]["1:1"]
        self.assertEqual(item["value"], "43")
        self.assertTrue(item["reviewConflict"])

    def test_bad_crop_does_not_publish_partial_border_evidence(self):
        table, result = self.sample("| 43")
        table["cells"].append(["B", "39"])
        result["checks"].append(["B", "| 39"])
        result["decisions"]["2:1"] = decision("39")
        result["snippets"]["2:1"] = "data:image/png;base64,invalid"
        before = copy.deepcopy(result)
        allowance = [0, 0]
        verify.review_grid_amounts([table], [result], time.monotonic()+5, allowance)
        self.assertEqual(result, before)
        self.assertEqual(allowance, [0, 0])

    def test_two_strong_votes_support_only_the_unchanged_reading(self):
        for secondary in ("Ja", "| 43", "[43", "|43"):
            table, result = self.sample(secondary)
            expected = copy.deepcopy(result)
            expected["decisions"]["1:1"].update(reviewRepeat="43", passes=3)
            with patch.object(crops, "line_reader"), patch.object(
                    crops, "recognize", side_effect=[("43", 85), ("43", 92)]) as ocr:
                allowance = [1, .8]
                verify.review_grid_amounts([table], [result], time.monotonic()+5, allowance)
                self.assertEqual(result, expected)
                self.assertEqual(allowance[0], 0)
                self.assertNotEqual(*(call.args[1].size for call in ocr.call_args_list))
        for votes in ([("43", 84), ("43", 99)], [("48", 99), ("43", 90)], [(None, 0), ("43", 90)]):
            table, result = self.sample()
            with patch.object(crops, "line_reader"), patch.object(crops, "recognize", side_effect=votes):
                verify.review_grid_amounts([table], [result], time.monotonic()+5, [1, .8])
                self.assertNotIn("reviewRepeat", result["decisions"]["1:1"])

    def test_grid_reviews_require_physical_rules_and_no_conflicting_evidence(self):
        for secondary, side in (("ja", None), ("[43", "right"), ("|43", "right"), ("43 |", "left")):
            self.assertFalse(list(verify._grid_reviews(*self.sample(secondary, side), time.monotonic()+5)))
        for a, b in [("43", ""), ("43", "|"), ("43", "USD"), ("43", "43%"), ("43", "|-43"),
                     ("43", "|143"), ("043", "ja"), ("(43)", "ja"), ("4", "[4"), ("43", "[43]")]:
            self.assertFalse(verify._review_pair(a, b))
        for key in ("signRetry", "targetedRetry", "separatorRetry", "previousCheck", "contested"):
            table, result = self.sample()
            result["decisions"]["1:1"][key] = True
            self.assertFalse(list(verify._grid_reviews(table, result, time.monotonic()+5)))
        for votes, extra in [([("45", 85)], None), ([], "4.3")]:
            item, _ = apply("43", "Ja", votes, extra)
            self.assertTrue(item["reviewConflict"])

    def test_dim_border_retry_needs_support_and_visible_space_after_the_rule(self):
        def shadow(level, fringe, supported=True, token="Ja"):
            table, result = self.sample(token)
            pixels = Image.new("L", (80, 28), level)
            pixels.paste(40, (24, 6, 34, 21))
            pixels.paste(10, (2, 0, 4, 28))
            if fringe:
                pixels.paste(40, (4, 6, 4+fringe, 19))
            result["snippets"]["1:1"] = "data:image/png;base64," + crops.encode(pixels)
            result["decisions"]["1:1"]["corroborated"] = supported
            return list(verify._grid_reviews(table, result, time.monotonic()+5))

        self.assertEqual(len(shadow(118, 2)), 1)
        self.assertEqual(len(shadow(180, 1)), 1)
        self.assertFalse(shadow(118, 1, False))
        self.assertFalse(shadow(180, 1, False))
        self.assertFalse(shadow(180, 3))
        self.assertFalse(shadow(80, 1))
        self.assertFalse(shadow(255, 1))
        self.assertFalse(shadow(180, 1, token="[43"))
        self.assertFalse(shadow(180, 1, token="42"))

    def test_dim_border_retry_cannot_displace_a_standard_review(self):
        table, result = self.sample()
        result["snippets"]["1:2"] = result["snippets"]["1:1"]
        pixels = Image.new("L", (80, 28), 120)
        pixels.paste(40, (24, 6, 34, 21))
        pixels.paste(10, (2, 0, 4, 28))
        result["snippets"]["1:1"] = "data:image/png;base64," + crops.encode(pixels)
        result["decisions"]["1:1"]["cropConfirmed"] = True
        result["decisions"]["1:2"] = decision("51")
        table["cells"][0].append("Value")
        table["cells"][1].append("51")
        result["checks"][0].append("Value")
        result["checks"][1].append("ja")
        with patch.object(crops, "line_reader"), patch.object(crops, "recognize", return_value=("51", 92)):
            verify.review_grid_amounts([table], [result], time.monotonic()+5, [1, .8])
        self.assertEqual(result["decisions"]["1:2"]["reviewRepeat"], "51")
        self.assertEqual(result["decisions"]["1:1"]["passes"], 1)

    def test_prior_number_or_separator_disagreement_blocks_new_evidence(self):
        for alternate, score, extra, blocked in [
                ("4.3", 85, {}, True), ("48", 95, {}, True), ("| 43", 90, {}, False),
                ("", 0, {"1:1":"−43"}, True), ("43", 88, {"1:1":"43"}, False)]:
            table, result = self.sample()
            result["decisions"] = reader._decisions(
                table, result["checks"], [(1, 1, (48, alternate, score))], extra, set(), {}, {})
            self.assertEqual(bool(result["decisions"]["1:1"].get("reviewConflict")), blocked)
            self.assertEqual(bool(list(verify._grid_reviews(table, result, time.monotonic()+5))), not blocked)

    def test_no_review_on_incomplete_or_recovered_tables_or_exhausted_budget(self):
        table, result = self.sample()
        later = time.monotonic()+5
        with patch.object(crops, "line_reader") as reader:
            for key in ("fallback", "estimated", "recovered", "layoutWarning"):
                verify.review_grid_amounts([{**table, key:True}], [result], later, [1, .8])
            verify.review_grid_amounts([table]*2, [result]*2, later, [1, .8])
            verify.review_grid_amounts([table], [dict(result, redacted=["0:1"])], later, [1, .8])
            for until, budget in [(0, [1, .8]), (later, [0, .8]), (later, [1, .01])]:
                verify.review_grid_amounts([table], [result], until, budget)
            result["checks"][0][1] = None
            verify.review_grid_amounts([table], [result], later, [1, .8])
            reader.assert_not_called()

    def test_optional_review_failure_keeps_the_original_decision(self):
        table, result = self.sample()
        before = copy.deepcopy(result)
        with patch.object(crops, "line_reader"), patch.object(crops, "recognize",
                side_effect=[("43", 96), RuntimeError("no reader")]):
            verify.review_grid_amounts([table], [result], time.monotonic()+5, [1, .8])
        self.assertEqual(result, before)


if __name__=="__main__":
    unittest.main()
