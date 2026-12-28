"""E5.0: Return-weighted classification on the original 14 E4.0 features.

    python experiments/e5_0_return_weighted_classification.py \
      --zip fin_pred_data.zip --outdir results/E5.0

7 expanding historical walk-forward folds (2023H1–2026May); no already opened
2026 Jun–Sep labels in training or model selection. Train-only sample weights.
Requires experiments/e4_0_return_regression.py on the same Python path.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from lightgbm import LGBMClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from e4_0_return_regression import load_data, make_model, EXT, FOLDS

VARIANTS={
    "BCE_unweighted":"uniform",
    "BCE_abs_return":"absolute",
    "BCE_abs_return_cap95":"cap95",
    "BCE_abs_return_cap99":"cap99",
    "BCE_sqrt_abs_return":"sqrt",
    "E4_Huber_regression":"huber",
}

def sample_weights(ret,kind):
    if kind=="uniform":return None
    w=np.abs(np.asarray(ret,dtype=float))
    if kind=="cap95":w=np.minimum(w,np.quantile(w,.95))
    if kind=="cap99":w=np.minimum(w,np.quantile(w,.99))
    if kind=="sqrt":w=np.sqrt(w)
    return w / w.mean()  # train-fold normalization prevents a changed L2 scale

def classifier():
    return Pipeline([
      ("imputer",SimpleImputer(strategy="median")),
      ("model",LGBMClassifier(objective="binary",n_estimators=120,
           num_leaves=7,max_depth=3,min_child_samples=250,
           learning_rate=.04,reg_lambda=100,colsample_bytree=.8,
           random_state=42,n_jobs=2,verbosity=-1))])

def run(data,outdir,draws=3000):
    outdir.mkdir(parents=True,exist_ok=True)
    fold_rows=[];daily_rows=[]
    for variant,kind in VARIANTS.items():
        for fold,start,end in FOLDS:
            tr=data[data.date<start]
            va=data[(data.date>=start)&(data.date<end)]
            assert tr.date.max()<va.date.min()
            model=(make_model("huber_lgbm",len(EXT)) if kind=="huber"
                   else classifier())
            with threadpool_limits(limits=2):
                if kind=="huber":
                    model.fit(tr[EXT],tr.realized_return.to_numpy()*100)
                    out=model.predict(va[EXT])/100
                    pred=(out>0).astype("int8")
                else:
                    weights=sample_weights(tr.realized_return,kind)
                    model.fit(tr[EXT],tr.y.to_numpy(),
                              model__sample_weight=weights)
                    out=model.predict_proba(va[EXT])[:,1]
                    pred=(out>=.5).astype("int8")
            r=va.realized_return.to_numpy()
            day_return=(2*pred-1)*r
            baseline=-r
            yesterday=(2*(va.prev_intraday.to_numpy()>0)-1)*r
            fold_rows.append(dict(variant=variant,fold=fold,train_rows=len(tr),
                val_rows=len(va),days=va.date.nunique(),
                ar=day_return.mean(),down_ar=baseline.mean(),
                yesterday_ar=yesterday.mean(),
                accuracy=(pred==va.y.to_numpy()).mean(),up_fraction=pred.mean(),
                mean_output=out.mean()))
            d=pd.DataFrame({"date":va.date.to_numpy(),"ar":day_return,
                            "down":baseline,"yesterday":yesterday})
            d=d.groupby("date",as_index=False)[["ar","down","yesterday"]].mean()
            d["variant"]=variant; d["fold"]=fold
            daily_rows.append(d)
            print(variant,fold,"AR %",round(100*day_return.mean(),5),flush=True)
    folds=pd.DataFrame(fold_rows)
    daily=pd.concat(daily_rows,ignore_index=True)
    summary=folds.groupby("variant",sort=False).agg(
        mean_AR=("ar","mean"),mean_down_AR=("down_ar","mean"),
        mean_yesterday_AR=("yesterday_ar","mean"),
        mean_accuracy=("accuracy","mean"),
        mean_up_fraction=("up_fraction","mean"),
        mean_output=("mean_output","mean"),
        fold_count=("fold","count")).reset_index()
    summary["folds_win_down"]=summary.variant.map({
        v:int((g.ar>g.down_ar).sum()) for v,g in folds.groupby("variant")})
    huber=summary.loc[summary.variant=="E4_Huber_regression","mean_AR"].item()
    summary["uplift_vs_Huber_pp"]=100*(summary.mean_AR-huber)
    for name,obj in [("fold_metrics.csv",folds),("summary.csv",summary),
                     ("local_daily_validation.csv",daily)]:
        obj.to_csv(outdir/name,index=False)
    event=pd.to_datetime(["2024-08-07","2025-04-08","2025-04-11","2025-04-15"])
    erows=[]
    for omit in [False,True]:
        sub=daily[~daily.date.isin(event)] if omit else daily
        for name,g in sub.groupby("variant"):
            k=g.groupby("fold")[["ar","down"]].mean()
            erows.append(dict(variant=name,omit_four_events=omit,
                mean_AR=k.ar.mean(),mean_down_AR=k.down.mean(),
                folds_win_down=int((k.ar>k.down).sum())))
    pd.DataFrame(erows).to_csv(outdir/"event_sensitivity.csv",index=False)
    # Paired, 5-consecutive-trading-day circular block bootstrap WITHIN each fold;
    # 50 stocks on each date are never treated as independent calendar trials.
    wide=daily.pivot(index="date",columns="variant",values="ar").sort_index()
    down=daily[daily.variant=="E4_Huber_regression"].set_index("date").down.sort_index()
    brows=[]
    for baseline in ["E4_Huber_regression","AlwaysDown","BCE_unweighted"]:
        # Restart per baseline so reordering baselines preserves the published intervals.
        rng=np.random.default_rng(20261111)
        for name in VARIANTS:
            if name==baseline:continue
            fold_pieces=[]
            for fold,_,_ in FOLDS:
                days=daily.loc[(daily.variant==name)&(daily.fold==fold),
                               "date"].sort_values()
                a=wide.loc[days,name].to_numpy()
                b=(down.loc[days].to_numpy() if baseline=="AlwaysDown"
                   else wide.loc[days,baseline].to_numpy())
                fold_pieces.append(a-b)
            boot=np.zeros(draws)
            for values in fold_pieces:
                n=len(values)
                starts=rng.integers(0,n,size=(draws,(n+4)//5))
                idx=(starts[:,:,None]+np.arange(5)[None,None,:])%n
                boot+=values[idx.reshape(draws,-1)[:,:n]].mean(axis=1)/7
            ci=np.quantile(100*boot,[.025,.975])
            brows.append(dict(variant=name,baseline=baseline,
                mean_delta_pp=100*np.mean([v.mean() for v in fold_pieces]),
                ci95_low_pp=ci[0],ci95_high_pp=ci[1],
                p_boot_delta_positive=float(np.mean(boot>0)),
                block_length_days=5,bootstrap_draws=draws))
    pd.DataFrame(brows).to_csv(outdir/"block_bootstrap_exploratory.csv",index=False)
    (outdir/"config.json").write_text(json.dumps(dict(
        experiment="E5.0",cutoff_exclusive="2026-06-01",
        training_samples_max=77674,folds=FOLDS,features=EXT,
        variants=VARIANTS,tree=dict(trees=120,max_depth=3,num_leaves=7,
            min_child_samples=250,learning_rate=.04,reg_lambda=100,
            colsample_bytree=.8,random_state=42),
        warning="Historical folds already repeatedly inspected; no pristine test; US overnight data availability still needs full audit; weighted output is not calibrated P(UP)."),
        indent=2,ensure_ascii=False),encoding="utf-8")
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--outdir",type=Path,default=Path("results/E5.0"))
    p.add_argument("--bootstrap-draws",type=int,default=3000)
    a=p.parse_args()
    data=load_data(a.zip)
    assert len(data)==77674 and data.date.max()<pd.Timestamp("2026-06-01")
    print(run(data,a.outdir,a.bootstrap_draws).to_string(index=False))
