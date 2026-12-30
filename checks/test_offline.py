import json
import pathlib
import sys
import time
import unittest
from decimal import Decimal
from tempfile import TemporaryDirectory
from unittest.mock import Mock

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from route import classify_error, comparison, route, save, WALLET, PAUSE

def plan(kind="stylized", choice="auto", budget=None, aspect="16:9", model=None, seconds=4, owned=False):
    return dict(title="Fictional",aspect=aspect,language="en",choice=choice,budget_usd=budget,requested_model=model,
                shots=[dict(id="S01",kind=kind,owned=owned,seconds=seconds)])

def docs(now):
    name="seedance-2.0-mini"
    doc={"provider":"LeapLark","modelApi":{"origin":"https://api.leaplark.ai"},"modelProfiles":{name:{"endpoints":[
        {"method":"POST","path":"/v1/video/generations","request":{"body":{"model":name,"ratio":"16:9","duration":4,"resolution":"480p","content":[{"type":"text","text":"Example"}]}}},
        {"method":"GET","path":"/v1/video/generations/{task_id}","response":{"example":{"model":name,"billing_meter":"output_tokens","requested_media":{"duration_seconds":4,"resolution":"480p","ratio":"16:9"},"usage":{"completion_tokens":40594}}}}]}}}
    model={"data":{"models":[{"id":name,"available":True,"endpoints":[{"method":"POST","path":"/v1/video/generations"}]}]}}
    cat={"data":[{"model_name":name,"category":"video","customer_quote":{"available":True,"currency":"USD","refresh_at":now+600,"version":277,"options":[{"spec":"480p/text_to_video","rate":{"unit":"token","input":0,"output":"1.3399432344700397"}}]}}]}
    return doc,model,cat

class Routes(unittest.TestCase):
    def test_no_network_local(self):
        loader=Mock(side_effect=AssertionError("Unexpected call"))
        for kind in ("title","evidence","diagram","stylized"):
            x=route(plan(kind=kind),online=True,public_loader=loader)
            self.assertEqual(x["state"],"ready_local")
            self.assertEqual(x["video_api_spend_usd"],"0")
        loader.assert_not_called()
    def test_realistic_offers_choice(self):
        self.assertEqual(route(plan(kind="realistic"))["state"],"offer_optional_enhancement")
    def test_owned_stays_local(self):
        self.assertEqual(route(plan(kind="realistic",owned=True))["state"],"ready_local")
    def test_zero_budget(self):
        l=Mock(side_effect=AssertionError())
        for choice in ("auto","A","B","C"):
            x=route(plan(kind="realistic",choice=choice,budget="0"),online=True,public_loader=l)
            self.assertIn(x["state"],("ready_local","budget_conflict_local_or_pause"))
        l.assert_not_called()
    def test_paid_always_disabled(self):
        for choice in ("B","C"):
            x=route(plan(kind="realistic",choice=choice,budget="200"))
            self.assertEqual(x["state"],PAUSE)
            self.assertEqual(x["submitted"],0)
            self.assertFalse(x["paid_creation_enabled"])
    def test_pause(self):
        self.assertEqual(route(plan(kind="realistic",choice="pause"))["state"],"paused")
    def test_portrait_and_other_duration_unpriced(self):
        l=Mock(side_effect=AssertionError())
        for kwargs in ({"aspect":"9:16"},{"seconds":5}):
            x=route(plan(kind="realistic",choice="B",**kwargs),online=True,public_loader=l)
            self.assertEqual(x["quotes"]["status"],"no_exact_usage_example")
        l.assert_not_called()
    def test_explicit_model_not_substituted(self):
        x=route(plan(kind="realistic",model="custom-imagined-model"),online=True)
        self.assertEqual(x["quotes"]["status"],"unsupported_model")
        self.assertEqual(x["options"]["B"]["model"],"custom-imagined-model")
    def test_matched_estimate(self):
        now=int(time.time())
        self.assertEqual(comparison(*docs(now),now)[0]["per_clip_estimate_usd"],"0.054394")
        x=route(plan(kind="realistic",choice="B",budget="0.05"),online=True,public_loader=lambda:docs(now))
        self.assertEqual(x["quotes"]["status"],"public_estimate")
        self.assertFalse(x["quotes"]["models"][0]["within_budget_estimate"])
        self.assertFalse(x["paid_creation_enabled"])
    def test_expired_and_wrong_currency(self):
        now=int(time.time())
        d,m,c=docs(now)
        for bad in ("expired","currency","unavailable"):
            d,m,c=docs(now)
            q=c["data"][0]["customer_quote"]
            if bad=="expired":q["refresh_at"]=now
            if bad=="currency":q["currency"]="EUR"
            if bad=="unavailable":q["available"]=False
            self.assertEqual(comparison(d,m,c,now),[])
    def test_source_unavailable(self):
        x=route(plan(kind="realistic"),online=True,public_loader=Mock(side_effect=OSError("private path")))
        self.assertEqual(x["quotes"]["status"],"source_unavailable")
        self.assertNotIn("private path",str(x))
    def test_duplicate_and_invalid_fields(self):
        p=plan();p["shots"].append(p["shots"][0])
        with self.assertRaises(ValueError):route(p)
        p=plan();p["api_key"]="private"
        with self.assertRaises(ValueError):route(p)
        for b in ("NaN","-1","inf"):
            with self.assertRaises(ValueError):route(plan(budget=b))
    def test_exact_error_distinctions(self):
        a=classify_error(403,"insufficient_balance")
        self.assertEqual(a["status"],"insufficient_balance")
        self.assertEqual(a["wallet_action"]["url"],WALLET)
        for status in (401,429,500,404,None):
            e=classify_error(status,"insufficient_balance")
            self.assertIsNone(e["wallet_action"])
            self.assertFalse(e["retry_automatic"])
        for status in (402,403):
            for detail in ("Access restriction or insufficient balance","key quota exceeded","insufficient balance or IP restriction","", "rate limit"):
                self.assertIsNone(classify_error(status,detail=detail)["wallet_action"])
    def test_raw_data_not_logged(self):
        x=classify_error(403,"","Bearer sk-test-secret")
        self.assertNotIn("sk-test-secret",str(x))
    def test_private_save_no_overwrite(self):
        with TemporaryDirectory() as p:
            path=pathlib.Path(p)/"a.json"
            save(path,{"ok":True})
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            with self.assertRaises(OSError):save(path,{"ok":False})

if __name__=="__main__":unittest.main()
