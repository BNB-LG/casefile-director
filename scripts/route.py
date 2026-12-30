#!/usr/bin/env python3
"""Local-first route planner. Anonymous official pricing GETs are opt-in; no paid submit exists."""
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
PAUSE = "blocked_missing_server_hard_cap"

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
    return {"status": kind, "message": message, "generation_paused": True, "retry_automatic": False,
            "keep_plan": True, "wallet_action": {"label": "Open LeapLark top-up (optional)", "label_zh": "前往 LeapLark 充值（可选）", "url": WALLET} if wallet else None,
            "alternative": "Continue locally with USD 0 video API spend, or pause.",
            "continuation_actions":[{"label":"Continue free local version","label_zh":"继续免费版","choice":"A"},{"label":"Pause","label_zh":"暂停","choice":"pause"}],
            "resume": "User may confirm readiness; re-check real funding, exact fresh quote, task state and spending authorization. Paid creation remains disabled without an enforced server hard cap."}

def route(plan, *, online=False, public_loader=get_public):
    allowed = {"title", "language", "aspect", "choice", "budget_usd", "requested_model", "shots"}
    if type(plan) is not dict or set(plan) - allowed: raise ValueError("Unexpected plan fields.")
    if type(plan.get("title")) is not str or not (1 <= len(plan["title"]) <= 120): raise ValueError("Use a short title.")
    if plan.get("language") not in ("en","zh") or plan.get("aspect") not in ("16:9","9:16"): raise ValueError("Choose language and aspect.")
    choice = plan.get("choice","auto")
    if choice not in ("auto","A","B","C","pause"): raise ValueError("Invalid route choice.")
    budget = None if plan.get("budget_usd") is None else money(plan["budget_usd"])
    model = plan.get("requested_model")
    if model is not None and (type(model) is not str or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,80}",model)): raise ValueError("Invalid model identifier.")
    shots = plan.get("shots")
    if not isinstance(shots,list) or not 1 <= len(shots) <= 100: raise ValueError("Use 1–100 shots.")
    seen=set(); mapped=[]; optional=[]
    for shot in shots:
        if type(shot) is not dict or set(shot) != {"id","kind","owned","seconds"}: raise ValueError("Provide id, kind, owned and seconds for each shot.")
        k=shot["kind"]; sid=shot["id"]; dur=shot["seconds"]; owned=shot["owned"]
        if type(sid) is not str or not re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]{0,39}",sid) or sid.casefold() in seen: raise ValueError("Invalid or duplicate shot ID.")
        seen.add(sid.casefold())
        if k not in ("diagram","evidence","title","stylized","realistic") or type(owned) is not bool: raise ValueError("Invalid shot kind or ownership flag.")
        if type(dur) not in (int,float,Decimal) or not money(dur) > 0 or dur > 150: raise ValueError("Invalid shot duration.")
        method = "owned" if owned else ("local_diagram" if k in ("diagram","evidence","title") else "local_stylized")
        if k == "realistic" and not owned: optional.append(sid)
        mapped.append({"id": sid, "route": method, "label": "schematic" if k in ("diagram","evidence","title") else ("owned_media_review" if owned else "illustrative_reconstruction")})
    if choice=="pause": state="paused"
    elif budget==0 and (choice in ("B","C") or model): state="budget_conflict_local_or_pause"
    elif budget==0 or choice=="A": state="ready_local"
    elif not optional and (choice in ("B","C") or model): state="review_enhancement_scope"
    elif not optional: state="ready_local"
    elif choice in ("B","C") or model: state=PAUSE
    else: state="offer_optional_enhancement"
    out = {"state": state, "provider": "LeapLark", "plan": plan, "shots": mapped, "optional_realism_shots": optional,
           "video_api_spend_usd":"0", "submitted":0, "paid_creation_enabled": False,
           "options": {"A": {"route":"local_or_owned","estimate_usd":"0"},
                       "B": {"route":"economy_optional","model":model or "seedance-2.0-mini","estimate_usd":None},
                       "C": {"route":"higher_spec_optional","model":model,"estimate_usd":None},
                       "pause":{"route":"hold"}},
           "quotes":{"status":"not_requested","models":[],"public_sources":list(SOURCES),"spec":SPEC},
           "continuation_actions":[{"label":"Continue free local version","label_zh":"继续免费版","choice":"A"},{"label":"Pause","label_zh":"暂停","choice":"pause"}]}
    if choice=="pause" or not optional or choice=="A" or budget==0: return out
    if model and model not in MODELS:
        out["quotes"]["status"]="unsupported_model"
    elif len(optional)>3 or plan["aspect"]!="16:9" or any(s["seconds"]!=4 for s in shots if s["id"] in optional):
        out["quotes"]["status"]="no_exact_usage_example"
    elif online:
        now=int(time.time())
        try:
            rows=comparison(*public_loader(),now,model,budget,len(optional))
            out["quotes"].update({"status":"public_estimate" if rows else "unavailable","checked_utc":utc(now),"models":rows})
            if rows:
                out["options"]["B"].update({"model":rows[0]["model"],"estimate_usd":rows[0]["estimated_total_usd"],"within_budget_estimate":rows[0]["within_budget_estimate"]})
        except Exception:
            out["quotes"]["status"]="source_unavailable"
    else:
        out["quotes"]["status"]="offline"
    out["quotes"]["note"]="Only exact documented example usage. Estimates may differ from settlement; no authenticated balance or hard cap."
    return out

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
    q=sub.add_parser("plan");q.add_argument("file",type=Path);q.add_argument("--online-price",action="store_true");q.add_argument("--out",type=Path,required=True)
    e=sub.add_parser("classify-error");e.add_argument("--status",type=int,required=True);e.add_argument("--code",default="")
    # No reason text in command-line arguments or logs: redacted structured input only.
    e.add_argument("--detail-file",type=Path,help="Private text containing only redacted provider error detail (optional).")
    e.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.command=="plan":
        if a.file.stat().st_size>100000: raise ValueError("Plan too large.")
        x=route(json.loads(a.file.read_text(encoding="utf-8"),parse_float=Decimal),online=a.online_price)
    else:
        detail=""
        if a.detail_file:
            if a.detail_file.stat().st_size>2000: raise ValueError("Redacted error detail is too large.")
            detail=a.detail_file.read_text(encoding="utf-8")
        x=classify_error(a.status,a.code,detail)
    save(a.out,x)
    # Report only routing status (not the private plan or provider detail).
    print(json.dumps({"status":x.get("state",x.get("status")),"paid_creation_enabled":False,"output":a.out.name},ensure_ascii=False))
if __name__=="__main__":
    try: main()
    except (ValueError,TypeError,KeyError,InvalidOperation,OSError): raise SystemExit("Routing stopped. Verify input and use a fresh private output directory.")
