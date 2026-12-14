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
import second_reader as reader
from PIL import Image


def sample(a="18,562,012",b="19,562,012",rows=None):
    grid=rows or [["Year","2024"],["Net profit",a]]
    checks=copy.deepcopy(grid)
    checks[1][1]=b
    text="data:image/png;base64,"+reader.encode(Image.new("L",(122,17),225))
    return [{"cells":grid,"fallback":True}],[{"checks":checks,"decisions":{"1:1":{"uncertain":True,"reason":"Original","value":a,"passes":2}},
        "snippets":{"1:1":text},"redacted":[]}]

class DigitRetryTests(unittest.TestCase):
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
                with (patch.object(reader.tesserocr,"PyTessBaseAPI"),
                      patch.object(reader,"recognize",return_value=(token,94)) as read):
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
            with (patch.object(reader.tesserocr,"PyTessBaseAPI"),
                  patch.object(reader,"recognize",return_value=(table["cells"][row][1],90)) as read):
                reader.scan_one(image,table,time.monotonic()+5,[0,0,0,0])
            self.assertGreater(read.call_args.args[1].height,48)

    def test_a_different_native_digit_still_gets_an_enlarged_retry_and_a_warning(self):
        image = Image.new("L",(160,64),255)
        for x in range(26,134,12):
            image.paste(0,(x,12,x+4,42))
        table = {"cells":[["Item","Units"],["Metric","56"]],
                 "boxes":[[None,None],[None,[0,0,160,64]]]}
        with (patch.object(reader.tesserocr,"PyTessBaseAPI"),
              patch.object(reader,"recognize",side_effect=[("96",92),("56",94)]) as read):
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
            with (patch.object(reader.tesserocr,"PyTessBaseAPI"),
                  patch.object(reader,"recognize",side_effect=[(text,80) for text in pair])):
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
                with (patch.object(reader.tesserocr,"PyTessBaseAPI"),
                      patch.object(reader,"recognize",side_effect=[(token,80),(primary,96)]) as read):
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
        with patch.object(reader.third_reader,"available",return_value=available),\
             patch.object(reader.third_reader,"confirm",side_effect=fake_confirm) as model,\
             patch.object(reader.tesserocr,"PyTessBaseAPI") as api,\
             patch.object(reader,"recognize",return_value=(tess,conf)) as read:
            reader.corroborate(tables,results,time.monotonic()+seconds)
            return model,api,read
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
        with patch.object(reader.tesserocr,"PyTessBaseAPI") as api:
            reader.retry_fallback(r,{(0,"1:1"):"19,562,012"},time.monotonic()+.01)
            api.assert_not_called()

if __name__=="__main__":unittest.main()
