"""E3.0 — Institutional-flow / TX-OI feature ablation and smoother nonlinearity.

Example:
  python experiments/e3_0_chip_spline_ablation.py --zip fin_pred_data.zip

Uses only source fields already contained in the user's course ZIP.
NO historical Taiwan index futures NIGHT prices or FinMind margin data
were downloaded for this experiment. These remain future E3.1 inputs.

All Taiwan-stock flow, shareholding and TX_OI fields are shifted by one
stock trading day; overnight US Global fields use the course's date labels
(which appear already aligned on checked dates). Full publication timestamps
and missing holidays need a separate audit.

Seven expanding-window validation periods through 2026 May only.
2026 Jun-Aug was already opened elsewhere and is NOT evaluated here.
"""
from __future__ import annotations
import argparse, io, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, PolynomialFeatures, SplineTransformer
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import log_loss
from threadpoolctl import threadpool_limits

FOLDS=[
    ("2023H1","2023-01-01","2023-07-01"),
    ("2023H2","2023-07-01","2024-01-01"),
    ("2024H1","2024-01-01","2024-07-01"),
    ("2024H2","2024-07-01","2025-01-01"),
    ("2025H1","2025-01-01","2025-07-01"),
    ("2025H2","2025-07-01","2026-01-01"),
    ("2026JanMay","2026-01-01","2026-06-01"),
]
GLOBAL2=["us_nasdaq","us_vix_delta"]
STOCK=["prev_intraday","prev_overnight"]
FLOWS=["foreign_net_to_volume","trust_net_to_volume","dealer_net_to_volume",
       "foreign_hold_delta","foreign_hold_level"]
TX_OI=["prev_tx_oi_change"]
ALL=GLOBAL2+STOCK+FLOWS+TX_OI
FEATURES={
    "global2_linear":GLOBAL2,
    "global2_deg4":GLOBAL2,
    "global2_plus_stock":GLOBAL2+STOCK,
    "global2_plus_flow":GLOBAL2+FLOWS,
    "global2_stock_flow":GLOBAL2+STOCK+FLOWS,
    "all_plus_tx_oi":ALL,
    "all_targeted_nonlin":ALL+["nasdaq_sq","vix_abs","nasdaq_x_prev_intraday",
        "nasdaq_x_foreign_net","vix_x_foreign_net","foreign_net_abs"],
    "all_shallow_hgbt":ALL,
    "global2_spline":GLOBAL2,
    "global2_flow_spline":GLOBAL2+FLOWS,
    "global2_flow_signquad":GLOBAL2+FLOWS+
        ["nasdaq_signquad","vix_signquad","nasdaq_x_foreign_net"],
}
COLS={
    "foreign_net":"institutional_investors_trading_summary:外陸資買賣超股數(不含外資自營商)",
    "trust_net":"institutional_investors_trading_summary:投信買賣超股數",
    "dealer_net_a":"institutional_investors_trading_summary:自營商買賣超股數(自行買賣)",
    "dealer_net_b":"institutional_investors_trading_summary:自營商買賣超股數(避險)",
    "foreign_share":"foreign_investors_shareholding:全體外資及陸資持股比率",
    "volume":"price:成交股數",
}

def safe_ratio(net, volume):
    ratio=net.astype(float)/volume.astype(float).where(volume>0,np.nan)
    return ratio.clip(-5,5)

def load_data(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        codes=[str(x) for x in json.loads(z.read("data/info.json"))["Top50@Y"]]
        g=pd.read_csv(io.BytesIO(z.read("data/global/global_data.csv")),
                      parse_dates=["date"]).sort_values("date")
        g["us_nasdaq"]=g["^IXIC"].pct_change(fill_method=None)
        g["us_vix_delta"]=g["^VIX"].diff()
        g["tx_oi_change"]=g["TX_OI"].pct_change(fill_method=None)
        parts=[]
        for code in codes:
            d=pd.read_csv(io.BytesIO(z.read(f"data/market/{code}.csv")),
                          parse_dates=["date"]).sort_values("date")
            o=d["etl:adj_open"].astype(float)
            c=d["etl:adj_close"].astype(float)
            d["prev_intraday"]=(c/o-1).shift(1)
            d["prev_overnight"]=(o/c.shift(1)-1).shift(1)
            d["realized_return"]=c/o-1
            volume=d[COLS["volume"]]
            for col in ("foreign_net","trust_net"):
                d[col+"_to_volume"]=safe_ratio(d[COLS[col]],volume).shift(1)
            d["dealer_net_to_volume"]=safe_ratio(
                d[COLS["dealer_net_a"]]+d[COLS["dealer_net_b"]],volume).shift(1)
            d["foreign_hold_delta"]=d[COLS["foreign_share"]].diff().shift(1)
            d["foreign_hold_level"]=d[COLS["foreign_share"]].shift(1)
            d=d.merge(g[["date","us_nasdaq","us_vix_delta","tx_oi_change"]],
                      on="date",how="left").sort_values("date")
            # TX_OI is a daily end-of-session observation, not night TX price.
            d["prev_tx_oi_change"]=d["tx_oi_change"].shift(1)
            d["nasdaq_signquad"]=d.us_nasdaq*d.us_nasdaq.abs()
            d["vix_signquad"]=d.us_vix_delta*d.us_vix_delta.abs()
            d["nasdaq_sq"]=d.us_nasdaq*d.us_nasdaq
            d["vix_abs"]=d.us_vix_delta.abs()
            d["nasdaq_x_prev_intraday"]=d.us_nasdaq*d.prev_intraday
            d["nasdaq_x_foreign_net"]=d.us_nasdaq*d.foreign_net_to_volume
            d["vix_x_foreign_net"]=d.us_vix_delta*d.foreign_net_to_volume
            d["foreign_net_abs"]=d.foreign_net_to_volume.abs()
            d["stock_id"]=code
            cols=list(dict.fromkeys(sum(FEATURES.values(),[])))
            parts.append(d[["date","stock_id","y","realized_return"]+cols])
    df=pd.concat(parts,ignore_index=True)
    df=df[df.date<"2026-06-01"].sort_values(["date","stock_id"]).reset_index(drop=True)
    for col in set(sum(FEATURES.values(),[])):
        df[col]=df[col].replace([np.inf,-np.inf],np.nan)
    assert df.date.max()<pd.Timestamp("2026-06-01")
    return df

def build(name):
    if name.endswith("spline"):
        n=len(FEATURES[name])
        return Pipeline([
          ("imp",SimpleImputer(strategy="median")),
          ("input_scale",StandardScaler()),
          ("spline_select",ColumnTransformer([
             ("global_spline",SplineTransformer(n_knots=4,degree=3,
                  include_bias=False,extrapolation="linear"),[0,1]),
             ("other","passthrough",list(range(2,n)))],sparse_threshold=0)),
          ("scale_basis",StandardScaler()),
          ("lr",LogisticRegression(C=.1,max_iter=700))
        ])
    if name=="all_shallow_hgbt":
        return Pipeline([
          ("imp",SimpleImputer(strategy="median")),
          ("hgb",HistGradientBoostingClassifier(max_iter=90,learning_rate=.05,
              max_leaf_nodes=7,max_depth=3,min_samples_leaf=250,
              l2_regularization=10,early_stopping=False,random_state=42))
        ])
    if name=="global2_deg4":
        return Pipeline([
          ("imp",SimpleImputer(strategy="median")),
          ("std",StandardScaler()),
          ("poly",PolynomialFeatures(degree=4,include_bias=False)),
          ("std2",StandardScaler()),
          ("lr",LogisticRegression(C=.1,max_iter=700))
        ])
    return Pipeline([
        ("imp",SimpleImputer(strategy="median")),
        ("std",StandardScaler()),
        ("lr",LogisticRegression(C=.1,max_iter=700))
    ])

def evaluate(data):
    rows=[]
    daily=[]
    with threadpool_limits(limits=2):
      for variant,features in FEATURES.items():
        for fold,start,end in FOLDS:
            train=data[data.date<start]
            val=data[(data.date>=start)&(data.date<end)]
            assert train.date.max()<val.date.min()
            clf=build(variant)
            clf.fit(train[features],train.y)
            prob=clf.predict_proba(val[features])[:,1]
            y=val.y.to_numpy(int)
            ret=val.realized_return.to_numpy(float)
            position=np.where(prob>=.5,1,-1)
            rows.append(dict(
                variant=variant,fold=fold,n_train=len(train),n_val=len(val),
                days=val.date.nunique(),ce=log_loss(y,prob,labels=[0,1]),
                ar=float(np.mean(position*ret)),down_ar=float(-ret.mean()),
                accuracy=float(np.mean((prob>=.5)==y)),
                pred_up=float(np.mean(prob>=.5)),avg_p=float(prob.mean()),
                uplift=float(np.mean(position*ret)+ret.mean())))
            day=pd.DataFrame({"date":val.date,"ar":position*ret,
                              "down_ar":-ret})
            day=day.groupby("date")[["ar","down_ar"]].mean().reset_index()
            day["variant"]=variant
            day["fold"]=fold
            daily.append(day)
            print(variant,fold,"CE",round(rows[-1]["ce"],6),
                  "AR%",round(rows[-1]["ar"]*100,4),flush=True)
    return pd.DataFrame(rows),pd.concat(daily,ignore_index=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--outdir",type=Path,default=Path("results/E3.0"))
    a=p.parse_args()
    a.outdir.mkdir(parents=True,exist_ok=True)
    data=load_data(a.zip)
    folds,daily=evaluate(data)
    folds.to_csv(a.outdir/"fold_metrics.csv",index=False)
    summary=folds.groupby("variant",sort=False).agg(
        mean_ce=("ce","mean"),mean_ar=("ar","mean"),
        mean_accuracy=("accuracy","mean"),mean_pred_up=("pred_up","mean"),
        mean_uplift=("uplift","mean"),
        wins_vs_down=("uplift",lambda x:int((x>1e-12).sum())),
        folds=("fold","count"),n_stockdays=("n_val","sum")).reset_index()
    summary=summary.sort_values("mean_ce")
    summary.to_csv(a.outdir/"candidate_summary.csv",index=False)
    # Per-day, per-model derived data left local, never uploaded automatically.
    daily.to_csv(a.outdir/"local_daily_validation.csv",index=False)
    data[list(set(sum(FEATURES.values(),[])))].isna().mean().to_csv(
        a.outdir/"missingness.csv",header=["missing_fraction"])
    (a.outdir/"config.json").write_text(json.dumps({
        "experiment":"E3.0",
        "data":"course ZIP fields only; not fetched external night TX/margin",
        "features":FEATURES,
        "folds":FOLDS,
        "model_C":0.1,"decision_threshold":0.5,
        "eval":"7 expanding windows through May 2026",
        "excluded":"opened 2026 Jun-Aug historical Test",
        "warnings":["all predictor imputations/scalings/splines fitted on TRAIN only",
                    "market source timestamps & full holiday alignment not verified",
                    "daily net institutional data lag one stock trading day",
                    "TX_OI is not Taiwan futures night price",
                    "50 stocks on the same date are correlated"]
    },indent=2,ensure_ascii=False),encoding="utf-8")
    print(summary.to_string(index=False))

if __name__=="__main__":
    main()
