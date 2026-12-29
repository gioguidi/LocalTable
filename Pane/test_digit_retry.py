"""Limit disputed-digit retries to strongly corroborated readings. Run after staging."""
import copy
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

PANE = Path(__file__).resolve().parent
STAGE = PANE.parent / "dist/pane/stage"
sys.path[:0] = [str(PANE), str(STAGE / "ocr-vendor")]
import ocr_crops as crops
import ocr_verification as verify
import second_reader as reader
from PIL import Image


def sample(a="18,562,012",b="19,562,012",rows=None):
    grid=rows or [["Year","2024"],["Net profit",a]]
    checks=copy.deepcopy(grid)
    checks[1][1]=b
    text="data:image/png;base64,"+crops.encode(Image.new("L",(122,17),225))
    return [{"cells":grid,"fallback":True}],[{"checks":checks,"decisions":{"1:1":{"uncertain":True,"reason":"Original","value":a,"passes":2}},
        "snippets":{"1:1":text},"redacted":[]}]

class DigitRetryTests(unittest.TestCase):
    def test_gridline_never_reinterprets_numeric_row_labels(self):
        table = {"cells": [["Year"], ["2022"], ["2023"], ["2024"]]}
        checks = [["Year"], ["| 2022"], ["2023"], ["2024"]]
        decisions = {"1:0": {"value":"| 2022", "uncertain":True}}
        verify.prefer_grid_amount(table, checks, decisions, {"1:0":"| 2022"})
        self.assertEqual(decisions["1:0"]["value"], "| 2022")

    def test_gridline_keeps_original_amount_for_review_only(self):
        def decide(original, crop, *, flags=None, header="Amount", label="Goods",
                   peers=("14", "36"), extra=None):
            first = [["Item", header], [label, original], ["A", peers[0]], ["B", peers[1]]]
            checks = copy.deepcopy(first)
            checks[1][1] = crop
            table = {"cells": first, **(flags or {})}
            readings = {"1:1": crop} if extra is None else extra
            result = reader._decisions(table, checks, [(1, 1, (94, crop, 94))], readings, set(), {}, {})
            self.assertEqual((first[1][1], checks[1][1]), (original, crop))
            return result["1:1"]

        for original, crop in [("$1,200", "| $1,200"), ("(4.25)", "(4.25) |"),
                               ("0,0125", "| 0,0125"), ("8%", "| 8%")]:
            item = decide(original, crop)
            self.assertEqual(item["value"], original)
            self.assertTrue(item["uncertain"] and item["targetedRetry"])
            self.assertEqual(item["passes"], 2)

        for flag in ("estimated", "layoutWarning", "recovered", "fallback"):
            self.assertNotIn("targetedRetry", decide("21", "| 21", flags={flag: True}))
        for options in ({"header": "Code"}, {"label": "Invoice"}, {"peers": ("4", "")}, {"extra": {}}):
            self.assertNotIn("targetedRetry", decide("21", "| 21", **options))
        for original, crop in [("21", "|21"), ("21", "| 21 |"), ("21", "2|1"), ("21", "1 21"),
                               ("21", "| 22"), ("21", "| -21"), ("21", "| 21%"), ("€21", "| $21"),
                               ("2,100", "| 2.100"), ("0021", "| 0021"), ("2¹", "| 2¹"), ("", "| 21")]:
            self.assertNotIn("targetedRetry", decide(original, crop))

    def test_damaged_repeated_heading_requires_an_observed_exact_retry(self):
        body = Image.new("L",(320,20),255)
        heading = "Revenue from continuing operations"
        first = heading.replace("continuing","continulng")
        second = heading.replace("Revenue","Revenuc")
        def probe(a,b):
            return verify.repeated_heading(None,body,[0,0,*body.size],heading,a,b)
        with patch.object(crops,"recognize",return_value=(heading,82)) as ocr:
            self.assertEqual(probe(first,second),heading)
            for changed in ("", first.replace("i","1"), first.replace(" ","-"), "Interest on deposits"):
                self.assertIsNone(probe(changed,second))
            ocr.return_value = (first,91)
            self.assertIsNone(probe(first,second))
            ocr.return_value = (heading,78)
            self.assertIsNone(probe(first,second))

    def test_grouping_retry_uses_only_the_original_complete_amount(self):
        peers = ("4,100", "(2,050)")
        item = reader.choose("8、246","$ 8,246",79,peers=peers)
        self.assertTrue(item["uncertain"])
        self.assertEqual(item["value"],"$ 8,246")
        for original,other in [("8、246","$ 8,247"),("8、246","$ 8.246"),
                               ("8、246","(8,246)"),("(8、246)","8,246"),
                               ("8、246","8,246%"),("8、246",""),("08、246","8,246")]:
            result = reader.choose(original,other,96,peers=peers)
            self.assertTrue(result["uncertain"])
            self.assertEqual(result["value"],original)
        for others,confidence,fallback in [(peers,74,False),(peers,95,True),
                                            (peers[:1],95,False),(("4,100","2,050)"),95,False)]:
            result = reader.choose("8、246","$ 8,246",confidence,peers=others,fallback=fallback)
            self.assertEqual(result["value"],"8、246")
            self.assertTrue(result["uncertain"])

    def test_small_print_retains_pale_tail_without_using_grayscale_as_a_value(self):
        paper = Image.new("L",(100,16),255)
        for x in (30,40,55,65):
            paper.paste(0,(x,3,x+3,11))
        # The same high contrast digits, one with a faint descending stroke.
        paper.paste(190,(48,9,50,11))
        faint = paper.copy()
        faint.paste(190,(48,11,50,13))
        box = [0,0,100,16]
        crop = crops.small_print(faint,box)
        plain = crops.small_print(paper,box)
        self.assertEqual(crop.size,plain.size)
        self.assertNotEqual(crop.tobytes(),plain.tobytes())
        self.assertLess(crop.width,250)
        self.assertNotEqual(crop.size,crops.small_print(faint,box,fallback_view=True).size)

    def test_small_print_declines_blank_clipped_or_oversized_crops(self):
        box = [0,0,101,18]
        paper = Image.new("L",(101,18),255)
        self.assertIsNone(crops.small_print(paper,box))
        paper.paste(0,(30,4,35,13))
        self.assertIsNone(crops.small_print(paper,box))  # use ordinary high contrast path
        paper.paste(185,(31,13,34,14))
        self.assertIsNotNone(crops.small_print(paper,box))
        for region in [(1,6,4,9),(98,6,101,9),(24,1,31,8),(25,10,32,18)]:
            clipped = paper.copy()
            clipped.paste(20,region)
            self.assertIsNone(crops.small_print(clipped,box))
        for box in ([0,0,101,34],[0,0,650,18],[0,0,101,9]):
            self.assertIsNone(crops.small_print(paper,box))

    def test_short_retry_requires_numeric_peers_and_no_conflicting_digit_or_unit(self):
        rows = [["Service","Prior","Current"],["A","35","9"],["B","51","4"],
                ["C","48","10"],["D","","13"]]
        def retry(a,b,tight,conf=19,score=94):
            rows[4][1]=a
            return verify.short_retry(rows,4,1,b,conf,tight,score)
        self.assertTrue(retry("","us","7"))
        self.assertTrue(retry("（Il）","(1!)","(11)"))
        for a,b,tight in [("","USD","7"),("","-","7"),("","s","0"),
                          ("","", "1"),("","5","7"),("","us","(7)"),
                          ("(D)","(l)","(1)"),("(ll)","(l!)","(10)"),
                          ("(ll)","(2!)","(11)"),("(ll)","(I)","(11)"),
                          ("(ll)","(l!)","11"),("ll","(I!)","(11)")]:
            self.assertFalse(retry(a,b,tight))
        self.assertFalse(retry("","foo","7",60))
        self.assertFalse(retry("","foo","7",score=89))
        rows[4][2] = ""
        self.assertFalse(retry("","us","7"))
        rows[4][2], rows[1][1] = "13",""
        self.assertFalse(retry("","us","7"))

    def test_blank_retry_needs_independent_crop_confirmation_and_keeps_evidence(self):
        image = Image.new("L",(80,24),255)
        image.paste(30,(40,6,44,18))
        for evidence,accepted in [({},False),({"4:1":"8"},False),({"4:1":"7"},True)]:
            rows = [["Service","Prior","Current"],["A","35","9"],["B","51","4"],
                    ["C","48","10"],["D","","13"]]
            table = {"cells":rows,"boxes":[[None]*3 for _ in rows]}
            table["boxes"][4][1] = [0,0,80,24]
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"recognize",side_effect=[("us",16),("7",95)]),
                  patch.object(reader,"check_crops",return_value=evidence)):
                result = reader.scan_one(image,table,time.monotonic()+5,[20000,20000,0,0])
            self.assertEqual(rows[4][1],"")
            item=result["decisions"]["4:1"]
            self.assertTrue(item["uncertain"])
            self.assertEqual(result["checks"][4][1],"7" if accepted else "us")
            if accepted:
                self.assertEqual(item["previousCheck"],"us")
                self.assertEqual(item["value"],"7")
            else:
                self.assertNotEqual(item["value"],"7")

    def test_outer_margin_cannot_lose_or_overlook_a_redaction(self):
        for left,right,original in [(76,96,True),(88,102,False)]:
            image = Image.new("L",(120,30),255)
            image.paste(0,(left,8,right,20))
            if original:
                image.paste(0,(96,13,102,15))  # thin mark touches the bar
            box = [0,0,96,30]
            wide = crops.right_margin(image,box)
            self.assertEqual(reader.fast_layout.redacted(image,box),original)
            self.assertEqual(reader.fast_layout.redacted(image,wide),not original)
            table = {"cells":[["Name","Total"],["East","1,234"]],
                     "boxes":[[None,None],[None,box]]}
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"recognize") as read):
                result = reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
            read.assert_not_called()
            self.assertEqual(result["redacted"],["1:1"])
            self.assertEqual(table["cells"][1][1],"")
            self.assertEqual(result["checks"][1][1],"")
            self.assertEqual(result["snippets"],{})

    def test_accounting_realignment_cannot_hide_a_mask_at_either_width(self):
        aligned = [[0,0,72,26],[72,0,180,26]]
        for left,masked in [(69,1),(84,2)]:
            image = Image.new("L",(180,26),255)
            image.paste(0,(left,7,left+14,17))
            table = {"cells":[["Item","2024","2023"],["A","$ 8,825 $","5,670"]],
                     "boxes":[[None,None,None],[None,[0,0,90,26],[90,0,180,26]]]}
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"accounting_edges",return_value=aligned) as adjust,
                  patch.object(crops,"recognize",return_value=(table["cells"][1][3-masked],95)) as read):
                result = reader.scan_one(image,table,time.monotonic()+2,[90000,90000,0,0])
            self.assertEqual(adjust.called,masked == 2)
            self.assertEqual(read.call_count,1)
            self.assertEqual(result["redacted"],[f"1:{masked}"])
            self.assertEqual((table["cells"][1][masked],result["checks"][1][masked]),("",""))
            self.assertFalse(result["snippets"])

    def test_outer_margin_requires_clipped_ink_and_a_clear_gap(self):
        box = [0,0,96,30]
        image = Image.new("L",(120,30),255)
        image.paste(0,(100,8,103,24))  # detached mark
        self.assertEqual(crops.right_margin(image,box),box)
        image.paste(0,(92,8,98,24))  # last digit crosses the boundary
        self.assertEqual(crops.right_margin(image,box),[0,0,106,30])
        image.paste(0,(94,8,116,24))
        self.assertEqual(crops.right_margin(image,box),box)
        self.assertEqual(crops.right_margin(image,[0,0,120,30]),[0,0,120,30])

    def test_last_currency_digit_gets_room_before_the_standard_trim(self):
        image = Image.new("L",(120,30),255)
        image.paste(35,(90,7,96,22))
        box = [0,0,96,30]
        self.assertEqual(crops.right_margin(image,box),[0,0,99,30])
        for value,edge in [("€163,10",99),("Item 23",96),("£23.40",99),("3,120",99)]:
            table={"cells":[["Name","Price"],["A",value]],"boxes":[[None,None],[None,box]]}
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"recognize",return_value=(value,95))):
                reader.scan_one(image,table,time.monotonic()+2,[0,0,0,0])
            self.assertEqual(table["boxes"][1][1][2],edge)

    def test_currency_minus_needs_a_stroke_and_two_matching_reads(self):
        for stroke,second,retry,score,accept in [
                (True,"-€74,91","-€74,91",93,True),(False,"-€74,91","-€74,91",93,False),
                (True,"-€74,91","-€74,91",75,False),(True,"-€74,91","€74,91",93,False),
                (True,"-€74,92","-€74,92",93,False)]:
            image = Image.new("L",(120,30),255)
            for x in range(20,85,10):
                image.paste(35,(x,7,x+4,23))
            if stroke:
                image.paste(35,(12,15,19,17))
            table={"cells":[["Name","Price"],["A","€74,91"]],
                   "boxes":[[None,None],[None,[0,0,120,30]]]}
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"recognize",side_effect=[(second,72),(retry,score)])):
                result=reader.scan_one(image,table,time.monotonic()+2,[0,0,0,0])
            item=result["decisions"]["1:1"]
            self.assertEqual(item.get("signRetry",False),accept)
            self.assertEqual(item["value"],second if accept else "€74,91")
            self.assertTrue(item["uncertain"])

    def test_medium_grouped_amounts_size_by_ink_without_muting_conflicts(self):
        image = Image.new("L",(160,32),255)
        for x in range(26,134,12):
            image.paste(0,(x,7,x+4,24))
        for recovered in (False,True):
            table = {"cells":[["Name","Revenue"],["East","(1,234)"]],"recovered":recovered,
                     "boxes":[[None,None],[None,[0,0,160,32]]]}
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"recognize",side_effect=[("1,234",95),("(1,234)",96)]) as read):
                result = reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
            self.assertEqual(read.call_args_list[0].args[1].height,61)
            self.assertEqual(result["checks"][1][1],"1,234")
            self.assertTrue(result["decisions"]["1:1"]["uncertain"])

    def test_gray_paper_retry_requires_an_exact_independent_confirmation(self):
        for shade,second,retry,probe,confidence,accepted in [
            (173,"","","(41.6)",92,True),
            (173,"","","(41.6)",79,False),
            (173,"","","41.6",95,False),
            (173,"","","(41.8)",97,False),
            (173,"","(41.8)","(41.6)",93,False),
            (173,"41.6","","(41.6)",98,False),
            (255,"","","(41.6)",98,False),
        ]:
            with self.subTest(shade=shade,second=second,retry=retry,probe=probe,confidence=confidence):
                image = Image.new("L",(160,32),shade)
                for x in range(30,132,10):
                    image.paste(0,(x,7,x+3,24))
                table = {"cells":[["Name","Loss"],["East","(41.6)"]],
                         "boxes":[[None,None],[None,[0,0,160,32]]]}
                with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                      patch.object(crops,"recognize",side_effect=[(second,90),(retry,85),
                                   (probe,confidence),(probe,confidence)]) as read):
                    result = reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
                self.assertEqual(result["checks"][1][1],probe if accepted else second)
                self.assertEqual("1:1" in result["decisions"],not accepted)
                if second or retry or shade==255:
                    self.assertEqual(read.call_count,2)

    def test_paper_noise_cannot_be_a_unit_or_a_conflicting_figure(self):
        self.assertTrue(verify.paper_noise("rH oo Te",18))
        for text in ["10.2","HND 2","HND -","USD eee","A €","VAT 4%","S",""]:
            self.assertFalse(verify.paper_noise(text,10))
        self.assertFalse(verify.paper_noise("rH oo Te",65))

    def test_gray_paper_borderline_retry_cannot_switch_digits_or_sign(self):
        for final,accepted in [("(24.2)",True),("24.2",False),("(24.3)",False)]:
            image=Image.new("L",(160,32),172)
            table={"cells":[["Name","Loss"],["East","(24.2)"]],"boxes":[[None,None],[None,[0,0,160,32]]]}
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"recognize",side_effect=[("rH oo Te",18),("",0),
                               ("(24.2)",73),(final,92)]) as read):
                result=reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
            self.assertEqual(read.call_count,4)
            self.assertEqual(result["checks"][1][1],"(24.2)" if accepted else "rH oo Te")
            self.assertEqual("1:1" in result["decisions"],not accepted)

    def test_independent_check_keeps_large_unsigned_digits_near_native_size(self):
        for token,height,native in [("56",24,True), ("5,500",30,True), ("56",12,False),
                                    ("(5,500)",30,False), ("5,50",30,False), ("056",24,False),
                                    ("56%",24,False), ("$56",24,False), ("-56",24,False)]:
            with self.subTest(token=token,height=height):
                image = Image.new("L",(160,64),255)
                for x in range(26,134,12):
                    image.paste(0,(x,12,x+4,12+height))
                table = {"cells":[["Item","2024"],["Metric",token]],
                         "boxes":[[None,None],[None,[0,0,160,64]]]}
                with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                      patch.object(crops,"recognize",return_value=(token,94)) as read):
                    result = reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
                self.assertEqual(read.call_count,1)
                self.assertEqual(read.call_args.args[1].height <= 48,native)
                self.assertEqual(result["checks"][1][1],token)
                self.assertFalse(result["decisions"])

    def test_headings_tight_rows_and_recovered_layouts_keep_the_original_crop(self):
        for row,height,recovered in [(0,64,False), (1,32,False), (1,64,True)]:
            image = Image.new("L",(160,64),255)
            for x in range(26,134,12):
                image.paste(0,(x,4,x+4,28))
            table = {"cells":[["Period","2024"],["Units","237"]],"recovered":recovered,
                     "boxes":[[None,None],[None,None]]}
            table["boxes"][row][1]=[0,0,160,height]
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"recognize",return_value=(table["cells"][row][1],90)) as read):
                reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
            self.assertGreater(read.call_args.args[1].height,48)

    def test_a_different_native_digit_still_gets_an_enlarged_retry_and_a_warning(self):
        image = Image.new("L",(160,64),255)
        for x in range(26,134,12):
            image.paste(0,(x,12,x+4,42))
        table = {"cells":[["Item","Units"],["Metric","56"]],
                 "boxes":[[None,None],[None,[0,0,160,64]]]}
        with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
              patch.object(crops,"recognize",side_effect=[("96",92),("56",94)]) as read):
            result = reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
        self.assertEqual(read.call_count,2)
        self.assertLessEqual(read.call_args_list[0].args[1].height,48)
        self.assertGreater(read.call_args_list[1].args[1].height,48)
        self.assertEqual(result["checks"][1][1],"96")
        self.assertTrue(result["decisions"]["1:1"]["uncertain"])

    def test_one_failed_crop_does_not_discard_the_other(self):
        image = Image.new("L",(160,64),255)
        for pair in [("4,570",None),(None,"4,570")]:
            table = {"cells":[["Metric",""]],"boxes":[[None,[0,0,160,64]]],
                     "fallback":True,"recovered":True}
            with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                  patch.object(crops,"recognize",side_effect=[(text,80) for text in pair])):
                result = reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
            self.assertEqual(table["cells"][0][1],"4,570")
            self.assertIsNone(result["checks"][0][1])

    def test_only_large_grouped_digits_get_a_native_size_fallback_view(self):
        # The two fallback crops share one recognizer. Avoid repeating
        # the same excessive enlargement on large unsigned integers.
        for token,height,native in [("8,270",30,True), ("8,270",11,False),
                                    ("8,2%",30,False), ("(8,270)",30,False),
                                    ("$8,270",30,False), ("8,27",30,False)]:
            with self.subTest(token=token,height=height):
                image = Image.new("L",(160,64),255)
                for x in range(26,134,12):
                    image.paste(0,(x,12,x+4,12+height))
                table = {"cells":[["Metric",""]],"boxes":[[None,[0,0,160,64]]],
                         "fallback":True,"recovered":True}
                primary = "8,210" if native else token
                with (patch.object(crops.tesserocr,"PyTessBaseAPI"),
                      patch.object(crops,"recognize",side_effect=[(token,80),(primary,96)]) as read):
                    result = reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
                self.assertEqual(read.call_count,2)
                self.assertEqual(read.call_args_list[1].args[1].height <= 48,native)
                self.assertEqual(table["cells"][0][1],primary)
                self.assertEqual(result["checks"][0][1],token)
                if native:
                    self.assertTrue(result["decisions"]["0:1"]["uncertain"])

    def run_case(self,tables,results,pp="19,562,012",tess="19,562,012",conf=90,seconds=8,available=True):
        def fake_confirm(jobs,deadline):
            return {key:pp for key in jobs} if pp else {}
        with patch.object(verify.third_reader,"available",return_value=available),\
             patch.object(verify.third_reader,"confirm",side_effect=fake_confirm) as model,\
             patch.object(crops.tesserocr,"PyTessBaseAPI") as api,\
             patch.object(crops,"recognize",return_value=(tess,conf)) as read:
            verify.corroborate(tables,results,time.monotonic()+seconds)
            return model,api,read
    def test_statement_dispute_keeps_warning_and_requires_two_confirmations(self):
        for protected, masked, confidence in [(False,False,90),(True,False,97),(False,True,97),(False,False,89)]:
            tables,results=sample()
            tables[0].update(fallback=False, recovered=True, _statement=True)
            result=results[0]
            if masked:
                result["redacted"]=["0:0"]
            item=result["decisions"]["1:1"]
            item.update(value="19,562,012",cropConfirmed=True)
            with patch.object(verify,"_equation_cells",return_value={(1,1)} if protected else set()):
                self.run_case(tables,results,pp="18,562,012",tess="18,562,012",conf=confidence)
            switched=not protected and not masked and confidence>=90
            self.assertEqual(item["value"],"18,562,012" if switched else "19,562,012")
            self.assertTrue(item["uncertain"] and item["contested"])
            self.assertEqual(bool(item.get("targetedRetry")),switched)
            self.assertEqual(bool(item.get("cropConfirmed")),not switched)

    def test_both_confirm_only_existing_alternative_keep_review(self):
        for reverse in (True,False):
            t,r=sample()
            item=r[0]["decisions"]["1:1"]
            a,b=t[0]["cells"][1][1],r[0]["checks"][1][1]
            if reverse:item["value"]=b
            target=a if reverse else b
            _,_,read=self.run_case(t,r,pp=target,tess=target)
            self.assertEqual(item["value"],target)
            self.assertTrue(item["uncertain"] and item["fallbackDigitRetry"])
            self.assertNotIn("cropConfirmed",item)
            self.assertNotIn("corroborated",item)
            self.assertEqual(item["passes"],4)
            self.assertEqual((t[0]["cells"][1][1],r[0]["checks"][1][1]),(a,b))
            self.assertEqual(read.call_args.args[1].size,(528,108))
    def test_two_exact_confirmations_required(self):
        for opts in [dict(pp=None),dict(available=False),dict(seconds=.45),dict(pp="19.562,012"),
                     dict(pp="99,562,012",tess="99,562,012"),dict(conf=89),dict(tess="18,562,012"),dict(tess="")]:
            t,r=sample()
            self.run_case(t,r,**opts)
            item=r[0]["decisions"]["1:1"]
            self.assertTrue(item["uncertain"])
            self.assertEqual(item["value"],t[0]["cells"][1][1])
            self.assertNotIn("fallbackDigitRetry",item)
    def test_no_ambiguous_or_protected_cases(self):
        for a in ("18,462,012","(18,562,012)","$18,562,012","18,562.012","18,562,012%","08,562,012","18562012"):
            t,r=sample(a)
            model,api,_=self.run_case(t,r)
            api.assert_not_called()
            self.assertFalse(model.call_args.args[0])
        for blocked in ("missing","redacted","certain","retry","arithmetic"):
            rows=[["Area","Year"],["East","18,562,012"],["West","2,010"],["Total","18,564,022"]]
            t,r=sample(rows=rows if blocked=="arithmetic" else None)
            if blocked=="missing": r[0]["snippets"].clear()
            if blocked=="redacted": r[0]["redacted"].append("1:1")
            if blocked=="certain": r[0]["decisions"]["1:1"]["uncertain"]=False
            if blocked=="retry": r[0]["decisions"]["1:1"]["separatorRetry"]=True
            model,api,_=self.run_case(t,r)
            api.assert_not_called()
            self.assertFalse(model.call_args.args[0])
    def test_preserve_normal_policy_and_limit_fallback(self):
        t,r=map(list,zip(*[(s[0][0],s[1][0]) for s in [sample() for _ in range(9)]]))
        t[-1]["fallback"]=False
        model,api,read=self.run_case(t,r)
        self.assertEqual(model.call_count,1)
        self.assertEqual(len(model.call_args.args[0]),5)
        self.assertEqual(read.call_count,4)
        self.assertEqual(r[-1]["decisions"]["1:1"]["value"],"18,562,012")
        self.assertTrue(r[-1]["decisions"]["1:1"]["contested"])
    def test_exhausted_deadline_skips_retry(self):
        t,r=sample()
        with patch.object(crops.tesserocr,"PyTessBaseAPI") as api:
            verify.retry_fallback(r,{(0,"1:1"):"19,562,012"},time.monotonic()+.01)
            api.assert_not_called()

if __name__=="__main__":unittest.main()
