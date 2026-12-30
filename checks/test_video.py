import json, pathlib, sys, tempfile, unittest
from unittest.mock import Mock
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from video import submit,status,download,Failure,body_bytes
from route import classify_error,WALLET

class TestVideo(unittest.TestCase):
    def setup_req(self,p):
        r=pathlib.Path(p)/"shot.json"
        r.write_text(json.dumps({"model":"seedance-2.0-mini","content":[{"type":"text","text":"A faceless mannequin walking down a stone corridor."}],"duration":4,"ratio":"9:16","resolution":"480p"}))
        return r,pathlib.Path(p)/"receipt.json"
    def test_no_key(self):
        with tempfile.TemporaryDirectory() as p:
            r,s=self.setup_req(p);c=Mock()
            self.assertEqual(submit(r,s,approved=True,call=c)["status"],"missing_video_key")
            c.assert_not_called()
    def test_no_approval(self):
        with tempfile.TemporaryDirectory() as p:
            r,s=self.setup_req(p);c=Mock()
            self.assertEqual(submit(r,s,key="dummy",call=c)["status"],"approval_required")
            c.assert_not_called()
    def test_submit_poll_download_once(self):
        with tempfile.TemporaryDirectory() as p:
            r,s=self.setup_req(p);c=Mock(return_value={"id":"test_job_01","status":"queued"})
            self.assertEqual(submit(r,s,approved=True,key="dummy",call=c)["status"],"accepted")
            self.assertEqual(submit(r,s,approved=True,key="dummy",call=c)["status"],"existing_task")
            self.assertEqual(c.call_count,1)
            c.return_value={"id":"test_job_01","status":"in_progress"}
            self.assertEqual(status(s,"dummy",c)["status"],"in_progress")
            c.return_value={"id":"test_job_01","status":"completed","usage":{"completion_tokens":40594}}
            self.assertEqual(status(s,"dummy",c)["completion_tokens"],40594)
            c.return_value=b"\x00\x00\x00\x18ftypmp42"+b"mock-bytes"
            out=pathlib.Path(p)/"shot.mp4"
            self.assertEqual(download(s,out,"dummy",c)["status"],"downloaded")
            self.assertTrue(out.exists())
            self.assertNotIn("dummy",s.read_text())
    def test_balance_retry_keeps_request_and_new_attempt(self):
        with tempfile.TemporaryDirectory() as p:
            r,s=self.setup_req(p);c=Mock(side_effect=Failure(403,{"code":"insufficient_balance"}))
            x=submit(r,s,approved=True,key="dummy",call=c)
            self.assertEqual(x["wallet_action"]["url"],WALLET)
            self.assertEqual(x["status"],"insufficient_balance")
            prior=json.loads(s.read_text())["idempotency_key"]
            self.assertEqual(submit(r,s,approved=True,key="dummy",call=c)["status"],"review_existing_receipt")
            c.side_effect=None;c.return_value={"id":"test_topup_job"}
            self.assertEqual(submit(r,s,approved=True,resume=True,key="dummy",call=c)["status"],"accepted")
            self.assertNotEqual(json.loads(s.read_text())["idempotency_key"],prior)
            self.assertEqual(c.call_count,2)
    def test_timeout_same_idempotency(self):
        with tempfile.TemporaryDirectory() as p:
            r,s=self.setup_req(p);c=Mock(side_effect=Failure(0))
            self.assertEqual(submit(r,s,approved=True,key="dummy",call=c)["status"],"service_or_network")
            old=json.loads(s.read_text())["idempotency_key"]
            c.side_effect=None;c.return_value={"id":"test_recovered"}
            self.assertEqual(submit(r,s,approved=True,resume=True,key="dummy",call=c)["status"],"accepted")
            self.assertEqual(json.loads(s.read_text())["idempotency_key"],old)
    def test_mismatched_request(self):
        with tempfile.TemporaryDirectory() as p:
            r,s=self.setup_req(p);c=Mock(side_effect=Failure(0))
            submit(r,s,approved=True,key="dummy",call=c)
            x=json.loads(r.read_text());x["duration"]=5;r.write_text(json.dumps(x))
            with self.assertRaises(ValueError):submit(r,s,approved=True,resume=True,key="dummy",call=c)
            self.assertEqual(c.call_count,1)
    def test_error_classes(self):
        for a,b in [(401,"invalid_key"),(429,"rate_limited"),(403,"payment_or_access_unresolved"),(500,"service_or_network"),(400,"invalid_request_or_resource")]:
            x=classify_error(a);self.assertEqual(x["status"],b);self.assertIsNone(x["wallet_action"])
    def test_ambiguous_balance_and_key_quota(self):
        for detail in ("Access restriction or insufficient balance","key quota exceeded","insufficient balance or IP restriction",""):
            self.assertIsNone(classify_error(403,detail=detail)["wallet_action"])
    def test_redacted_error(self):
        self.assertNotIn("secret-test",str(classify_error(403,detail="Bearer secret-test")))
    def test_bad_shape(self):
        with tempfile.TemporaryDirectory() as p:
            r,s=self.setup_req(p);obj=json.loads(r.read_text());obj["ratio"]="not-a-ratio";r.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):body_bytes(r)
    def test_no_automatic_approval_after_balance(self):
        with tempfile.TemporaryDirectory() as p:
            r,s=self.setup_req(p);c=Mock(side_effect=Failure(403,{"code":"insufficient_balance"}))
            submit(r,s,approved=True,key="dummy",call=c)
            self.assertEqual(submit(r,s,resume=True,key="dummy",call=c)["status"],"approval_required")
            self.assertEqual(c.call_count,1)
if __name__=="__main__":unittest.main()
