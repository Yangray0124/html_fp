"""Download individual-stock margin/short-sale data via FinMind's FREE v4 API.

Uses 50 IDs from local course ZIP. Needs network, optionally set FINMIND_TOKEN
in environment (NEVER paste a token into a repo or shared chat). FinMind's
free tier and data use licensing must be respected.

python scripts/fetch_finmind_margin.py --zip fin_pred_data.zip \
  --out data/local_external/finmind_margin.csv

Keeps raw external CSV local (data/local_external is in .gitignore).
"""
from __future__ import annotations
import argparse, json, os, time, zipfile
from pathlib import Path
import pandas as pd
import requests

API="https://api.finmindtrade.com/api/v4/data"
NEEDED=["date","stock_id","MarginPurchaseTodayBalance",
        "MarginPurchaseYesterdayBalance","ShortSaleTodayBalance",
        "ShortSaleYesterdayBalance"]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--out",type=Path,
        default=Path("data/local_external/finmind_margin.csv"))
    p.add_argument("--start",default="2020-01-01")
    p.add_argument("--end",default="2026-06-01")
    p.add_argument("--sleep",type=float,default=.3)
    a=p.parse_args();a.out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.zip) as z:
        codes=[str(c) for c in json.loads(z.read("data/info.json"))["Top50@Y"]]
    session=requests.Session()
    session.headers["User-Agent"]="html_fp_research/1.0"
    token=os.environ.get("FINMIND_TOKEN")
    if token:session.headers["Authorization"]="Bearer "+token
    parts=[]
    for i,code in enumerate(codes,1):
        params={"dataset":"TaiwanStockMarginPurchaseShortSale",
                "data_id":code,"start_date":a.start,"end_date":a.end}
        for attempt in range(3):
            try:
                response=session.get(API,params=params,timeout=60)
                response.raise_for_status()
                body=response.json()
                if body.get("status") not in (200,"200",None) or "data" not in body:
                    raise RuntimeError(f"FinMind error for {code}: {body.get('msg')}")
                part=pd.DataFrame(body["data"])
                if part.empty:
                    raise RuntimeError(f"Empty response for {code}; check account and range")
                if not set(NEEDED)<=set(part):
                    raise RuntimeError(f"Unexpected FinMind schema for {code}: {list(part)}")
                parts.append(part[NEEDED].copy())
                break
            except (requests.RequestException,ValueError) as exc:
                if attempt==2:raise RuntimeError(f"Could not download {code}: {exc}") from exc
                time.sleep(2**attempt)
        print(f"{i}/{len(codes)} {code}: {len(parts[-1])} rows",flush=True)
        time.sleep(a.sleep)
    out=pd.concat(parts,ignore_index=True)
    if out.duplicated(["date","stock_id"]).any():
        raise ValueError("FinMind returned duplicate stock-days")
    out.sort_values(["stock_id","date"]).to_csv(a.out,index=False,encoding="utf-8-sig")
    print(f"Saved {len(out)} stock-days to {a.out}. Keep source data private.")

if __name__=="__main__":
    main()
