"""E2.1: Global-only (three prior-day features) vs all eleven predictors.

Features: prev_nasdaq_return, prev_sp500_return, prev_vix, obtained with
the IDENTICAL prior-stock-trading-day alignment from E1.x.
Fix E2.0 RF-small hyperparams (80 trees, depth=4, min_leaf=200) WITHOUT
reselecting on 2026 Jun-Aug; seven expanding chronological folds and
comparison with fixed C=1 Logistic Regression. Re-run:
  python experiments/e2_1_global_only_ablation.py --zip fin_pred_data.zip
2026 Jun-Aug was already opened for E0.1/E0.2 and is NOT a new blind Test.
"""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from e1_1_logistic_early_stopping import FEATURES,load_features

GLOBAL_FEATURES=['prev_nasdaq_return','prev_sp500_return','prev_vix']
FOLDS=[
 ('2023 H1','2023-01-01','2023-07-01'),
 ('2023 H2','2023-07-01','2024-01-01'),
 ('2024 H1','2024-01-01','2024-07-01'),
 ('2024 H2','2024-07-01','2025-01-01'),
 ('2025 H1','2025-01-01','2025-07-01'),
 ('2025 H2','2025-07-01','2026-01-01'),
 ('2026 Jan-May','2026-01-01','2026-06-01')
]

def model(kind,n_jobs):
    if kind=='RF':
        return Pipeline([
          ('imputer',SimpleImputer(strategy='median')),
          ('clf',RandomForestClassifier(
              n_estimators=80,max_depth=4,min_samples_leaf=200,
              max_features='sqrt',random_state=42,n_jobs=n_jobs))
        ])
    return Pipeline([
      ('imputer',SimpleImputer(strategy='median')),
      ('scale',StandardScaler()),
      ('clf',LogisticRegression(C=1.0,max_iter=1000,random_state=42))
    ])

def metrics(d,pr):
    y=d.y.to_numpy(dtype=int)
    r=d.realized_return.to_numpy(dtype=float)
    pred=(pr>=.5).astype(int)
    return {
     'rows':len(d),'days':d.date.nunique(),
     'cross_entropy':log_loss(y,np.clip(pr,1e-12,1-1e-12),labels=[0,1]),
     'accuracy':np.mean(pred==y),
     'ar':np.mean((2*pred-1)*r),
     'predicted_up':pred.mean(),
     'mean_p_up':np.mean(pr),
     'always_down_ar':-r.mean(),
     'delta_ar_vs_down':np.mean(2*pred*r)
    }

def plot(fold,out):
    periods=[x[0] for x in FOLDS]
    fig,ax=plt.subplots(figsize=(11,5.4))
    for name,g in fold.groupby('variant',sort=False):
        g=g.set_index('fold').loc[periods]
        ax.plot(periods,g.ar*100,marker='o',label=name,lw=1.8)
    baseline=fold[fold.variant=='RF_11'].set_index('fold').loc[periods]
    ax.plot(periods,baseline.always_down_ar*100,linestyle='--',
            color='gray',label='Always Down')
    ax.set(xlabel='Chronological validation fold',ylabel='Signed AR (%)',
           title='E2.1 — Global-only vs original eleven features')
    ax.grid(alpha=.2);ax.legend(fontsize=8)
    plt.xticks(rotation=15);fig.tight_layout()
    fig.savefig(out/'walk_forward_comparison.svg')
    fig.savefig(out/'walk_forward_comparison.png',dpi=160)
    plt.close(fig)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--zip',type=Path,default=Path('fin_pred_data.zip'))
    p.add_argument('--outdir',type=Path,default=Path('results/E2.1'))
    p.add_argument('--jobs',type=int,default=4)
    args=p.parse_args();args.outdir.mkdir(parents=True,exist_ok=True)
    df=load_features(args.zip)
    df[FEATURES]=df[FEATURES].replace([np.inf,-np.inf],np.nan)
    # Match E2.0 exactly: RF bootstrap samples depend on physical row order.
    df=df.sort_values(['date','stock_id']).reset_index(drop=True)
    dev=df[df.date<'2026-06-01']
    opened=df[(df.date>='2026-06-01')&(df.date<'2026-09-01')]
    folds=[];scores=[];start=time.time()
    for kind,features in [('RF',FEATURES),('RF',GLOBAL_FEATURES),
                          ('Logistic',FEATURES),('Logistic',GLOBAL_FEATURES)]:
        variant=kind+('_11' if len(features)==11 else '_global3')
        for fold,s,e in FOLDS:
            train=dev[dev.date<s]
            val=dev[(dev.date>=s)&(dev.date<e)]
            assert train.date.max()<val.date.min()
            m=model(kind,args.jobs);t=time.time()
            m.fit(train[features],train.y)
            result=metrics(val,m.predict_proba(val[features])[:,1])
            folds.append(dict(variant=variant,fold=fold,
                              train_rows=len(train),train_seconds=time.time()-t,
                              **result))
            print(variant,fold,'Val CE',result['cross_entropy'],
                  'Val AR',result['ar'],flush=True)
        m=model(kind,args.jobs);t=time.time()
        m.fit(dev[features],dev.y)
        for name,block in [('full_training_through_2026_05',dev),
                           ('opened_test_2026_06_08',opened)]:
            result=metrics(block,m.predict_proba(block[features])[:,1])
            scores.append(dict(variant=variant,split=name,
                               train_seconds=time.time()-t,**result))
    fold_df=pd.DataFrame(folds)
    fold_df.to_csv(args.outdir/'walk_forward_folds.csv',index=False)
    summary=fold_df.groupby('variant').agg(
        mean_val_ce=('cross_entropy','mean'),
        mean_val_ar=('ar','mean'),
        mean_pred_up=('predicted_up','mean'),
        beats_down=('delta_ar_vs_down',lambda v:int((v>0).sum())),
        folds=('fold','count')
    ).reset_index()
    summary.to_csv(args.outdir/'walk_forward_summary.csv',index=False)
    pd.DataFrame(scores).to_csv(args.outdir/'split_metrics.csv',index=False)
    plot(fold_df,args.outdir)
    (args.outdir/'config.json').write_text(json.dumps({
       'id':'E2.1','global_features':GLOBAL_FEATURES,
       'full_features':FEATURES,
       'rf':'fixed 80 trees depth=4 min_leaf=200, identical to E2.0',
       'logistic':'fixed L2 C=1',
       'selection':'NO hyperparameter tuning based on opened test',
       'folds':[f[0] for f in FOLDS],
       'feature_availability':'Global on previous stock trading row; 09:00 actual source timestamps still need audit',
       'test_status':'2026 Jun-Aug previously opened, NOT pristine',
       'seconds':time.time()-start
    },indent=2),encoding='utf8')
    print(summary.to_string(index=False))
    print(pd.DataFrame(scores).to_string(index=False))
if __name__=='__main__':main()
