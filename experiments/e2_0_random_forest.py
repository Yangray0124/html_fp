"""E2.0 Random Forest — seven expanding-window validation folds.

Run: python experiments/e2_0_random_forest.py --zip fin_pred_data.zip
Requires e1_1_logistic_early_stopping.py in the same experiments/ directory.

Uses the same 11 previous-trading-day predictors as E1.x. Three predeclared
forest configurations are chosen by *mean validation cross entropy* over
chronological folds, not by the already-opened 2026/06–08 test. The latter is
reported for historical comparison only; it is no longer a pristine Test.
Historical simulation, NOT a live prediction or official Phase 2 submission.
"""
from __future__ import annotations
import argparse, json, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from e1_1_logistic_early_stopping import FEATURES, load_features

FOLDS = [
    ("2023 H1","2023-01-01","2023-07-01"),
    ("2023 H2","2023-07-01","2024-01-01"),
    ("2024 H1","2024-01-01","2024-07-01"),
    ("2024 H2","2024-07-01","2025-01-01"),
    ("2025 H1","2025-01-01","2025-07-01"),
    ("2025 H2","2025-07-01","2026-01-01"),
    ("2026 Jan–May","2026-01-01","2026-06-01"),
]
CANDIDATES = [
    dict(id="RF-small", n_estimators=80, max_depth=4, min_samples_leaf=200, max_features="sqrt"),
    dict(id="RF-medium", n_estimators=80, max_depth=8, min_samples_leaf=100, max_features="sqrt"),
    dict(id="RF-deeper", n_estimators=80, max_depth=12, min_samples_leaf=40, max_features="sqrt"),
]

def make_rf(cfg, jobs):
    return Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("rf", RandomForestClassifier(n_estimators=cfg["n_estimators"],
             max_depth=cfg["max_depth"], min_samples_leaf=cfg["min_samples_leaf"],
             max_features=cfg["max_features"], bootstrap=True,
             random_state=42, n_jobs=jobs))
    ])

def make_logistic():
    return Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
        ("lr", LogisticRegression(max_iter=1000))
    ])

def measure(df, p):
    y=df.y.to_numpy(dtype=int)
    ret=df.realized_return.to_numpy(dtype=float)
    pred=(p>=.5).astype(int)
    chosen=(pred==1)
    return {
        "rows":len(df), "days":int(df.date.nunique()),
        "cross_entropy":float(log_loss(y,np.clip(p,1e-12,1-1e-12),labels=[0,1])),
        "accuracy":float(np.mean(pred==y)),
        "ar":float(np.mean((2*pred-1)*ret)),
        "predicted_up":float(chosen.mean()),
        "true_up":float(y.mean()), "mean_p_up":float(p.mean()),
        "always_down_ar":float(-ret.mean()),
        "always_down_accuracy":float(np.mean(y==0)),
        "uplift_vs_always_down_ar":float(2*np.mean(pred*ret)),
        "mean_return_on_predicted_up":float(np.mean(ret[chosen])) if chosen.any() else float("nan")
    }

def plot_folds(folds, summary, output):
    selected=summary.sort_values("mean_val_cross_entropy").iloc[0]["candidate"]
    fig,axs=plt.subplots(2,1,figsize=(11,8.5),sharex=True)
    for name,d in folds.groupby("candidate",sort=False):
        axs[0].plot(np.arange(len(d)),d.validation_ar*100,marker="o",
                    linewidth=2.4 if name==selected else 1.3,label=name)
        axs[1].plot(np.arange(len(d)),d.validation_ce,marker="o",
                    linewidth=2.4 if name==selected else 1.3,label=name)
    base=folds[folds.candidate==selected]
    axs[0].plot(np.arange(len(base)),base.always_down_ar*100,color="gray",
                linestyle=":",linewidth=2,label="Always Down")
    axs[0].set(ylabel="Validation AR (%)",title="E2.0 Random Forest - expanding window")
    axs[1].set(ylabel="Validation Cross Entropy",title="Selection metric: mean Validation CE")
    axs[1].set_xticks(np.arange(len(base)),base.fold,rotation=18)
    axs[1].set_xlabel("Chronological validation interval")
    for ax in axs: ax.grid(alpha=.2); ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output/"walk_forward_metrics.svg")
    fig.savefig(output/"walk_forward_metrics.png",dpi=150)
    plt.close(fig)

def plot_importance(imp,output):
    d=imp.sort_values("importance")
    fig,ax=plt.subplots(figsize=(9.2,5))
    ax.barh(d.feature,d.importance)
    ax.set(xlabel="Impurity-based feature importance (NOT causal)",
           title="Selected E2.0 Random Forest")
    ax.grid(axis="x",alpha=.25)
    fig.tight_layout()
    fig.savefig(output/"feature_importance.svg")
    fig.savefig(output/"feature_importance.png",dpi=150)
    plt.close(fig)

def plot_opened_test(data, p_rf, p_lr, output):
    ret=data.realized_return.to_numpy(dtype=float)
    rf=(p_rf>=.5).astype(float); lr=(p_lr>=.5).astype(float)
    frame=pd.DataFrame({
       "date":data.date, "rf_ar":(2*rf-1)*ret, "lr_ar":(2*lr-1)*ret,
       "down_ar":-ret,"rf_predicted_up":rf,"lr_predicted_up":lr
    })
    daily=frame.groupby("date").mean()
    daily.to_csv(output/"local_daily_test_ar.csv")  # gitignored
    fig,ax=plt.subplots(figsize=(11.5,5.4))
    for key,label in [("rf_ar","Random Forest"),("lr_ar","Logistic refit"),
                      ("down_ar","Always Down")]:
        ax.plot(daily.index,(1+daily[key]).cumprod(),linewidth=2,label=label)
    ax.axhline(1,color="gray",ls="--",lw=1)
    ax.set(title="Opened 2026 Jun-Aug historical simulation (not new Test)",
           xlabel="Trading day",ylabel="Illustrative compounded account value")
    ax.legend(); ax.grid(alpha=.2)
    fig.tight_layout()
    fig.savefig(output/"opened_test_equity.svg")
    fig.savefig(output/"opened_test_equity.png",dpi=150)
    plt.close(fig)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--outdir",type=Path,default=Path("results/E2.0"))
    p.add_argument("--jobs",type=int,default=4)
    a=p.parse_args()
    a.outdir.mkdir(parents=True,exist_ok=True)
    start=time.time()
    df=load_features(a.zip)
    df[FEATURES]=df[FEATURES].replace([np.inf,-np.inf],np.nan)
    df=df.sort_values(["date","stock_id"]).reset_index(drop=True)
    development=df[df.date<"2026-06-01"]
    opened=df[(df.date>="2026-06-01")&(df.date<"2026-09-01")]
    assert len(opened)==3200, "Check supplied course ZIP and test date range."
    folds=[]
    for cfg in CANDIDATES:
        for name,begin,end in FOLDS:
            train=development[development.date<begin]
            val=development[(development.date>=begin)&(development.date<end)]
            assert train.date.max()<val.date.min()
            model=make_rf(cfg,a.jobs)
            t=time.time()
            model.fit(train[FEATURES],train.y)
            m=measure(val,model.predict_proba(val[FEATURES])[:,1])
            folds.append(dict(candidate=cfg["id"],fold=name,train_rows=len(train),
                validation_start=begin,validation_end_exclusive=end,
                validation_ce=m["cross_entropy"],validation_ar=m["ar"],
                always_down_ar=m["always_down_ar"],
                validation_accuracy=m["accuracy"],predicted_up=m["predicted_up"],
                train_seconds=time.time()-t,validation_rows=len(val)))
            print(cfg["id"],name,"CE",round(m["cross_entropy"],6),
                  "AR",round(100*m["ar"],4),"%",flush=True)
    f=pd.DataFrame(folds)
    f.to_csv(a.outdir/"walk_forward_folds.csv",index=False)
    s=f.groupby("candidate",sort=False).agg(
        mean_val_cross_entropy=("validation_ce","mean"),
        mean_val_ar=("validation_ar","mean"),
        mean_down_ar=("always_down_ar","mean"),
        mean_up_rate=("predicted_up","mean"),
        min_val_ar=("validation_ar","min"),
        positive_ar_folds=("validation_ar",lambda x:int((x>0).sum())),
        beat_down_folds=("validation_ar",lambda x:int((x>f.loc[x.index,"always_down_ar"]).sum())),
        folds=("fold","count"),train_seconds=("train_seconds","sum")).reset_index()
    s.sort_values("mean_val_cross_entropy").to_csv(a.outdir/"candidate_summary.csv",index=False)
    selected_name=s.sort_values("mean_val_cross_entropy").iloc[0]["candidate"]
    selected=next(cfg for cfg in CANDIDATES if cfg["id"]==selected_name)
    print("Selected, based ONLY on chronological validation:",selected,flush=True)
    plot_folds(f,s,a.outdir)
    rf=make_rf(selected,a.jobs); rf.fit(development[FEATURES],development.y)
    lr=make_logistic(); lr.fit(development[FEATURES],development.y)
    imp=pd.DataFrame({"feature":FEATURES,"importance":rf.named_steps["rf"].feature_importances_})
    imp.to_csv(a.outdir/"feature_importance.csv",index=False)
    plot_importance(imp,a.outdir)
    results=[]
    for split,d in [("full_train_through_may",development),
                    ("opened_test_2026_jun_aug",opened)]:
        for name,model in [("RF "+selected_name,rf),("Logistic refit",lr)]:
            v=measure(d,model.predict_proba(d[FEATURES])[:,1])
            results.append(dict(split=split,model=name,**v))
            print(split,name,"CE",v["cross_entropy"],"AR",v["ar"],flush=True)
    pd.DataFrame(results).to_csv(a.outdir/"split_metrics.csv",index=False)
    plot_opened_test(opened,rf.predict_proba(opened[FEATURES])[:,1],
                     lr.predict_proba(opened[FEATURES])[:,1],a.outdir)
    config={
        "experiment_id":"E2.0","model":"RandomForestClassifier",
        "candidates":CANDIDATES,
        "selection":"equal-weight mean validation CE over 7 expanding-window folds",
        "selected":selected,"train_cutoff_exclusive":"2026-06-01",
        "evaluation":"2026-06-01 to 2026-08-31 - previously opened for E0.1/E0.2",
        "features":FEATURES,"feature_count":11,"random_state":42,
        "comparison":"LogisticRegression(C=1) refit on same through-May training data",
        "cautions":["Test period is NOT pristine; never tune on this Test",
         "Source publication timestamps before 09:00 Taipei are unverified",
         "RF impurity importance does not establish causal predictive power",
         "No 2026 September; no live submission pipeline"],
        "runtime_seconds":time.time()-start
    }
    (a.outdir/"config.json").write_text(
       json.dumps(config,indent=2,ensure_ascii=False),encoding="utf-8")
    print("Finished",time.time()-start,"seconds",flush=True)

if __name__=="__main__":
    main()
