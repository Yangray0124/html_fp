"""E4.0: predict open-to-close RETURN, then convert its sign to binary UP/DOWN.

    python experiments/e4_0_return_regression.py --zip fin_pred_data.zip

Same seven expanding chronological folds as E1.4/E3.0 (2023H1–2026May).
All predictors are from the course ZIP, with stock-specific columns
shifted at least one stock trading session. No newly downloaded data.
NO evaluation or training on the previously opened 2026 June-Aug test.
Historical US source market time stamps/holidays still need a full audit.
"""
from __future__ import annotations
import argparse, io, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from lightgbm import LGBMRegressor
from threadpoolctl import threadpool_limits
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, SplineTransformer
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge, HuberRegressor, LogisticRegression
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import log_loss

FOLDS=[("2023H1","2023-01-01","2023-07-01"),
       ("2023H2","2023-07-01","2024-01-01"),
       ("2024H1","2024-01-01","2024-07-01"),
       ("2024H2","2024-07-01","2025-01-01"),
       ("2025H1","2025-01-01","2025-07-01"),
       ("2025H2","2025-07-01","2026-01-01"),
       ("2026JanMay","2026-01-01","2026-06-01")]
GLOBAL=["us_nasdaq","us_vix_delta"]
STOCK=["prev_intraday","prev_overnight"]
FLOW=["foreign_net_to_volume","trust_net_to_volume","dealer_net_to_volume",
      "foreign_hold_delta","foreign_hold_level"]
CORE=GLOBAL+STOCK+FLOW
EXT=CORE+["prev_tx_oi_change","prev_intraday_ma5","prev_cc_vol20",
          "prev_volume_ratio20","prev_cc_momentum5"]
COL={
 "foreign":"institutional_investors_trading_summary:外陸資買賣超股數(不含外資自營商)",
 "trust":"institutional_investors_trading_summary:投信買賣超股數",
 "dealer_a":"institutional_investors_trading_summary:自營商買賣超股數(自行買賣)",
 "dealer_b":"institutional_investors_trading_summary:自營商買賣超股數(避險)",
 "hold":"foreign_investors_shareholding:全體外資及陸資持股比率",
 "vol":"price:成交股數",
}
# Predeclared alternatives: no search on already-opened June-Aug.
SPECS={
 "class_global2_logistic":("classification",GLOBAL),
 "class_global2_flow_spline":("classification_spline",GLOBAL+FLOW),
 "return_global2_ridge":("ridge",GLOBAL),
 "return_global2_flow_ridge":("ridge",GLOBAL+FLOW),
 "return_global2_flow_spline_ridge":("ridge_spline",GLOBAL+FLOW),
 "return_core_ridge":("ridge",CORE),
 "return_core_huber":("huber",CORE),
 "return_global2_huber_lgbm":("huber_lgbm",GLOBAL),
 "return_core_huber_lgbm":("huber_lgbm",CORE),
 "return_extended_lgbm":("lgbm",EXT),
 "return_extended_huber_lgbm":("huber_lgbm",EXT),
 "return_extended_winsor_lgbm":("winsor_lgbm",EXT),
 "return_extended_hgbr":("hgbr",EXT),
}

def ratio(x,vol):
    return (x.astype(float)/vol.astype(float).where(vol>0,np.nan)).clip(-5,5)

def load_data(path):
    with zipfile.ZipFile(path) as z:
        ids=list(map(str,json.loads(z.read("data/info.json"))["Top50@Y"]))
        g=pd.read_csv(io.BytesIO(z.read("data/global/global_data.csv")),
                      parse_dates=["date"]).sort_values("date")
        g["us_nasdaq"]=g["^IXIC"].pct_change(fill_method=None)
        g["us_vix_delta"]=g["^VIX"].diff()
        g["tx_oi_change"]=g["TX_OI"].pct_change(fill_method=None)
        parts=[]
        for stock_id in ids:
            d=pd.read_csv(io.BytesIO(z.read("data/market/"+stock_id+".csv")),
                          parse_dates=["date"]).sort_values("date").copy()
            o=d["etl:adj_open"].astype(float)
            c=d["etl:adj_close"].astype(float)
            v=d[COL["vol"]].astype(float)
            r=c/o-1
            cc=c.pct_change(fill_method=None)
            d["realized_return"]=r
            d["prev_intraday"]=r.shift(1)
            d["prev_overnight"]=(o/c.shift(1)-1).shift(1)
            d["foreign_net_to_volume"]=ratio(d[COL["foreign"]],v).shift(1)
            d["trust_net_to_volume"]=ratio(d[COL["trust"]],v).shift(1)
            d["dealer_net_to_volume"]=ratio(d[COL["dealer_a"]]+d[COL["dealer_b"]],v).shift(1)
            d["foreign_hold_delta"]=d[COL["hold"]].diff().shift(1)
            d["foreign_hold_level"]=d[COL["hold"]].shift(1)
            d["prev_intraday_ma5"]=r.rolling(5,min_periods=5).mean().shift(1)
            d["prev_cc_vol20"]=cc.rolling(20,min_periods=20).std().shift(1)
            d["prev_volume_ratio20"]=(v/v.rolling(20,min_periods=20).mean()).shift(1)
            d["prev_cc_momentum5"]=(c/c.shift(5)-1).shift(1)
            d=d.merge(g[["date","us_nasdaq","us_vix_delta","tx_oi_change"]],
                      on="date",how="left").sort_values("date")
            d["prev_tx_oi_change"]=d.tx_oi_change.shift(1)
            d["stock_id"]=stock_id
            parts.append(d[["date","stock_id","y","realized_return"]+EXT])
    data=pd.concat(parts,ignore_index=True)
    data=data[data.date<"2026-06-01"].sort_values(["date","stock_id"]).reset_index(drop=True)
    for col in EXT:data[col]=data[col].replace([np.inf,-np.inf],np.nan)
    assert len(ids)==50 and len(data)==77674 and data.date.max()<pd.Timestamp("2026-06-01")
    assert (data.y==(data.realized_return>0).astype(int)).all()
    return data

def spline(n):
    return ColumnTransformer([
      ("global",SplineTransformer(n_knots=4,degree=3,
          include_bias=False,extrapolation="linear"),[0,1]),
      ("other","passthrough",list(range(2,n)))],sparse_threshold=0)

def make_model(kind,n):
    if kind.startswith("classification"):
        steps=[("impute",SimpleImputer(strategy="median")),
               ("scale",StandardScaler())]
        if kind=="classification_spline":
            steps.extend([("spline",spline(n)),("rescale",StandardScaler())])
        steps.append(("model",LogisticRegression(C=.1,max_iter=700)))
        return Pipeline(steps)
    if kind in ("ridge","ridge_spline","huber"):
        steps=[("impute",SimpleImputer(strategy="median")),
               ("scale",StandardScaler())]
        if kind=="ridge_spline":
            steps.extend([("spline",spline(n)),("rescale",StandardScaler())])
        reg=(HuberRegressor(alpha=100,epsilon=1.35,max_iter=160,tol=1e-4)
             if kind=="huber" else Ridge(alpha=100.0))
        return Pipeline(steps+[("model",reg)])
    if kind=="hgbr":
        return Pipeline([
          ("impute",SimpleImputer(strategy="median")),
          ("model",HistGradientBoostingRegressor(loss="squared_error",
            max_iter=100,learning_rate=.04,max_leaf_nodes=7,max_depth=3,
            min_samples_leaf=250,l2_regularization=10,
            early_stopping=False,random_state=42))])
    return Pipeline([
      ("impute",SimpleImputer(strategy="median")),
      ("model",LGBMRegressor(objective="huber" if kind=="huber_lgbm" else "regression",
          alpha=.9,n_estimators=120,num_leaves=7,max_depth=3,
          min_child_samples=250,learning_rate=.04,reg_lambda=100,
          colsample_bytree=.8,random_state=42,n_jobs=2,verbosity=-1))])

def run(data,outdir):
    outdir.mkdir(parents=True,exist_ok=True)
    records=[]
    by_date=[]
    calibrations=[]
    with threadpool_limits(limits=2,user_api="blas"):
      for variant,(kind,cols) in SPECS.items():
        for fold,beg,end in FOLDS:
            tr=data[data.date<beg]
            va=data[(data.date>=beg)&(data.date<end)]
            assert tr.date.max()<va.date.min()
            model=make_model(kind,len(cols))
            if kind.startswith("classification"):
                model.fit(tr[cols],tr.y)
                output=model.predict_proba(va[cols])[:,1]
                direction=(output>=.5).astype(int)
                rmse=mae=float("nan")
                ce=log_loss(va.y,output,labels=[0,1])
            else:
                target=tr.realized_return.to_numpy()*100  # percentage points
                if kind=="winsor_lgbm":
                    lo,hi=np.quantile(target,[.005,.995])
                    target=np.clip(target,lo,hi) # train only
                model.fit(tr[cols],target)
                output=model.predict(va[cols])/100.
                direction=(output>0).astype(int)
                actual=va.realized_return.to_numpy()
                rmse=float(np.sqrt(np.mean((output-actual)**2)))
                mae=float(np.mean(np.abs(output-actual)))
                ce=float("nan")
                q=pd.qcut(output,10,labels=False,duplicates="drop")
                cals=pd.DataFrame({"decile":q,"pred":output,"actual":actual})
                cal=cals.groupby("decile").agg(
                    n=("actual","size"),predicted_mean=("pred","mean"),
                    realized_mean=("actual","mean")).reset_index()
                cal["variant"]=variant;cal["fold"]=fold
                calibrations.append(cal)
            r=va.realized_return.to_numpy()
            yest_pred=va.prev_intraday.gt(0).astype(int).to_numpy()
            pnl=(2*direction-1)*r
            yest_pnl=(2*yest_pred-1)*r
            records.append(dict(variant=variant,fold=fold,rows=len(va),days=va.date.nunique(),
                mean_ar=pnl.mean(),down_ar=-r.mean(),yesterday_ar=yest_pnl.mean(),
                accuracy=(direction==va.y.to_numpy()).mean(),up_fraction=direction.mean(),
                rmse=rmse,mae=mae,classification_ce=ce))
            daily=pd.DataFrame({"date":va.date,"ar":pnl,"down":-r,
                                "yesterday":yest_pnl})
            daily=daily.groupby("date")[["ar","down","yesterday"]].mean().reset_index()
            daily["variant"]=variant;daily["fold"]=fold
            by_date.append(daily)
            print(variant,fold,"AR",round(pnl.mean()*100,5),flush=True)
    folds=pd.DataFrame(records)
    folds.to_csv(outdir/"walk_forward_folds.csv",index=False)
    daily=pd.concat(by_date,ignore_index=True)
    daily.to_csv(outdir/"local_daily_validation.csv",index=False)
    pd.concat(calibrations,ignore_index=True).to_csv(
        outdir/"return_calibration_by_fold.csv",index=False)
    summary=folds.groupby("variant",sort=False).agg(
        mean_AR=("mean_ar","mean"),mean_down_AR=("down_ar","mean"),
        mean_yesterday_AR=("yesterday_ar","mean"),
        mean_RMSE=("rmse","mean"),mean_MAE=("mae","mean"),
        mean_accuracy=("accuracy","mean"),mean_up_fraction=("up_fraction","mean"),
        mean_CE=("classification_ce","mean"),
        folds=("fold","count")).reset_index()
    summary["wins_down"]=summary.variant.map({
      v:int((g.mean_ar>g.down_ar).sum())
      for v,g in folds.groupby("variant")})
    summary["wins_yesterday"]=summary.variant.map({
      v:int((g.mean_ar>g.yesterday_ar).sum())
      for v,g in folds.groupby("variant")})
    summary.to_csv(outdir/"summary.csv",index=False)
    for name in ["return_extended_huber_lgbm","return_core_huber_lgbm"]:
        subset=daily[daily.variant==name]
        selected=pd.to_datetime(["2024-08-07","2025-04-08",
                                 "2025-04-11","2025-04-15"])
        for exclude in [False,True]:
            x=subset[~subset.date.isin(selected)] if exclude else subset
            x=x.groupby("fold")[["ar","down","yesterday"]].mean()
            print("event_sensitivity",name,exclude,
                  (x.ar.mean(),x.down.mean(),int((x.ar>x.down).sum())))
    (outdir/"config.json").write_text(json.dumps({
        "experiment":"E4.0","folds":FOLDS,"specs":SPECS,
        "regression_label":"100*(adjusted_close/adjusted_open - 1) for fit; divide model prediction by 100 for scoring",
        "decision":"UP if predicted return >0; for classifier UP if p>=0.5",
        "C_logistic":.1,"ridge_alpha":100,
        "huber_lgbm":{"objective":"huber","alpha":.9,"n_estimators":120,
                      "num_leaves":7,"max_depth":3,"min_child_samples":250,
                      "learning_rate":.04,"reg_lambda":100,"colsample_bytree":.8},
        "cutoff":"2026-06-01 exclusive; NO 2026 Jun-Aug inspected/tested here",
        "data":"Teacher's ZIP only; no external TX night price/margin",
        "warnings":["US market course-date alignment only sample-verified; full 09:00 publishing-time/holiday audit still pending",
                    "same-day stocks correlated, not independent",
                    "Huber objective does not mathematically optimize mean return/AR",
                    "all experiments exploratory across repeatedly inspected development folds"]
    },indent=2,ensure_ascii=False,default=str),encoding="utf-8")
    print(summary.to_string(index=False))
    return summary

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--outdir",type=Path,default=Path("results/E4.0"))
    a=p.parse_args()
    run(load_data(a.zip),a.outdir)

if __name__=="__main__":main()
