#!/usr/bin/env python3
"""LeapLark public pricing and error classifier. No account call is made by this helper."""
import argparse
import json
import os
import re
import ssl
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from datetime import datetime, timezone
from pathlib import Path
import time
import urllib.request

WALLET = "https://console.leaplark.ai/?lang=zh-CN#/wallet"
SOURCES = ("https://leaplark.ai/docs/ai.json", "https://leaplark.ai/api/public/site/api-models", "https://leaplark.ai/api/public/approved-models?source=live")
MODELS = ("seedance-2.0-mini", "seedance-2.0-fast", "seedance-2.5-flash", "seedance-2.0", "seedance-2.5")
SPEC = {"duration_seconds": 4, "ratio": "16:9", "resolution": "480p", "input": "text", "audio": "unspecified"}


class DenyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def get_public():
    # Fixed HTTPS GET destinations only. No key, private prompt, user agent identity or body.
    # Refuse proxy/TLS overrides instead of bypassing a managed network.
    if any(os.environ.get(k) for k in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy", "all_proxy", "SSL_CERT_FILE", "SSL_CERT_DIR", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE")):
        raise ValueError("Network configuration requires administrator review.")
    sslctx = ssl.create_default_context()
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=sslctx), DenyRedirect())
    vals = []
    for url in SOURCES:
        with op.open(urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET"), timeout=8) as response:
            if response.geturl() != url or response.status != 200:
                raise ValueError("Unexpected source")
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Source too large")
            vals.append(json.loads(raw, parse_float=Decimal))
    return vals

def one(rows, **filters):
    found = [x for x in rows if isinstance(x, dict) and all(x.get(k) == v for k,v in filters.items())]
    if len(found) != 1: raise ValueError("Missing or duplicate source row.")
    return found[0]

def money(n):
    d = Decimal(str(n))
    if not d.is_finite() or d < 0 or d > 1000000: raise ValueError("Invalid USD amount.")
    return d

def utc(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat().replace("+00:00", "Z")

def comparison(docs, models, catalog, now, model=None, budget=None, count=1):
    if docs.get("provider") != "LeapLark" or docs["modelApi"]["origin"] != "https://api.leaplark.ai":
        raise ValueError("Unexpected API document.")
    rows = []
    for name in MODELS:
        if model and name != model: continue
        try:
            public = one(models["data"]["models"], id=name, available=True)
            one(public["endpoints"], method="POST", path="/v1/video/generations")
            profile = docs["modelProfiles"][name]
            endpoint = one(profile["endpoints"], method="POST", path="/v1/video/generations")
            body = endpoint["request"]["body"]
            if body["model"] != name or body["ratio"] != "16:9" or body["duration"] != 4: continue
            # Strictly match example, not an inferred usage formula. The 2.0 default
            # resolution is left out; do not price without explicit exact spec.
            if body.get("resolution") != "480p" or "generate_audio" in body: continue
            if len(body["content"]) != 1 or body["content"][0].get("type") != "text": continue
            status = one(profile["endpoints"], method="GET", path="/v1/video/generations/{task_id}")["response"]["example"]
            if status["model"] != name or status["billing_meter"] != "output_tokens": continue
            if status["requested_media"] != {"duration_seconds": 4, "resolution": "480p", "ratio": "16:9"}: continue
            tokens = status["usage"]["completion_tokens"]
            if type(tokens) is not int or not 0 < tokens < 10**9: continue
            q = one(catalog["data"], model_name=name, category="video")["customer_quote"]
            if q["available"] is not True or q["currency"] != "USD" or type(q["refresh_at"]) is not int or q["refresh_at"] <= now + 45: continue
            rate_data = one(q["options"], spec="480p/text_to_video")["rate"]
            if rate_data["unit"] != "token" or rate_data["input"] != 0: continue
            rate = money(rate_data["output"])
            if rate <= 0: continue
            unit = (rate * tokens / Decimal(1000000)).quantize(Decimal(".000001"), rounding=ROUND_CEILING)
            total = unit * count
            rows.append({"model": name, "example_output_tokens": tokens, "usd_per_million_output_tokens": str(rate),
                         "per_clip_estimate_usd": str(unit), "estimated_total_usd": str(total),
                         "within_budget_estimate": None if budget is None else total <= budget,
                         "quote_version": q["version"], "refresh_utc": utc(q["refresh_at"])})
        except (KeyError, IndexError, TypeError, ValueError, InvalidOperation, OverflowError):
            continue
    return sorted(rows, key=lambda x: (Decimal(x["estimated_total_usd"]), x["model"]))

def classify_error(status, code="", detail=""):
    """Classify an observed error supplied by the authorized host. Never print raw detail."""
    # These are deliberately conservative semantic identifiers, not a claim that
    # LeapLark currently publishes exactly these machine codes.
    c = code.strip().lower().replace("-", "_") if isinstance(code, str) else ""
    d = " ".join(detail.casefold().split()) if isinstance(detail, str) else ""
    explicit = c in {"insufficient_balance","wallet_insufficient_balance","insufficient_wallet_balance"}
    explicit = explicit or d.rstrip(".") in {
        "insufficient balance", "insufficient wallet balance", "wallet balance is insufficient",
        "wallet balance insufficient", "余额不足", "账户余额不足", "钱包余额不足",
        "your wallet balance is insufficient"}
    if status == 401:
        return error("invalid_key", "Check the private connection, key status and key quota. Balance is unknown.")
    if status == 429:
        return error("rate_limited", "Check concurrency and Retry-After. Do not retry a possibly submitted order.")
    if status is None or type(status) is not int or status == 0 or status >= 500:
        return error("service_or_network", "Check route availability and existing task state before retrying.")
    if status in (402, 403) and explicit:
        return error("insufficient_balance", "Provider detail confirms insufficient account balance. Generation is paused; your plan is preserved.", wallet=True)
    if status in (402, 403):
        return error("payment_or_access_unresolved", "Check provider details for IP restriction, model access, balance or key quota; balance is not confirmed.")
    if status in (400, 404, 413):
        return error("invalid_request_or_resource", "Check the endpoint, task ID, parameters and input size. Do not recharge to fix this.")
    return error("unknown", "Inspect redacted provider error details and the existing task before any retry.")

def error(kind, message, wallet=False):
    actions = [{"label":"Pause","label_zh":"暂停","choice":"pause"}]
    if wallet:
        actions.insert(0,{"label":"I topped up; continue","label_zh":"已充值，继续","choice":"resume"})
    return {"status":kind,"message":message,"generation_paused":True,"retry_automatic":False,
            "keep_plan":True,"wallet_action":{"label":"Open LeapLark top-up (optional)","label_zh":"前往 LeapLark 充值（可选）","url":WALLET} if wallet else None,
            "continuation_actions":actions,
            "resume":"After the user requests continuation, check saved task status, the current price, funding and authorization. Resume only unfinished approved work."}

def quote(model=None, count=1):
    if type(count) is not int or not 1 <= count <= 100:
        raise ValueError("Invalid clip count.")
    now=int(time.time())
    docs, models, catalog = get_public()
    rows=comparison(docs,models,catalog,now,model,None,count)
    rates=[]
    for row in catalog.get("data",[]):
        if row.get("category")!="video" or (model and row.get("model_name")!=model):
            continue
        if row.get("model_name") not in MODELS:
            continue
        q=row.get("customer_quote") or {}
        if q.get("available") is True and q.get("currency")=="USD" and isinstance(q.get("refresh_at"),int) and q["refresh_at"]>now+45:
            rates.append({"model":row["model_name"],"refresh_utc":utc(q["refresh_at"]),"quote_version":q.get("version"),"options":q.get("options",[])})
    return {"checked_utc":utc(now),"example_spec":SPEC,"example_estimates":rows,"public_rates":rates,
            "note":"Exact example estimates are not guaranteed final charges. Other specs require their own usage/rate estimate; do not extrapolate as an exact quote."}

def save(path, value):
    # Refuse overwrites, symlinks, shared folders, or arbitrary provider result text.
    path=Path(path)
    parent=path.parent.resolve()
    if not parent.is_dir() or parent.stat().st_mode & 0o077:
        raise ValueError("Use a new private project directory (mode 0700).")
    flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0)
    with os.fdopen(os.open(path,flags,0o600),"w",encoding="utf-8") as f:
        json.dump(value,f,ensure_ascii=False,indent=2,default=str);f.write("\n")

def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("quote");q.add_argument("--model");q.add_argument("--count",type=int,default=1);q.add_argument("--out",type=Path,required=True)
    e=sub.add_parser("classify-error");e.add_argument("--status",type=int,required=True);e.add_argument("--code",default="")
    e.add_argument("--detail-file",type=Path);e.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.command=="quote":
        x=quote(a.model,a.count)
    else:
        detail=""
        if a.detail_file:
            if a.detail_file.stat().st_size>2000: raise ValueError("Redacted error detail is too large.")
            detail=a.detail_file.read_text(encoding="utf-8")
        x=classify_error(a.status,a.code,detail)
    save(a.out,x)
    print(json.dumps({"status":x.get("status","quoted"),"output":a.out.name},ensure_ascii=False))
if __name__=="__main__":
    try: main()
    except (ValueError,TypeError,KeyError,InvalidOperation,OSError): raise SystemExit("Price or error lookup stopped. Verify input, connection and private output directory.")
