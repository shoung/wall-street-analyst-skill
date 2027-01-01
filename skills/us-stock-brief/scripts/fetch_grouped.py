"""Optional authenticated read-only Massive grouped daily bar snapshot adapter."""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo
import re

HOST="https://api.massive.com"
BASE=HOST+"/v2/aggs/grouped/locale/us/market/stocks/"
ET=ZoneInfo("America/New_York")
MAX_BYTES=32*1024*1024

def day(v):
    if not isinstance(v,str): raise ValueError("Expected YYYY-MM-DD")
    q=dt.date.fromisoformat(v)
    if q.isoformat()!=v: raise ValueError("Expected YYYY-MM-DD")
    return q

def get_api_key():
    k=os.environ.get("MASSIVE_API_KEY","").strip()
    if not k: raise ValueError("No authorized MASSIVE_API_KEY available. Use verified public-source fallback; no sign-up or paid purchase.")
    return k

def validate_payload(p,date):
    day(date)
    if not isinstance(p,dict) or p.get("status")!="OK" or p.get("adjusted") is not True:
        raise ValueError("Source unavailable or not split-adjusted")
    items=p.get("results")
    if not isinstance(items,list) or not items or p.get("resultsCount")!=len(items) or p.get("next_url"):
        raise ValueError("Empty/truncated grouped result; cannot claim full daily coverage")
    if p.get("queryCount") is not None and p["queryCount"]!=len(items):
        raise ValueError("Grouped result count mismatch")
    out=[];seen=set()
    for row in items:
        t=row.get("T")
        if not isinstance(t,str) or not re.fullmatch(r"[A-Z0-9.\-]{1,25}",t) or t in seen:
            raise ValueError("Unexpected/duplicate provider symbol")
        try:
            x=Decimal(str(row.get("c")))
            ms=row.get("t")
            if not x.is_finite() or x<=0 or not isinstance(ms,(int,float)) or isinstance(ms,bool): raise ValueError()
            actual=dt.datetime.fromtimestamp(ms/1000,dt.timezone.utc).astimezone(ET).date().isoformat()
            if actual!=date: raise ValueError()
        except (InvalidOperation,ValueError,OverflowError,TypeError,OSError):
            raise ValueError("Invalid price or provider timestamp does not match requested ET session") from None
        if row.get("otc") is True: raise ValueError("OTC row despite excluded setting")
        out.append({"ticker":t,"close":format(x,"f"),"date":date})
        seen.add(t)
    return out

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def fetch_one(date,key):
    day(date)
    url=BASE+date+"?adjusted=true&include_otc=false"
    req=urllib.request.Request(url,headers={"Authorization":"Bearer "+key,"Accept":"application/json"})
    try:
        with urllib.request.build_opener(NoRedirect).open(req,timeout=20) as r:
            raw=r.read(MAX_BYTES+1)
            if r.status!=200 or len(raw)>MAX_BYTES: raise ValueError("Invalid status/oversized response")
        p=json.loads(raw,parse_float=Decimal)
        rows=validate_payload(p,date)
        return {"source_url":url,"retrieved_at":dt.datetime.now(dt.timezone.utc).isoformat(),"raw_sha256":hashlib.sha256(raw).hexdigest(),"raw_bytes":len(raw),"rows":rows}
    except urllib.error.HTTPError as e:
        raise ValueError(f"Source HTTP {e.code}; respect entitlement and rate limit. Do not retry payment/auth failures.") from None
    except urllib.error.URLError:
        raise ValueError("Grouped source unavailable; use public-source fallback") from None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--calendar",required=True,help="JSON baseline + sessions, verified against exchange calendar")
    p.add_argument("--out",required=True)
    a=p.parse_args()
    try:
        key=get_api_key()
        cal=json.loads(Path(a.calendar).read_text(encoding="utf-8"))
        dates=[cal["baseline"]]+cal["sessions"]
        ds=[day(x) for x in dates]
        if not 2<=len(ds)<=6 or ds!=sorted(set(ds)) or any(x.weekday()>4 or x>dt.datetime.now(ET).date() for x in ds): raise ValueError("Invalid or future session list")
        if any(x==dt.datetime.now(ET).date() and dt.datetime.now(ET).hour<21 for x in ds):
            raise ValueError("Current ET session not finalized (wait until after 21:00 ET; use only confirmed completed sessions)")
        dest=Path(a.out)
        if dest.exists(): raise ValueError("Output exists; never overwrite raw snapshots")
        snapshots={}
        for i,date in enumerate(dates):
            if i: time.sleep(13) # conservative 5 calls/minute; use slower if provider requires.
            snapshots[date]=fetch_one(date,key)
        result={"schema_version":1,"baseline":cal["baseline"],"sessions":cal["sessions"],"snapshots":snapshots,"limitation":"Grouped regular-session calculated closes, split-adjusted by provider. All symbols returned are unverified candidates until dated security class/identity and close checks."}
        with dest.open("x",encoding="utf-8") as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0
    except (ValueError,KeyError,TypeError,OSError,InvalidOperation) as e:
        # Never show authorization header, raw error body or token.
        print("Grouped data unavailable/invalid: "+str(e),file=sys.stderr);return 2
if __name__=="__main__": raise SystemExit(main())
