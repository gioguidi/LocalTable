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
        for a, b, answer in [("29", "|29", "28"), ("", "|37", "37"), ("29", "2|9", "29"),
                             ("29", "|-29", "-29"), ("$29", "|29", "29"), ("", "|7", "1")]:
            self.assertNotIn("targetedRetry", retry(a, b, answer)[0])
        for options in ({"votes":[("7", 94)]}, {"votes":[("1", 94)]*2},
                        {"peers":("1", "")}, {"header":"SKU"}):
            self.assertNotIn("targetedRetry", retry("", "| 7", "7", **options)[0])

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


if __name__=="__main__":
    unittest.main()
