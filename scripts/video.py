#!/usr/bin/env python3
"""Submit one authorized LeapLark Seedance shot; preserve job state and resume explicitly."""
import argparse, hashlib, json, os, re, ssl, time, urllib.request, urllib.error, uuid
from pathlib import Path
from route import classify_error, DenyRedirect, MODELS, save

ORIGIN="https://api.leaplark.ai"
TASK=re.compile(r"[A-Za-z0-9_-]{1,180}\Z")
class Failure(Exception):
    def __init__(self, status, detail=None): self.status=status; self.detail=detail or {}
def request(method,path,key,body=None,idem=None,download=False):
    # No redirects, no key in URL, no credential forwarding to artifact hosts.
    if not path.startswith("/v1/") or "?" in path or "#" in path:
        raise ValueError("Invalid API path.")
    h={"Authorization":"Bearer "+key,"Accept":"video/mp4" if download else "application/json"}
    if body is not None: h["Content-Type"]="application/json"
    if idem: h["Idempotency-Key"]=idem
    op=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()),DenyRedirect())
    try:
        with op.open(urllib.request.Request(ORIGIN+path,data=body,headers=h,method=method),timeout=60) as r:
            raw=r.read((200*1024*1024 if download else 2*1024*1024)+1)
            if download:
                if len(raw)>200*1024*1024 or len(raw)<12 or raw[4:8]!=b"ftyp":
                    raise Failure(0,{"code":"invalid_artifact"})
                return raw
            if len(raw)>2*1024*1024: raise Failure(0)
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        try:
            d=json.loads(e.read(20000)); d=d.get("error",d)
            if not isinstance(d,dict): d={}
        except Exception: d={}
        raise Failure(e.code,d) from None
    except (OSError,ValueError) as e:
        raise Failure(0) from None

def body_bytes(path):
    if path.stat().st_size>2*1024*1024: raise ValueError("Request too large.")
    obj=json.loads(path.read_text())
    if not isinstance(obj,dict) or obj.get("model") not in MODELS: raise ValueError("Use a supported exact Seedance model.")
    if obj.get("ratio") not in ("9:16","16:9") or type(obj.get("duration")) is not int or not 4<=obj["duration"]<=15 or obj.get("resolution") not in ("480p","720p"):
        raise ValueError("Choose documented ratio, seconds and resolution.")
    if set(obj)-{"model","content","duration","resolution","ratio","generate_audio"}: raise ValueError("Unexpected request field; use the documented host integration for advanced requests.")
    if "generate_audio" in obj and type(obj["generate_audio"]) is not bool: raise ValueError("Invalid audio setting.")
    c=obj.get("content")
    # The bundled portable helper supports text-to-video. Use the host's official
    # LeapLark tool for approved reference-media jobs; do not silently substitute.
    if not isinstance(c,list) or len(c)!=1 or not isinstance(c[0],dict) or set(c[0])!={"type","text"} or c[0]["type"]!="text" or type(c[0]["text"]) is not str or not c[0]["text"].strip():
        raise ValueError("Provide one text prompt; reference-media jobs use the documented LeapLark host tool.")
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()

def write_state(path,state):
    # Atomic update inside owner-private project; no raw provider response or URLs.
    tmp=path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    save(tmp,state)
    os.replace(tmp,path)

def submit(src, state_path, *, approved=False, resume=False, key="", call=request):
    if not approved: return {"status":"approval_required","message":"Confirm exact shot/model/spec and estimated cost first."}
    if not key: return {"status":"missing_video_key","message":"Connect LeapLark using the Agent's secure connection or LEAPLARK_API_KEY. Do not paste a key into chat."}
    b=body_bytes(src); digest=hashlib.sha256(b).hexdigest()
    if state_path.exists():
        s=json.loads(state_path.read_text())
        if s["request_sha256"]!=digest: raise ValueError("Changed request; use a new receipt and approval.")
        if s.get("task_id"): return {"status":"existing_task","task_id":s["task_id"]}
        if not resume: return {"status":"review_existing_receipt","message":"Use explicit resume only after checking this receipt."}
        if s["state"]!="insufficient_balance":
            # Unknown outcome must retain idempotency key. No fresh order.
            if s["state"] not in ("submitting","service_or_network"): return {"status":"inspect_rejected_receipt"}
        else:
            # Explicit provider rejection with no accepted task; a new attempt
            # after the user's top-up and confirmation needs a new idempotency key.
            s["idempotency_key"]=uuid.uuid4().hex
    else:
        if resume: raise ValueError("No existing receipt.")
        s={"request_sha256":digest,"model":json.loads(b)["model"],"idempotency_key":uuid.uuid4().hex}
        save(state_path,{**s,"state":"submitting"})
    s["state"]="submitting";write_state(state_path,s)
    try:
        d=call("POST","/v1/video/generations",key,b,s["idempotency_key"])
    except Failure as f:
        info=classify_error(f.status,str(f.detail.get("code","")),str(f.detail.get("message","")))
        s["state"]=info["status"];write_state(state_path,s);return info
    task=d.get("id") if isinstance(d,dict) else None
    if not isinstance(task,str) or not TASK.fullmatch(task):
        s["state"]="service_or_network";write_state(state_path,s)
        return {"status":"service_or_network","message":"No valid task ID; preserve receipt and resolve before retry."}
    s["task_id"]=task;s["state"]="accepted";write_state(state_path,s)
    return {"status":"accepted","task_id":task}

def status(state_path, key, call=request):
    if not key: return {"status":"missing_video_key"}
    s=json.loads(state_path.read_text());t=s.get("task_id")
    if not isinstance(t,str) or not TASK.fullmatch(t): return {"status":"no_confirmed_task_id"}
    try: d=call("GET","/v1/video/generations/"+t,key)
    except Failure as f: return classify_error(f.status,str(f.detail.get("code","")),str(f.detail.get("message","")))
    if not isinstance(d,dict) or d.get("id")!=t: return {"status":"unresolved_task"}
    state=d.get("status")
    if state not in ("queued","in_progress","completed","failed"): state="unknown"
    if d.get("usage_status")=="pending" and state=="completed":state="in_progress"
    s["state"]=state;write_state(state_path,s)
    result={"status":state,"task_id":t}
    if state=="failed":
        err=d.get("error") if isinstance(d.get("error"),dict) else {}
        result["message"]="Generation failed; inspect the provider's redacted error and refund status before authorizing a new job."
        result["retryable"]=err.get("retryable") is True
        result["refund_status"]=d.get("refund_status") if d.get("refund_status") in ("refunded","pending","not_refunded") else "unknown"
    if state=="completed" and isinstance(d.get("usage"),dict):
        tok=d["usage"].get("completion_tokens")
        if type(tok) is int and tok>=0:result["completion_tokens"]=tok
    return result

def download(state_path,out,key,call=request):
    if not key: return {"status":"missing_video_key"}
    s=json.loads(state_path.read_text());t=s.get("task_id")
    if s.get("state")!="completed" or not isinstance(t,str) or not TASK.fullmatch(t):return {"status":"not_completed"}
    if out.parent.resolve()!=state_path.parent.resolve():raise ValueError("Keep receipt and clip in the same private directory.")
    try: raw=call("GET","/v1/videos/"+t+"/content",key,download=True)
    except Failure as f:return classify_error(f.status,str(f.detail.get("code","")),str(f.detail.get("message","")))
    with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600),"wb") as f:f.write(raw)
    return {"status":"downloaded","file":out.name,"bytes":len(raw)}

def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("connection")
    for name in ("submit","resume"):
        q=sub.add_parser(name);q.add_argument("request",type=Path);q.add_argument("--receipt",type=Path,required=True);q.add_argument("--approved",action="store_true")
    q=sub.add_parser("status");q.add_argument("--receipt",type=Path,required=True)
    q=sub.add_parser("download");q.add_argument("--receipt",type=Path,required=True);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    key=os.environ.get("LEAPLARK_API_KEY","").strip()
    if a.command=="connection":r={"status":"key_present_not_verified" if key else "missing_video_key"}
    else:
        d=a.receipt.parent.resolve()
        if not d.is_dir() or d.stat().st_mode&0o077: raise ValueError("Create a private project dir: mkdir -m 700.")
        if a.receipt.is_symlink():raise ValueError("Receipt cannot be a symlink.")
        lock=a.receipt.with_name(a.receipt.name+".lock")
        fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
        os.close(fd)
        try:
            if a.command in ("submit","resume"):r=submit(a.request,a.receipt,approved=a.approved,resume=a.command=="resume",key=key)
            elif a.command=="status":r=status(a.receipt,key)
            else:r=download(a.receipt,a.out,key)
        finally:lock.unlink()
    print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":
    try:main()
    except (ValueError,OSError,KeyError,TypeError):raise SystemExit("Stopped: check request, receipt, connection, or private output paths. No automatic retry.")
