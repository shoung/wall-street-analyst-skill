"""Compute exact close-to-close weekly movers from dated, split-adjusted inputs."""
import argparse
import datetime as dt
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

BASIS="split_adjusted_regular_close"
ALLOWED={"common","ordinary","adr","ads","reit","bdc","royalty_trust","partnership_equity","unverified"}
DAILY=Decimal(20)
WEEKLY=Decimal(30)

def day(s):
    if not isinstance(s,str): raise ValueError("Date must be YYYY-MM-DD")
    d=dt.date.fromisoformat(s)
    if d.isoformat()!=s: raise ValueError("Date must be YYYY-MM-DD")
    return d

def week_bounds(as_of):
    stamp=dt.datetime.fromisoformat(as_of.replace("Z","+00:00"))
    if stamp.tzinfo is None: raise ValueError("Timestamp requires timezone")
    local=stamp.astimezone(ZoneInfo("Asia/Taipei"))
    # Sunday anchor: on other days the most recently completed scheduled Sunday.
    sunday=local.date()-dt.timedelta(days=(local.weekday()+1)%7)
    mon=sunday-dt.timedelta(days=6)
    return {"as_of_et":stamp.astimezone(ZoneInfo("America/New_York")).isoformat(),"report_sunday_taipei":sunday.isoformat(),"this_week_start_et":mon.isoformat(),"this_week_end_et":(mon+dt.timedelta(days=4)).isoformat(),"next_week_start_et":(mon+dt.timedelta(days=7)).isoformat(),"next_week_end_et":(mon+dt.timedelta(days=11)).isoformat(),"note":"Calendar bounds only. Confirm each exchange session and previous week's final actual close; include off-session earnings released by cutoff."}

def valid_url(s):
    try:
        u=urlparse(s)
        return u.scheme=="https" and bool(u.hostname) and not u.username and not u.password and not any(ch.isspace() for ch in s)
    except (TypeError,ValueError,AttributeError): return False

def positive(v):
    try:
        if isinstance(v,bool): raise ValueError()
        x=Decimal(str(v))
        if not x.is_finite() or x<=0: raise ValueError()
        return x
    except (InvalidOperation,ValueError,TypeError): raise ValueError("Close must be finite, positive; no zero/missing imputation") from None

def validate_calendar(baseline,sessions):
    b=day(baseline)
    if not isinstance(sessions,list) or not 1<=len(sessions)<=5:
        raise ValueError("Provide one to five actual exchange sessions; no automatic weekday assumption")
    d=[day(s) for s in sessions]
    if d!=sorted(set(d)) or b>=d[0] or b.weekday()>4 or any(x.weekday()>4 for x in d):
        raise ValueError("Baseline and sessions must be chronological, unique, weekdays")
    mon=d[0]-dt.timedelta(days=d[0].weekday())
    if any(x<mon or x>mon+dt.timedelta(days=4) for x in d) or b>=mon or b<mon-dt.timedelta(days=7):
        raise ValueError("Baseline must be prior week's last actual session; dates must be same calendar trading week")
    return b,d

def change(a,b): return (b-a)/a*Decimal(100)
def decstr(x): return None if x is None else format(x,"f")

def scan(payload):
    if not isinstance(payload,dict): raise ValueError("Input object required")
    baseline=payload["baseline"]; sessions=payload["sessions"]
    validate_calendar(baseline,sessions)
    dates=[baseline]+sessions
    coverage=payload["coverage"]; scope=coverage.get("scope"); level=coverage.get("level")
    if not scope or level not in {"partial","full_universe"} or not valid_url(coverage.get("source_url")):
        raise ValueError("Declare actual universe scope, coverage level and evidence source URL")
    instruments={}
    for i in payload["instruments"]:
        iid=i.get("id")
        if not isinstance(iid,str) or not iid or iid in instruments or not i.get("ticker") or not i.get("exchange") or not i.get("type") or not valid_url(i.get("identity_source_url")):
            raise ValueError("Instrument identity must be unique, with ticker/exchange/type/evidence URL")
        instruments[iid]=i
    if not instruments: raise ValueError("Empty instrument set; cannot claim no movers")
    bars={}
    for row in payload["bars"]:
        key=(row.get("id"),row.get("date"))
        if key[0] not in instruments or key[1] not in dates:
            raise ValueError("Unmatched identity or out-of-period price")
        if row.get("basis")!=BASIS or row.get("currency")!="USD" or not valid_url(row.get("source_url")):
            raise ValueError("Require USD, split-adjusted (not total-return), regular-session close and source URL")
        x=positive(row.get("close"))
        if key in bars and bars[key][0]!=x: raise ValueError("Conflicting close for same security/session")
        if key not in bars: bars[key]=(x,row["source_url"])
    rows=[]; complete=0; incomplete=0; excluded=0; unverified=0; covered_sessions={d:0 for d in dates}; eligible=0
    for iid,i in instruments.items():
        if i["type"] not in ALLOWED:
            excluded+=1; continue
        eligible+=1
        if i["type"]=="unverified": unverified+=1
        present={d:bars[(iid,d)] for d in dates if (iid,d) in bars}
        for d in present: covered_sessions[d]+=1
        missing=[d for d in dates if d not in present]
        if missing: incomplete+=1
        else: complete+=1
        up=[]; down=[]
        for prev,cur in zip(dates,dates[1:]):
            if prev not in present or cur not in present: continue
            a,sa=present[prev]; b,sb=present[cur]; pct=change(a,b)
            v={"date":cur,"prior_date":prev,"pct":decstr(pct),"previous_close":decstr(a),"close":decstr(b),"sources":list(dict.fromkeys([sa,sb]))}
            # Compare exact cross-products, never rounded display percent.
            if (b-a)*100>a*DAILY: up.append((pct,v))
            if (a-b)*100>a*DAILY: down.append((pct,v))
        w=None; qualified=False; ws=[]
        if baseline in present and sessions[-1] in present:
            a,sa=present[baseline]; b,sb=present[sessions[-1]]
            w=change(a,b);qualified=abs(b-a)*100>a*WEEKLY;ws=list(dict.fromkeys([sa,sb]))
        if up or down or qualified:
            maxup=max(up,key=lambda x:x[0])[1] if up else None
            mindown=min(down,key=lambda x:x[0])[1] if down else None
            rows.append({"id":iid,"ticker":i["ticker"],"exchange":i["exchange"],"type":i["type"],"identity_verified":i["type"]!="unverified","identity_source_url":i["identity_source_url"],"daily_up":maxup,"daily_down":mindown,"daily_qualifying": [v for _,v in sorted(up+down,key=lambda x:x[1]["date"])],"weekly_return_pct":decstr(w),"weekly_qualifies":qualified,"weekly_sources":ws,"missing_sessions":missing,"daily_series_complete":not missing})
    def sortkey(x):
        vals=[abs(Decimal(v["pct"])) for v in [x["daily_up"],x["daily_down"]] if v]
        if x["weekly_qualifies"]: vals.append(abs(Decimal(x["weekly_return_pct"])))
        return (-max(vals),x["ticker"])
    rows.sort(key=sortkey)
    if incomplete or unverified or not eligible: level="partial"
    if level=="full_universe":
        # Only an input declaration, never an independently verified whole-market claim.
        note="Complete within supplied declared universe; independently verify date-specific universe and feed entitlement before reporting full market."
    else: note="Partial coverage; do not infer no other qualifying symbols from this result."
    return {"baseline":baseline,"week_sessions":sessions,"coverage":{"scope":scope,"level":level,"source_url":coverage["source_url"],"eligible_instruments":eligible,"excluded_instruments":excluded,"unverified_instruments":unverified,"complete_price_series":complete,"incomplete_price_series":incomplete,"prices_per_session":covered_sessions,"qualification_count":len(rows),"note":note},"rows":rows,"thresholds":{"absolute_daily_pct_strictly_greater_than":20,"absolute_weekly_pct_strictly_greater_than":30}}

def profit_evidence(raw, cutoff):
    """Validate source metadata; source truth and latest-report status require research."""
    try:
        if not isinstance(raw,dict) or raw.get("basis")!="reported_diluted_ttm" or not valid_url(raw.get("source_url")):
            return None
        v=Decimal(str(raw["value"]))
        end=day(raw["period_end"])
        published=dt.datetime.fromisoformat(raw["published_at"].replace("Z","+00:00"))
        today=cutoff.astimezone(ZoneInfo("America/New_York")).date()
        if not v.is_finite() or published.tzinfo is None or published>cutoff or end>published.astimezone(ZoneInfo("America/New_York")).date() or not 0<=(today-end).days<=366:
            return None
        currency=raw["currency"]
        if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha() or currency!=currency.upper():
            return None
        return {**raw,"value":decstr(v)}
    except (ValueError,KeyError,TypeError,AttributeError,InvalidOperation):
        return None

def pe_evidence(raw, final_session):
    try:
        if not isinstance(raw,dict) or raw.get("basis")!="trailing_reported_diluted" or raw.get("date")!=final_session or not valid_url(raw.get("source_url")):
            return None
        v=Decimal(str(raw["value"]))
        if not v.is_finite() or v<=0: return None
        return {**raw,"value":decstr(v)}
    except (ValueError,KeyError,TypeError,InvalidOperation):
        return None

def publishable(payload):
    """Price candidates require verified identity, positive reported TTM EPS and valid trailing P/E."""
    stamp=dt.datetime.fromisoformat(payload["as_of"].replace("Z","+00:00"))
    if stamp.tzinfo is None: raise ValueError("as_of must include timezone")
    result=scan(payload)
    by_id={i["id"]:i for i in payload["instruments"]}
    eligible=[]; nonpositive=0; pending=0; invalid_pe=0
    for row in result["rows"]:
        eps=profit_evidence(by_id[row["id"]].get("eps_ttm"),stamp)
        if not row["identity_verified"] or eps is None:
            pending+=1
        elif Decimal(eps["value"])<=0:
            nonpositive+=1
        else:
            pe=pe_evidence(by_id[row["id"]].get("pe_ttm"),result["week_sessions"][-1])
            if pe is None:
                invalid_pe+=1
            else:
                eligible.append({**row,"eps_ttm":eps,"pe_ttm":pe})
    result["profitability"]={"price_candidates":len(result["rows"]),"positive":len(eligible),"nonpositive":nonpositive,"unverified":pending,"invalid_or_unverified_pe":invalid_pe,"basis":"reported_diluted_ttm","cutoff":stamp.isoformat()}
    result["rows"]=eligible
    return result

def grouped_candidates(snap):
    # Candidate numeric screen only. Each symbol's identity/class & corporate actions
    # must be checked from dated documents before publication.
    dates=[snap["baseline"]]+snap["sessions"]
    if set(snap["snapshots"])!=set(dates): raise ValueError("Grouped sessions missing or unexpected")
    symbols={}
    bars=[]
    for d in dates:
        q=snap["snapshots"][d]
        for row in q["rows"]:
            t=row["ticker"];symbols[t]={"id":t,"ticker":t,"type":"unverified","exchange":"unverified","identity_source_url":q["source_url"]}
            bars.append({"id":t,"date":d,"close":row["close"],"basis":BASIS,"currency":"USD","source_url":q["source_url"]})
    return scan({"baseline":snap["baseline"],"sessions":snap["sessions"],"coverage":{"scope":"Grouped feed candidate tickers, class & identity not established","level":"partial","source_url":"https://massive.com/docs/rest/stocks/aggregates/daily-market-summary"},"instruments":list(symbols.values()),"bars":bars})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    w=sub.add_parser("period");w.add_argument("--as-of",required=True)
    for n in ("scan","grouped","publishable"):
        q=sub.add_parser(n);q.add_argument("input");q.add_argument("--out")
    a=p.parse_args()
    try:
        if a.mode=="period": result=week_bounds(a.as_of)
        else:
            src=json.loads(Path(a.input).read_text(encoding="utf-8"))
            result={"scan":scan,"grouped":grouped_candidates,"publishable":publishable}[a.mode](src)
        text=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
        out=getattr(a,"out",None)
        if out:
            with Path(out).open("x",encoding="utf-8") as f: f.write(text)
        else: print(text,end="")
        return 0
    except (ValueError,KeyError,TypeError,OSError,InvalidOperation) as e:
        print(f"Invalid or insufficient source: {e}",file=sys.stderr);return 2
if __name__=="__main__": raise SystemExit(main())
