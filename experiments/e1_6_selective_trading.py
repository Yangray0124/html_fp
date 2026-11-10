"""E1.6 — three-way selective trading (long / short / stay flat).

Run from repo root:
  python experiments/e1_6_selective_trading.py --zip fin_pred_data.zip

DEVELOPMENT ONLY: seven chronological expanding folds through 2026 May.
The 2026 June-Aug already-opened test is never evaluated.
Compare predeclared confidence widths for E1.5 global2 degree 1 and 4;
train-only global overnight absolute-return quantiles are optional gates.
Abstention position=0 is for research simulated returns, NOT valid Phase 1/2
binary submission AR. Fees are hypothetical sensitivity scenarios.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
from e1_5_high_degree_logistic import load_data,model,FOLDS

FEATURES=["us_nasdaq","us_vix_delta"]
DELTAS=[0,.01,.02,.03,.04,.05,.06,.08,.10]
QUANTILES=[.50,.75,.90,.95]
NAMED_EVENT_DATES=["2024-08-07","2025-04-11"]

def positions(proba,delta):
    a=np.zeros(len(proba),dtype=np.int8)
    a[proba>.5+delta]=1
    a[proba<.5-delta]=-1
    return a

def evaluate(frame,position,fold,variant,policy):
    a=np.asarray(position,dtype=np.int8)
    r=frame.realized_return.to_numpy(float)
    traded=a!=0
    day_any=pd.Series(traded).groupby(frame.date.reset_index(drop=True)).any()
    return dict(fold=fold,variant=variant,policy=policy,rows=len(frame),
        days=int(frame.date.nunique()),coverage=float(traded.mean()),
        traded_stock_days=int(traded.sum()),traded_days=int(day_any.sum()),
        gross_ar=float(np.mean(a*r)),
        conditional_traded_return=float(np.mean((a*r)[traded])) if traded.any() else np.nan,
        net_10bp_hypothetical=float(np.mean(a*r)-.001*traded.mean()),
        net_20bp_hypothetical=float(np.mean(a*r)-.002*traded.mean()),
        long_fraction=float(np.mean(a==1)),short_fraction=float(np.mean(a==-1)))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    ap.add_argument("--outdir",type=Path,default=Path("results/E1.6"))
    args=ap.parse_args()
    args.outdir.mkdir(parents=True,exist_ok=True)
    d=load_data(args.zip)
    assert d.date.max()<pd.Timestamp("2026-06-01")
    rows=[];dayrows=[]
    with threadpool_limits(limits=2,user_api="blas"):
      for fold,start,end in FOLDS:
        tr=d[d.date<start]
        va=d[(d.date>=start)&(d.date<end)].copy().reset_index(drop=True)
        assert tr.date.max()<va.date.min()
        nas=va.us_nasdaq.to_numpy(float)
        r=va.realized_return.to_numpy(float)
        # One U.S. market value per TAIWAN trading day, not 50 independent signals.
        unique_train=tr[["date","us_nasdaq"]].drop_duplicates("date").dropna()
        cutoffs={q:float(unique_train.us_nasdaq.abs().quantile(q))
                 for q in QUANTILES}
        rows.append(evaluate(va,-np.ones(len(va)),fold,"baseline","always_down"))
        rows.append(evaluate(va,np.zeros(len(va)),fold,"baseline","always_flat"))
        for degree in [1,4]:
          m=model(degree);m.fit(tr[FEATURES],tr.y)
          p=m.predict_proba(va[FEATURES])[:,1]
          basic=positions(p,0)
          variant=f"global2_d{degree}"
          for delta in DELTAS:
            policy=f"confidence_band_{delta:.2f}"
            pos=positions(p,delta)
            rows.append(evaluate(va,pos,fold,variant,policy))
            if delta in [0,.04]:
              daily=pd.DataFrame({"date":va.date,"ar":pos*r,
                                  "coverage":pos!=0}).groupby("date").mean()
              daily=daily.reset_index().assign(fold=fold,variant=variant,
                                                policy=policy)
              dayrows.append(daily)
          rows.append(evaluate(va,np.where(p>=.5,1,0),
                               fold,variant,"long_or_flat"))
          for q,cutoff in cutoffs.items():
            active=np.isfinite(nas)&(np.abs(nas)>=cutoff)
            rows.append(evaluate(va,np.where(active,basic,0),fold,variant,
                        f"abs_us_top_{round((1-q)*100)}pct_conf50"))
        # Simple ex-ante event reversal: big negative U.S. close -> long;
        # big positive U.S. close -> short; otherwise flat.
        for q,cutoff in cutoffs.items():
          pos=np.where(np.isfinite(nas)&(nas<=-cutoff),1,
                       np.where(np.isfinite(nas)&(nas>=cutoff),-1,0))
          rows.append(evaluate(va,pos,fold,"fixed_us_extreme_reversal",
                       f"abs_us_top_{round((1-q)*100)}pct"))
    fold_df=pd.DataFrame(rows)
    fold_df.to_csv(args.outdir/"fold_metrics.csv",index=False)
    ref=fold_df[fold_df.policy=="always_down"].set_index("fold").gross_ar
    fold_df["uplift_vs_down"]=fold_df.apply(
        lambda z:z.gross_ar-ref.loc[z.fold],axis=1)
    summary=fold_df.groupby(["variant","policy"],sort=False).agg(
        mean_gross_AR=("gross_ar","mean"),
        mean_coverage=("coverage","mean"),
        mean_net_10bp_hypothetical=("net_10bp_hypothetical","mean"),
        mean_net_20bp_hypothetical=("net_20bp_hypothetical","mean"),
        mean_return_when_traded=("conditional_traded_return","mean"),
        mean_traded_days=("traded_days","mean"),
        mean_long_fraction=("long_fraction","mean"),
        beats_down_folds=("uplift_vs_down",lambda z:int((z>1e-12).sum())),
        folds=("fold","count")).reset_index()
    summary.to_csv(args.outdir/"summary.csv",index=False)
    # Sequential selection only from PREVIOUS completed development folds.
    chosen=[]
    for degree in [1,4]:
      variant=f"global2_d{degree}"
      policies=[f"confidence_band_{x:.2f}" for x in DELTAS]
      for i,(fold,_,__) in enumerate(FOLDS):
        if i==0: selected=policies[0]
        else:
          past={f[0] for f in FOLDS[:i]}
          scores=fold_df[(fold_df.variant==variant)&
                         fold_df.fold.isin(past)&
                         fold_df.policy.isin(policies)].groupby("policy").gross_ar.mean()
          selected=scores.sort_values(ascending=False).index[0]
        r=fold_df[(fold_df.variant==variant)&(fold_df.fold==fold)&
                  (fold_df.policy==selected)].iloc[0]
        chosen.append(dict(variant=variant,fold=fold,selected=selected,
                           AR=r.gross_ar,coverage=r.coverage,
                           always_down_AR=ref.loc[fold],
                           beats_down=bool(r.gross_ar>ref.loc[fold]+1e-12)))
    pd.DataFrame(chosen).to_csv(
        args.outdir/"chronological_threshold_selection.csv",index=False)
    # Post-hoc EVENT SENSITIVITY: leave observations in training;
    # remove only from this descriptive evaluation to show fragility.
    daily=pd.concat(dayrows,ignore_index=True)
    raw_down=d[d.date>="2023-01-01"].groupby("date").realized_return.mean().mul(-1)
    effects=[]
    for variant in ["global2_d1","global2_d4"]:
      for pol in ["confidence_band_0.00","confidence_band_0.04"]:
        subset=daily[(daily.variant==variant)&(daily.policy==pol)].copy()
        subset["base"]=subset.date.map(raw_down)
        for removed in [False,True]:
          z=subset[~subset.date.isin(pd.to_datetime(NAMED_EVENT_DATES))] if removed else subset
          means=z.groupby("fold")[["ar","base"]].mean()
          effects.append(dict(variant=variant,policy=pol,remove_two_named_days=removed,
              mean_AR=means.ar.mean(),mean_down_AR=means.base.mean(),
              mean_uplift=(means.ar-means.base).mean(),
              wins=int((means.ar>means.base+1e-12).sum())))
    pd.DataFrame(effects).to_csv(args.outdir/"shock_day_sensitivity.csv",index=False)
    # Never push individual stock/day-derived information to a public repo.
    fig,axs=plt.subplots(1,2,figsize=(12,5))
    for degree in [1,4]:
      x=summary[(summary.variant==f"global2_d{degree}")&
                summary.policy.str.startswith("confidence_band")].copy()
      x["delta"]=x.policy.str.rsplit("_",n=1).str[-1].astype(float)
      x=x.sort_values("delta")
      axs[0].plot(x.delta,x.mean_gross_AR*100,marker="o",label=f"degree {degree} gross")
      axs[0].plot(x.delta,x.mean_net_10bp_hypothetical*100,linestyle="--",
                  label=f"degree {degree} after hypothetical 10bp")
      axs[1].plot(x.delta,x.mean_coverage*100,marker="o",label=f"degree {degree}")
    axs[0].axhline(float(ref.mean()*100),color="gray",linestyle=":",
                   label="Always Down gross")
    axs[0].set(xlabel="Probability abstention half-width",ylabel="Mean return (%)",
               title="Average over all stock-days")
    axs[1].set(xlabel="Probability abstention half-width",
               ylabel="Position coverage (%)",title="How often do we trade?")
    for ax in axs:ax.legend(fontsize=8);ax.grid(alpha=.2)
    fig.tight_layout()
    fig.savefig(args.outdir/"abstention_comparison.svg")
    fig.savefig(args.outdir/"abstention_comparison.png",dpi=160)
    plt.close(fig)
    (args.outdir/"config.json").write_text(json.dumps({
      "id":"E1.6","data":"Top50@Y","baseline_E1.5":"global2 d1/d4, C=.1",
      "actions":{"long":1,"flat":0,"short":-1},
      "thresholds":DELTAS,"us_absolute_return_train_quantiles":QUANTILES,
      "evaluation":"seven expanding DEVELOPMENT folds through May 2026",
      "not_evaluated":"already-opened June-Aug 2026 historical test",
      "metric":"mean(action*intraday_return) over all opportunities; flat = 0",
      "cost_assumption":"10 or 20 basis points per executed roundtrip, illustrative only",
      "pitfalls":["all-global model nearly always chooses short",
                  "selected delta on same validation folds has multiple-testing bias",
                  "use chronological_threshold_selection.csv for a stricter simulation",
                  "remove event dates only for sensitivity, not from fitting",
                  "not a valid binary competition submission",
                  "source timestamps/holiday alignment before 09:00 still unverified"]
    },ensure_ascii=False,indent=2),encoding="utf8")
    print(summary.to_string(index=False))

if __name__=="__main__":main()
