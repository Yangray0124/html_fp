"""E0.4: random binary prediction controls on the already-opened 64-day slice.

Usage:
  python experiments/e0_4_random_prediction.py --zip /path/to/fin_pred_data.zip

Two nulls (100,000 iterations each, seeded):
  iid_stock: every stock-day randomly UP or DOWN with p=.5;
  shared_day: one random UP/DOWN each Taiwan trading day for all 50 stocks.
This is NOT a full 84-day Phase-1 evaluation; no model fitting / tuning.
"""
from __future__ import annotations
import argparse,io,json,zipfile
from pathlib import Path
import numpy as np,pandas as pd

def load(path):
    with zipfile.ZipFile(path) as z:
        ids=[str(v) for v in json.loads(z.read("data/info.json"))["Top50@Y"]]
        frames=[]
        for sid in ids:
            d=pd.read_csv(io.BytesIO(z.read(f"data/market/{sid}.csv")),
                usecols=["date","etl:adj_open","etl:adj_close","y"],
                parse_dates=["date"]).sort_values("date")
            d["yesterday_prediction"]=d.y.shift(1)
            d=d[(d.date>="2026-06-01")&(d.date<="2026-08-31")].copy()
            d["stock_id"]=sid
            d["return"]=d["etl:adj_close"]/d["etl:adj_open"]-1
            frames.append(d)
    data=pd.concat(frames).sort_values(["date","stock_id"]).reset_index(drop=True)
    assert len(data)==3200 and data.date.nunique()==64
    assert data.groupby("date").size().eq(50).all()
    return data

def simulate(returns,y,draws,mode,seed):
    rng=np.random.default_rng(seed);n=returns.size;d=returns.shape[0]
    ar=np.empty(draws);acc=np.empty(draws)
    flat=returns.ravel().astype(np.float32)
    truth=y.ravel().astype(np.float32)
    for i in range(0,draws,2000):
        batch=min(2000,draws-i)
        if mode=="iid_stock":
            p=rng.integers(0,2,size=(batch,n),dtype=np.int8)
        else:
            one=rng.integers(0,2,size=(batch,d,1),dtype=np.int8)
            p=np.broadcast_to(one,(batch,d,50)).reshape(batch,-1)
        ar[i:i+batch]=((2*p.astype(np.float32)-1)@flat)/n
        acc[i:i+batch]=(p==truth).mean(axis=1)
    return ar,acc

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--out",type=Path,default=Path("results/E0.4"))
    p.add_argument("--draws",type=int,default=100000)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    df=load(a.zip)
    r=df["return"].to_numpy().reshape(64,50)
    y=df.y.to_numpy(dtype=np.int8).reshape(64,50)
    yesterday=np.mean((2*df.yesterday_prediction.to_numpy()-1)*df["return"].to_numpy())
    down=-float(r.mean())
    rows=[]
    for mode,seed in [("iid_stock",20261111),("shared_day",20261112)]:
        ar,acc=simulate(r,y,a.draws,mode,seed)
        lo,med,hi=np.quantile(ar,[.025,.5,.975])
        rows.append(dict(strategy=mode,draws=a.draws,mean_AR_pct=100*ar.mean(),
            std_AR_pct=100*ar.std(ddof=1),AR_p2_5_pct=100*lo,
            AR_median_pct=100*med,AR_p97_5_pct=100*hi,
            accuracy_mean_pct=100*acc.mean(),
            P_exceed_yesterday=float(np.mean(ar>=yesterday)),
            P_exceed_always_down=float(np.mean(ar>=down))))
    pd.DataFrame(rows).to_csv(a.out/"summary.csv",index=False)
    (a.out/"notes.json").write_text(json.dumps({
        "period":"2026-06-01–2026-08-31; 64 days x 50 stocks",
        "official_phase1":"84 trading days; remaining 20 days NOT evaluated",
        "status":"historical interval previously opened in E0.1 and E3.2",
        "simulation":"binary P(UP)=0.5; no training; 100,000 independent simulations per mechanism",
        "seed_iid":20261111,"seed_day_shared":20261112,
        "baseline_E0_1_AR":float(yesterday),"baseline_AlwaysDown_AR":down,
        "warning":"Monte Carlo ranges conditional on fixed realized stock returns, not generalization CIs"
    },ensure_ascii=False,indent=2),encoding="utf-8")
    print(pd.DataFrame(rows).to_string(index=False))
if __name__=="__main__":main()
