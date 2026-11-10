"""E1.4: compact pre-open feature basis ablation (4 variables, max 14 terms).

Re-run from repo root:
  python experiments/e1_4_reduced_quadratic.py --zip fin_pred_data.zip

Seven expanding-window validation folds, 2023 H1 - 2026 May; ALL labels
from 2026 Jun-Aug excluded at read time (previously opened in E0/E2).
Fixed logistic C=0.1, threshold=.5; train-only imputation/scaling.
Global values are teacher's already Taiwan-date-aligned U.S. nightly closes
on tested dates. Audit all publication timestamps/holidays before live use.
"""
from __future__ import annotations
import argparse, io, json, zipfile
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.base import BaseEstimator,TransformerMixin
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import log_loss

FOLDS=[("2023H1","2023-01-01","2023-07-01"),
       ("2023H2","2023-07-01","2024-01-01"),
       ("2024H1","2024-01-01","2024-07-01"),
       ("2024H2","2024-07-01","2025-01-01"),
       ("2025H1","2025-01-01","2025-07-01"),
       ("2025H2","2025-07-01","2026-01-01"),
       ("2026JanMay","2026-01-01","2026-06-01")]
FOUR=["us_nasdaq","us_vix_delta","prev_intraday","prev_overnight"]
SPECS=[
 ("legacy_extra_lag_linear",["old_nasdaq","old_vix_delta","prev_intraday","prev_overnight"],"linear"),
 ("corrected_global2_linear",FOUR[:2],"linear"),
 ("corrected_global2_poly2",FOUR[:2],"poly2"),
 ("corrected_four_linear",FOUR,"linear"),
 ("corrected_four_global_sq",FOUR,"global_sq"),
 ("corrected_four_gap_proxy_sq",FOUR,"gap_proxy"),
 ("corrected_four_poly2",FOUR,"poly2")
]

class Basis(BaseEstimator,TransformerMixin):
    def __init__(self,kind="linear"):self.kind=kind
    def fit(self,X,y=None):return self
    def transform(self,X):
        z=np.asarray(X,dtype=float)
        if self.kind=="linear":return z
        if self.kind=="global_sq":return np.c_[z,z[:,0]**2,z[:,1]**2]
        if self.kind=="gap_proxy":return np.c_[z,z[:,0]**2,z[:,3]**2,z[:,0]*z[:,3]]
        if self.kind=="poly2":
            return np.c_[z,np.stack([z[:,i]*z[:,j]
                   for i in range(z.shape[1]) for j in range(i,z.shape[1])],axis=1)]
        raise ValueError(self.kind)

def load_data(path):
    with zipfile.ZipFile(path) as z:
        stocks=[str(x) for x in json.loads(z.read("data/info.json"))["Top50@Y"]]
        g=pd.read_csv(io.BytesIO(z.read("data/global/global_data.csv")),
                      parse_dates=["date"]).sort_values("date")
        g["us_nasdaq"]=g["^IXIC"].pct_change(fill_method=None)
        g["us_vix_delta"]=g["^VIX"].diff()
        parts=[]
        for code in stocks:
            d=pd.read_csv(io.BytesIO(z.read(f"data/market/{code}.csv")),
                          parse_dates=["date"]).sort_values("date").copy()
            c=d["etl:adj_close"];o=d["etl:adj_open"]
            d["prev_intraday"]=(c/o-1).shift(1)
            d["prev_overnight"]=(o/c.shift(1)-1).shift(1)
            d["realized_return"]=c/o-1
            d=d.merge(g[["date","us_nasdaq","us_vix_delta"]],
                      on="date",how="left").sort_values("date")
            d["old_nasdaq"]=d.us_nasdaq.shift(1)
            d["old_vix_delta"]=d.us_vix_delta.shift(1)
            d["stock_id"]=code
            parts.append(d[["date","stock_id","y","realized_return"]+
                           FOUR+["old_nasdaq","old_vix_delta"]])
    data=pd.concat(parts,ignore_index=True)
    data=data[data.date<"2026-06-01"].copy() # NEVER access opened test labels
    for col in FOUR+["old_nasdaq","old_vix_delta"]:
        data[col]=data[col].replace([np.inf,-np.inf],np.nan)
    return data.sort_values(["date","stock_id"]).reset_index(drop=True)

def model(kind):
    return Pipeline([("imputer",SimpleImputer(strategy="median")),
      ("scale_input",StandardScaler()),("basis",Basis(kind)),
      ("scale_basis",StandardScaler()),
      ("lr",LogisticRegression(C=.1,max_iter=1000,random_state=42))])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--outdir",type=Path,default=Path("results/E1.4"))
    a=p.parse_args();a.outdir.mkdir(parents=True,exist_ok=True)
    data=load_data(a.zip)
    rows=[]
    for name,features,basis in SPECS:
        for label,start,end in FOLDS:
            train=data[data.date<start];val=data[(data.date>=start)&(data.date<end)]
            assert train.date.max()<val.date.min()
            m=model(basis);m.fit(train[features],train.y)
            p_up=m.predict_proba(val[features])[:,1]
            y=val.y.to_numpy(dtype=int)
            r=val.realized_return.to_numpy(dtype=float)
            pred=(p_up>=.5).astype(int)
            rows.append(dict(variant=name,fold=label,train_rows=len(train),
                val_rows=len(val),num_terms=m.named_steps["basis"].transform(
                    np.zeros((1,len(features)))).shape[1],
                ce=log_loss(y,p_up,labels=[0,1]),accuracy=np.mean(pred==y),
                ar=np.mean((2*pred-1)*r),always_down_ar=-np.mean(r),
                predicted_up=np.mean(pred),beats_down=np.mean(2*pred*r)>0))
    folds=pd.DataFrame(rows);folds.to_csv(a.outdir/"walk_forward_folds.csv",index=False)
    summary=folds.groupby("variant",sort=False).agg(
      mean_ce=("ce","mean"),mean_ar=("ar","mean"),
      mean_down_ar=("always_down_ar","mean"),
      mean_up_fraction=("predicted_up","mean"),
      mean_accuracy=("accuracy","mean"),
      wins_vs_down=("beats_down","sum"),
      folds=("fold","count"),n_features=("num_terms","max")).reset_index()
    summary.sort_values("mean_ce").to_csv(a.outdir/"candidate_summary.csv",index=False)
    # NASDAQ deciles are grouped by DISTINCT DATE, not 50 independent US returns.
    history=data[data.date<"2026-01-01"].dropna(
         subset=["us_nasdaq","realized_return","y"])
    us=history[["date","us_nasdaq"]].drop_duplicates("date")
    us["decile"]=pd.qcut(us.us_nasdaq,10,labels=False,duplicates="drop")+1
    b=history.merge(us[["date","decile"]],on="date")
    daily=b.groupby(["date","decile"]).agg(
       mean_r=("realized_return","mean"),mean_up=("y","mean")).reset_index()
    decile=daily.groupby("decile").agg(
       days=("date","nunique"),mean_intraday=("mean_r","mean"),
       mean_up_rate=("mean_up","mean")).reset_index()
    decile.to_csv(a.outdir/"nasdaq_decile_intraday_2020_2025.csv",index=False)
    (a.outdir/"config.json").write_text(json.dumps({
      "experiment":"E1.4","fixed_C":.1,"threshold":.5,
      "features":FOUR,"variants":SPECS,
      "selection":"no test-based tuning; compare seven historical expanding folds",
      "global_date_warning":"only sample alignment verified; check full 09:00 availability",
      "reserved_test":"2026 Jun-Aug excluded before analysis",
      "no_current_open":"today's actual Open is unavailable before Phase2 09:00"
    },indent=2),encoding="utf8")
    print(summary.sort_values("mean_ce").to_string(index=False))
if __name__=="__main__":main()
