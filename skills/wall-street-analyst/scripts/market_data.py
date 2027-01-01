"""Read-only official market data snapshots. Python 3.10+, standard library."""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

TWSE = "https://openapi.twse.com.tw/v1"
TPEX = "https://www.tpex.org.tw/openapi/v1"
SEC = "https://data.sec.gov"
TABLES = {
    "TWSE": {
        "company": (TWSE + "/opendata/t187ap03_L", "公司代號"),
        "revenue": (TWSE + "/opendata/t187ap05_L", "公司代號"),
        "income": (TWSE + "/opendata/t187ap06_L_ci", "公司代號"),
        "balance": (TWSE + "/opendata/t187ap07_L_ci", "公司代號"),
        "quote": (TWSE + "/exchangeReport/STOCK_DAY_AVG_ALL", "Code"),
        "valuation": (TWSE + "/exchangeReport/BWIBBU_ALL", "Code"),
    },
    "TPEX": {
        "company": (TPEX + "/mopsfin_t187ap03_O", "SecuritiesCompanyCode"),
        "revenue": (TPEX + "/mopsfin_t187ap05_O", "公司代號"),
        "income": (TPEX + "/mopsfin_t187ap06_O_ci", "SecuritiesCompanyCode"),
        "balance": (TPEX + "/mopsfin_t187ap07_O_ci", "SecuritiesCompanyCode"),
        "quote": (TPEX + "/tpex_mainboard_quotes", "SecuritiesCompanyCode"),
        "valuation": (TPEX + "/tpex_mainboard_peratio_analysis", "SecuritiesCompanyCode"),
    },
}
MAX_BYTES = 64 * 1024 * 1024

def endpoint(market, dataset, identifier):
    if market == "SEC":
        if dataset != "facts" or not re.fullmatch(r"[0-9]{1,10}", identifier) or int(identifier) <= 0:
            raise ValueError("SEC facts requires a verified positive CIK (digits only)")
        return f"{SEC}/api/xbrl/companyfacts/CIK{int(identifier):010d}.json"
    if market not in TABLES or dataset not in TABLES[market]:
        raise ValueError("Unsupported market/dataset; use official original filing instead")
    if not re.fullmatch(r"[0-9A-Z]{4,10}", identifier):
        raise ValueError("Use exact exchange security code, including leading zeros/suffix")
    return TABLES[market][dataset][0]

def iso_date(v):
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        raise ValueError("Expected ISO calendar date YYYY-MM-DD")
    return dt.date.fromisoformat(v)

def roc_date(v):
    try:
        s = str(v).strip()
        if not re.fullmatch(r"\d{7}", s):
            return None
        return dt.date(int(s[:3])+1911, int(s[3:5]), int(s[5:7])).isoformat()
    except (ValueError, TypeError):
        return None

def validate_as_of(market, dataset, as_of, today):
    cutoff = iso_date(as_of)
    if cutoff > today:
        raise ValueError("as_of may not be future")
    if market != "SEC" and cutoff != today:
        raise ValueError("Exchange current snapshot is not historical evidence; use archived dated filings/prices")
    return cutoff

def select_rows(rows, market, dataset, identifier):
    field = TABLES[market][dataset][1]
    if not isinstance(rows, list) or not rows or any(not isinstance(row, dict) or field not in row for row in rows):
        raise ValueError("Unexpected/empty official table schema; do not substitute or infer missing data")
    return [row for row in rows if str(row[field]).strip() == identifier]

def filter_facts(payload, as_of):
    cutoff=iso_date(as_of)
    if not isinstance(payload, dict) or not isinstance(payload.get("facts"),dict):
        raise ValueError("Unexpected SEC companyfacts schema")
    # Preserve metadata and filter ALL fact series, including missing filed dates.
    out={k:v for k,v in payload.items() if k!="facts"}
    out["facts"]={}
    for tax,tags in payload["facts"].items():
        out["facts"][tax]={}
        for tag,obj in tags.items():
            units={}
            for unit,entries in obj.get("units",{}).items():
                filtered=[]
                for entry in entries:
                    try:
                        if iso_date(entry.get("filed")) <= cutoff and iso_date(entry.get("end")) <= cutoff:
                            filtered.append(entry)
                    except (ValueError,TypeError): continue
                units[unit]=filtered
            out["facts"][tax][tag]={**obj,"units":units}
    return out

def select_fact(payload,taxonomy,tag,unit,start,end,as_of):
    iso_date(end); iso_date(as_of)
    if start is not None and iso_date(start)>iso_date(end):
        raise ValueError("period start after end")
    data=filter_facts(payload,as_of)
    try: entries=data["facts"][taxonomy][tag]["units"][unit]
    except KeyError: entries=[]
    candidates=[x for x in entries if x.get("start")==start and x.get("end")==end and x.get("form") in ("10-K","10-K/A","10-Q","10-Q/A","20-F","20-F/A","40-F","40-F/A","6-K","6-K/A","8-K","8-K/A") and isinstance(x.get("val"), (int,float)) and not isinstance(x.get("val"),bool)]
    base={"taxonomy":taxonomy,"tag":tag,"unit":unit,"period_start":start,"period_end":end,"as_of":as_of,"value":None}
    if not candidates: return {**base,"status":"missing"}
    latest=max(x["filed"] for x in candidates)
    chosen=[x for x in candidates if x["filed"]==latest]
    if len({x["val"] for x in chosen})!=1:
        return {**base,"status":"conflict","available_date":latest,"candidates":chosen}
    # Retain every same-day supporting accession; do not pick ambiguous filings by guess.
    accession=sorted({x.get("accn","") for x in chosen if re.fullmatch(r"\d{10}-\d{2}-\d{6}",str(x.get("accn","")))})
    if not accession: return {**base,"status":"missing","reason":"No valid accession"}
    cik=int(payload["cik"])
    urls=[f"https://www.sec.gov/Archives/edgar/data/{cik}/{a.replace('-','')}/{a}-index.htm" for a in accession]
    return {**base,"status":"candidate","value":chosen[0]["val"],"available_date":latest,"accessions":accession,"source_urls":urls,"candidates":chosen}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def request_json(url,market):
    if market=="SEC":
        agent=os.environ.get("SEC_USER_AGENT","").strip()
        if not agent or not re.search(r"[^\s@]+@[^\s@]+\.[^\s@]+",agent):
            raise ValueError("SEC_USER_AGENT must be an authorized real organization/contact email (SEC fair access), never a made-up address")
    else: agent="FinancialResearchSkill/2.0 (read-only)"
    opener=urllib.request.build_opener(NoRedirect)
    req=urllib.request.Request(url,headers={"User-Agent":agent,"Accept":"application/json"})
    for attempt in range(2):
        try:
            with opener.open(req,timeout=15) as r:
                raw=r.read(MAX_BYTES+1)
                if len(raw)>MAX_BYTES: raise ValueError("Source response exceeds 64 MiB")
                if r.status!=200: raise ValueError(f"Unexpected HTTP {r.status}")
                return json.loads(raw),hashlib.sha256(raw).hexdigest(),len(raw)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429,500,502,503,504) or attempt or exc.headers.get("Retry-After"):
                raise ValueError(f"Official source HTTP {exc.code}; stop, respect Retry-After and use official filing/manual fallback") from None
            time.sleep(2)
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt: raise ValueError("Official source unavailable; no stale substitution") from None
            time.sleep(2)

def fetch(market,dataset,identifier,as_of):
    url=endpoint(market,dataset,identifier)
    tz=ZoneInfo("America/New_York" if market=="SEC" else "Asia/Taipei")
    validate_as_of(market,dataset,as_of,dt.datetime.now(tz).date())
    payload,sha,size=request_json(url,market)
    retrieved=dt.datetime.now(dt.timezone.utc).isoformat()
    if market=="SEC":
        if int(payload.get("cik",0))!=int(identifier): raise ValueError("SEC CIK mismatch")
        data=filter_facts(payload,as_of)
        status="candidate"
    else:
        data=select_rows(payload,market,dataset,identifier)
        status="candidate" if data else "missing"
        # Reject recognizable future rows even in an official current snapshot.
        for row in data:
            rawdate=row.get("出表日期",row.get("Date",row.get("DateOfData")))
            if rawdate is not None:
                d=roc_date(rawdate)
                if d is None:
                    try: d=iso_date(rawdate).isoformat()
                    except ValueError: d=None
                if d and d>as_of: raise ValueError("Source reports a date after as_of")
    return {"schema_version":1,"market":market,"dataset":dataset,"identifier":identifier,"as_of":as_of,"retrieved_at":retrieved,"source_url":url,"raw_sha256":sha,"raw_bytes":size,"status":status,"data":data,"limitation":"Raw candidates only; inspect source definition, availability date, unit/currency and filing before verified use. Exchange snapshot cannot establish historical availability or real-time quote."}

def write_json(obj, out):
    txt=json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    if out:
        p=Path(out)
        if p.exists(): raise ValueError("Output exists; never overwrite a research snapshot")
        with p.open("x",encoding="utf-8") as f: f.write(txt)
    else: print(txt,end="")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    f=sub.add_parser("fetch"); f.add_argument("--market",choices=["SEC","TWSE","TPEX"],required=True);f.add_argument("--dataset",required=True);f.add_argument("--id",required=True);f.add_argument("--as-of",required=True);f.add_argument("--out")
    s=sub.add_parser("fact");s.add_argument("--snapshot",required=True);s.add_argument("--taxonomy",required=True);s.add_argument("--tag",required=True);s.add_argument("--unit",required=True);s.add_argument("--start");s.add_argument("--end",required=True);s.add_argument("--as-of",required=True);s.add_argument("--out")
    a=p.parse_args()
    try:
        if a.cmd=="fetch": result=fetch(a.market,a.dataset,a.id.upper(),a.as_of)
        else:
            snap=json.loads(Path(a.snapshot).read_text(encoding="utf-8"))
            if snap.get("market")!="SEC" or snap.get("dataset")!="facts" or iso_date(a.as_of)>iso_date(snap["as_of"]): raise ValueError("Use a SEC facts snapshot covering the requested as-of date")
            result=select_fact(snap["data"],a.taxonomy,a.tag,a.unit,a.start,a.end,a.as_of)
            result["snapshot_sha256"]=snap["raw_sha256"]
        write_json(result,a.out)
        return 0 if result["status"]=="candidate" else 2
    except (ValueError,KeyError,TypeError,OSError,json.JSONDecodeError) as exc:
        print(f"Data unavailable/invalid: {exc}",file=sys.stderr); return 2
if __name__=="__main__": raise SystemExit(main())
