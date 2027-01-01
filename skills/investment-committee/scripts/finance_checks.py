"""Deterministic checks; no network, no inferred financial inputs. Python 3.10+."""
import argparse
import datetime as dt
import json
import math
import sys
from pathlib import Path
from urllib.parse import urlparse

def finite(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x):
        raise ValueError("Required input must be a finite number (not null)")
    return x

def dcf(inp):
    # Year-end FCFF model; currency and units must match across every input.
    fcff=inp.get("fcff")
    if not isinstance(fcff,list) or not fcff: raise ValueError("Specify nonempty projected annual FCFF")
    fcff=[finite(v) for v in fcff]
    w,g,cash,debt,adj,shares=[finite(inp.get(k)) for k in ("wacc","g","cash","debt","other_adjustments","diluted_shares")]
    if w<=g or w<=-1 or g<=-1 or shares<=0 or cash<0 or debt<0:
        raise ValueError("Require WACC > g, rates > -100%, positive diluted shares, nonnegative cash and debt")
    if fcff[-1]<=0: raise ValueError("Positive normalized terminal FCFF required; select a different method or explicit normalization")
    pv=[v/(1+w)**i for i,v in enumerate(fcff,1)]
    tv=fcff[-1]*(1+g)/(w-g)
    terminal_pv=tv/(1+w)**len(fcff)
    ev=sum(pv)+terminal_pv
    eq=ev+cash-debt+adj
    return {"projected_fcff_pv":pv,"terminal_value":tv,"terminal_pv":terminal_pv,"enterprise_value":ev,"equity_value":eq,"equity_per_share":eq/shares,"terminal_share_of_ev":terminal_pv/ev if ev>0 else None,"method":"Annual year-end FCFF; Gordon growth terminal; equity bridge. Inputs must be independently sourced and normalized."}

def reconcile(inp):
    ks=("assets","liabilities","equity","cash_open","cfo","cfi","cff","fx","cash_close","balance_sheet_cash","tolerance")
    v={k:finite(inp.get(k)) for k in ks}
    if v["tolerance"]<0: raise ValueError("Tolerance must be nonnegative and justified in input units")
    balance=v["assets"]-v["liabilities"]-v["equity"]
    flow=v["cash_open"]+v["cfo"]+v["cfi"]+v["cff"]+v["fx"]-v["cash_close"]
    cash=v["cash_close"]-v["balance_sheet_cash"]
    residuals={"balance_sheet":balance,"cash_flow_bridge":flow,"cash_agreement":cash}
    return {"pass":all(abs(x)<=v["tolerance"] for x in residuals.values()),"residuals":residuals,"tolerance":v["tolerance"],"limitation":"Arithmetic consistency, not audit assurance; align cash definitions, restricted cash and consolidation first."}

def datestr(v):
    if not isinstance(v,str): raise ValueError("Expected date string")
    d=dt.date.fromisoformat(v)
    if v!=d.isoformat(): raise ValueError("Expected YYYY-MM-DD")
    return d

def validate_ledger(rows,as_of):
    cutoff=datestr(as_of)
    if not isinstance(rows,list) or not rows: return ["Ledger must be a nonempty array"]
    errs=[]
    observed={}
    required={"metric","issuer","security","currency","period_start","period_end","available_date","source_url","unit","value","status","as_of"}
    statuses={"verified","candidate","estimate","missing","conflict"}
    for i,r in enumerate(rows):
        label=f"row {i+1}"
        if not isinstance(r,dict) or not required<=r.keys():
            errs.append(f"{label}: missing required fields"); continue
        if r["status"] not in statuses:
            errs.append(f"{label}: invalid status");continue
        if r["as_of"]!=as_of: errs.append(f"{label}: as_of mismatch")
        for k in ("metric","issuer","security","currency","unit"):
            if not isinstance(r[k],str) or not r[k].strip(): errs.append(f"{label}: absent {k}")
        try:
            end=datestr(r["period_end"]) if r["period_end"] is not None else None
            start=datestr(r["period_start"]) if r["period_start"] is not None else None
            available=datestr(r["available_date"]) if r["available_date"] is not None else None
            if start and end and start>end: errs.append(f"{label}: reversed period")
            if available and available>cutoff: errs.append(f"{label}: available after as_of")
            if r["status"] in ("verified","candidate") and (not end or end>cutoff or not available or available<end):
                errs.append(f"{label}: observed fact lacks valid period/availability")
        except (ValueError,TypeError): errs.append(f"{label}: invalid ISO date")
        if r["status"] in ("missing","conflict"):
            if r["value"] is not None: errs.append(f"{label}: missing/conflicting numeric result must be null")
        else:
            try: finite(r["value"])
            except ValueError: errs.append(f"{label}: non-finite numeric value")
            if r["status"]=="verified" or r["status"]=="candidate":
                try:
                    u=urlparse(r["source_url"])
                    if u.scheme!="https" or not u.hostname or u.username or u.password: raise ValueError
                except (ValueError,TypeError,AttributeError): errs.append(f"{label}: original HTTPS source URL required")
        if r["status"]=="estimate" and not r.get("assumption"): errs.append(f"{label}: estimate requires assumption")
        if r["status"]=="verified":
            try:
                key=tuple(r[k] for k in ("metric","issuer","security","currency","unit","period_start","period_end"))
                value=finite(r["value"])
                if key in observed and observed[key]!=value:
                    errs.append(f"{label}: conflicting verified values for same metric/security/period; resolve or mark conflict")
                observed[key]=value
            except (ValueError,TypeError): pass
    return errs

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=["dcf","reconcile","ledger"]);p.add_argument("input");p.add_argument("--as-of")
    a=p.parse_args()
    try:
        inp=json.loads(Path(a.input).read_text(encoding="utf-8"))
        if a.mode=="dcf": result=dcf(inp); ok=True
        elif a.mode=="reconcile": result=reconcile(inp);ok=result["pass"]
        else:
            if not a.as_of: raise ValueError("ledger requires --as-of YYYY-MM-DD")
            errors=validate_ledger(inp,a.as_of);ok=not errors
            result={"pass":ok,"errors":errors,"limitation":"Structural validation only; inspect source correctness and economic assumptions independently."}
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 0 if ok else 2
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as e:
        print(f"Invalid or insufficient inputs: {e}",file=sys.stderr);return 2
if __name__=="__main__": raise SystemExit(main())
