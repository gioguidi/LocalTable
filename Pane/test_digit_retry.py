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
