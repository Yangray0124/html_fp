"""E1.5: higher-degree polynomial logistic regression on E1.4's 2/4 inputs.

Train-only imputation and standardization; fixed C=0.1, threshold 0.5.
Compare degrees 1–5 on 7 expanding chronological development folds.
Course ZIP already aligns US index closes to Taiwan dates in verified
sample days; all-day source timestamps/holidays still require an audit.
No 2026 Jun-Aug opened-test labels are evaluated or used for tuning.

Re-run from repo root:
  python experiments/e1_5_high_degree_logistic.py --zip fin_pred_data.zip
"""
from __future__ import annotations
import argparse, io, json, zipfile, math, time
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, PolynomialFeatures
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from threadpoolctl import threadpool_limits

FOLDS=[("2023H1","2023-01-01","2023-07-01"),
       ("2023H2","2023-07-01","2024-01-01"),
       ("2024H1","2024-01-01","2024-07-01"),
       ("2024H2","2024-07-01","2025-01-01"),
       ("2025H1","2025-01-01","2025-07-01"),
       ("2025H2","2025-07-01","2026-01-01"),
       ("2026JanMay","2026-01-01","2026-06-01")]
FOUR=["us_nasdaq","us_vix_delta","prev_intraday","prev_overnight"]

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



FEATURE_SETS={"global2":FOUR[:2],"four":FOUR}

def model(degree):
    return Pipeline([
      ("impute",SimpleImputer(strategy="median")),
      ("scale_input",StandardScaler()),
      ("poly",PolynomialFeatures(degree=degree,include_bias=False)),
      ("scale_poly",StandardScaler()),
      ("lr",LogisticRegression(C=0.1,max_iter=700,solver="lbfgs",random_state=42))
    ])

def chart(summary,out):
    fig,axes=plt.subplots(2,2,figsize=(12.5,8.2),sharex="col")
    for j,basis in enumerate(("global2","four")):
        d=summary[summary.basis==basis].sort_values("degree")
        axes[0,j].plot(d.degree,d.mean_val_ce,"o-",label="Validation CE")
        axes[0,j].plot(d.degree,d.mean_train_ce,"s--",label="Train CE (in-sample)")
        axes[0,j].set(title=f"{basis}: polynomial degree 1–5",ylabel="Cross Entropy ↓")
        axes[1,j].plot(d.degree,d.mean_val_ar*100,"o-",label="Validation signed AR")
        axes[1,j].axhline(float(d.mean_down_ar.iloc[0])*100,color="gray",
                           linestyle="--",label="Always Down")
        axes[1,j].set(xlabel="Maximum degree",ylabel="Mean AR (%) ↑")
        for i in range(2):
            axes[i,j].grid(alpha=.25)
            axes[i,j].legend(fontsize=8)
            axes[i,j].set_xticks(d.degree)
    fig.suptitle("E1.5 Higher-degree Logistic — 7 expanding historical folds")
    fig.tight_layout()
    fig.savefig(out/"degree_comparison.svg")
    fig.savefig(out/"degree_comparison.png",dpi=160)
    plt.close(fig)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--outdir",type=Path,default=Path("results/E1.5"))
    p.add_argument("--threads",type=int,default=2)
    a=p.parse_args();a.outdir.mkdir(parents=True,exist_ok=True)
    data=load_data(a.zip)
    assert data.date.max()<pd.Timestamp("2026-06-01")
    rows=[]
    with threadpool_limits(limits=a.threads,user_api="blas"):
      for basis,features in FEATURE_SETS.items():
        for degree in range(1,6):
            nterms=math.comb(len(features)+degree,degree)-1
            for fold,start,end in FOLDS:
                train=data[data.date<start]
                val=data[(data.date>=start)&(data.date<end)]
                assert train.date.max()<val.date.min()
                t=time.perf_counter()
                m=model(degree)
                m.fit(train[features],train.y)
                val_p=m.predict_proba(val[features])[:,1]
                train_p=m.predict_proba(train[features])[:,1]
                y=val.y.to_numpy(dtype=int)
                r=val.realized_return.to_numpy(dtype=float)
                pred=(val_p>=.5).astype(int)
                rows.append(dict(
                    basis=basis,degree=degree,terms=nterms,fold=fold,
                    train_rows=len(train),val_rows=len(val),
                    train_ce=log_loss(train.y,train_p,labels=[0,1]),
                    val_ce=log_loss(y,val_p,labels=[0,1]),
                    val_ar=float(np.mean((2*pred-1)*r)),
                    val_down_ar=float(-r.mean()),
                    val_accuracy=float((pred==y).mean()),
                    val_up_rate=float(pred.mean()),
                    iterations=int(m.named_steps["lr"].n_iter_[0]),
                    seconds=time.perf_counter()-t
                ))
                print(basis,degree,fold,"CE",round(rows[-1]["val_ce"],6),
                      "AR%",round(rows[-1]["val_ar"]*100,4),flush=True)
    f=pd.DataFrame(rows)
    f.to_csv(a.outdir/"fold_metrics.csv",index=False)
    summary=f.groupby(["basis","degree"],sort=False).agg(
       terms=("terms","first"),
       mean_train_ce=("train_ce","mean"),
       mean_val_ce=("val_ce","mean"),
       mean_val_ar=("val_ar","mean"),
       mean_down_ar=("val_down_ar","mean"),
       mean_val_accuracy=("val_accuracy","mean"),
       mean_up_rate=("val_up_rate","mean"),
       folds=("fold","count"),
       total_seconds=("seconds","sum")).reset_index()
    winning=f.assign(beat_down=f.val_ar>f.val_down_ar).groupby(
       ["basis","degree"],sort=False)["beat_down"].sum().reset_index(name="beats_down_folds")
    summary=summary.merge(winning,on=["basis","degree"])
    summary.to_csv(a.outdir/"candidate_summary.csv",index=False)
    chart(summary,a.outdir)
    (a.outdir/"config.json").write_text(json.dumps({
       "id":"E1.5","bases":FEATURE_SETS,"degrees":[1,2,3,4,5],
       "C":0.1,"threshold":0.5,
       "train_only_imputation_and_scaling":True,
       "selection":"mean validation CE, 7 equal-weight expanding folds",
       "test":"2026 Jun-Aug excluded, already opened in previous experiments",
       "global_warning":"course US date-alignment sample-checked only; full timestamps/holiday audit pending",
       "notes":["Polynomial features include all interactions up to degree, not just x^degree",
                "Train/Val CE and signed AR measure different properties",
                "A few event days can dominate signed AR"]
    },indent=2,ensure_ascii=False),encoding="utf-8")
    print(summary.to_string(index=False))
if __name__=="__main__":
    main()
