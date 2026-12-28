"""E7.0: yesterday direction plus causal rules or learned keep/flip decisions.
CPU only. September onward is opened development validation, not a fresh test.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier,LGBMRegressor
from threadpoolctl import threadpool_limits
from e6_0_daily_online import (ROOT,BASE,EXTRA,read_inputs,build_features,time_weights,
                              design,summarize,integrity_checks,sector_map,sha)

# Frozen before running E7. No current outcome enters these features.
CORE=BASE[2:]+['prev_direction','lag2_direction']
CONTEXT=CORE+EXTRA
PARAMS=dict(n_estimators=120,num_leaves=7,max_depth=3,min_child_samples=250,
            learning_rate=.04,reg_lambda=100,colsample_bytree=.8,random_state=42,n_jobs=1,verbosity=-1)

def add_features(data):
    d=data.copy();d['prev_direction']=d.prev_intraday.gt(0).astype(int)
    d['lag2_direction']=d.prev_intraday_lag2.gt(0).astype(int)
    d['sector']=d.stock_id.map(sector_map())
    d['breadth_bucket']=pd.cut(d.prev_market_up,[-np.inf,1/3,2/3,np.inf],labels=[0,1,2]).astype(float).fillna(1).astype(int)
    d['yesterday_sign']=2*d.prev_direction-1
    d['keep']=d.y.eq(d.prev_direction).astype(int)
    d['continuation_return']=d.yesterday_sign*d.realized_return
    # Missing previous outcome must not be fabricated as a DOWN training example.
    return d[d.prev_intraday.notna()].reset_index(drop=True)

def rule_prediction(train,test,kind):
    tr=train.copy();w=time_weights(tr.date,test.date.iloc[0],90)
    # Pool supports AR, not raw majority accuracy. Normalize weights before smoothing.
    tr['w']=w;tr['wq']=w*tr.continuation_return
    global_by_state=tr.groupby('prev_direction').apply(lambda g:g.wq.sum()/g.w.sum(),include_groups=False)
    if kind=='stock':keys=['stock_id','prev_direction'];strength=20
    elif kind=='sector':keys=['sector','prev_direction'];strength=100
    else:keys=['breadth_bucket','prev_direction'];strength=100
    agg=tr.groupby(keys).agg(w=('w','sum'),wq=('wq','sum'))
    scores=[]
    for row in test.itertuples():
        prior=global_by_state.get(row.prev_direction,0.)
        key=tuple(getattr(row,k) for k in keys)
        if key in agg.index:
            item=agg.loc[key];q=(item.wq+strength*prior)/(item.w+strength)
        else:q=prior
        scores.append(q)
    score=np.asarray(scores);keep=score>=0
    return score,np.where(keep,test.prev_direction,1-test.prev_direction).astype(int)

def model_prediction(train,test,cols,kind):
    w=time_weights(train.date,test.date.iloc[0],90)
    a,b=design(train,test,cols,'raw','huber',w)
    if kind=='bce':
        mag=train.realized_return.abs().to_numpy();w*=np.minimum(mag,np.quantile(mag,.99));w/=w.mean()
        model=LGBMClassifier(objective='binary',**PARAMS);target=train.keep
    else:
        model=LGBMRegressor(objective='huber',alpha=.9,**PARAMS);target=100*train.continuation_return
    model.fit(a,target,sample_weight=w)
    score=model.predict_proba(b)[:,1] if kind=='bce' else model.predict(b)/100
    return score

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--start',default='2026-09-01');ap.add_argument('--end',default='2026-11-12')
    ap.add_argument('--limit-days',type=int,default=0);ap.add_argument('--outdir',type=Path,default=ROOT/'results/E7.0')
    ap.add_argument('--private-dir',type=Path,default=ROOT/'data/live/E7.0');args=ap.parse_args()
    args.outdir.mkdir(parents=True,exist_ok=True);args.private_dir.mkdir(parents=True,exist_ok=True)
    base=ROOT/'data/fin_pred_data.zip';update=ROOT/'data/1112.zip'
    raw,g,ids=read_inputs(base,update,pd.Timestamp(args.end));features,audit=build_features(raw,g)
    checks=integrity_checks(raw,g,features,pd.Timestamp(args.start));data=add_features(features)
    # E7-only engineered columns must also be invariant to current outcomes and future truncation.
    for t in [pd.Timestamp(args.start),pd.Timestamp(args.end)]:
        prefix,_=build_features(raw[raw.date<=t],g[g.date<=t]);prefix=add_features(prefix)
        pd.testing.assert_frame_equal(prefix[CONTEXT].reset_index(drop=True),data.loc[data.date<=t,CONTEXT].reset_index(drop=True))
        changed=raw[raw.date<=t].copy();idx=changed.date.eq(t)
        changed.loc[idx,'etl:adj_close']=changed.loc[idx,'etl:adj_open']*1.03;changed.loc[idx,'y']=1
        mutated,_=build_features(changed,g[g.date<=t]);mutated=add_features(mutated)
        pd.testing.assert_frame_equal(mutated.loc[mutated.date.eq(t),CONTEXT].reset_index(drop=True),data.loc[data.date.eq(t),CONTEXT].reset_index(drop=True))
    checks['E7_prefix_and_current_outcome_invariance']='passed at start and end'
    dates=sorted(data.loc[data.date>=args.start,'date'].unique())
    if args.limit_days:dates=dates[:args.limit_days]
    config=dict(experiment='E7.0',start=args.start,end=args.end,days=len(dates),completed=False,
        protocol='Predict date t with train dates < t; append outcomes for next date. Already-opened development validation.',
        source_sha256={base.name:sha(base),update.name:sha(update)},source_code_sha256=sha(__file__),
        core_features=CORE,context_features=CONTEXT,tree_parameters=PARAMS,scale_days=90,
        correction_target='keep iff today binary direction equals previous valid trading-day direction; q = yesterday_sign * today_return',
        bce_weight='time weight * train abs(return) capped at train P99, final mean 1',
        rules='Inverse-square 90-day weights, conditional mean q; shrink stock/state by 20 pseudo stockdays, sector/state and breadth/state by 100, to global previous-direction mean q.',
        bce_thresholds={'standard':.5,'conservative_flip':.4},
        tie_policy='yesterday flat -> 0; q=0 or keep probability exactly threshold -> retain yesterday',
        integrity_checks=checks,data_audit=audit,
        cautions=['Sep-Nov12 already inspected; all E7 performance is development evidence.',
          'No new external data or same-date US inputs; sector grouping is fixed, not point-in-time historical membership.',
          'Snapshots can contain revisions; global publication/holiday alignment not audited for imported E6 controls.',
          'One-day correctness is not evidence of generalization.','No future live submission generated.'])
    (args.outdir/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    outputs=[];logs=[]
    with threadpool_limits(limits=1),ThreadPoolExecutor(max_workers=3) as pool:
        for i,date in enumerate(dates):
            date=pd.Timestamp(date);tr=data[data.date<date];te=data[data.date.eq(date)]
            assert len(te)==50 and set(te.stock_id)==set(ids) and tr.date.max()<date
            prev=te.prev_direction.to_numpy();predictions=[('Yesterday',prev,prev.astype(float)),('ReverseYesterday',1-prev,(1-prev).astype(float))]
            for kind in ['stock','sector','breadth']:
                score,pred=rule_prediction(tr,te,kind);predictions.append(('Transition_'+kind,pred,score))
            futures=[pool.submit(model_prediction,tr,te,cols,kind) for cols,kind in [(CORE,'bce'),(CONTEXT,'bce'),(CONTEXT,'huber')]]
            for (name,kind),future in zip([('FlipBCE14','bce'),('FlipBCE28','bce'),('FlipHuber28','huber')],futures):
                score=future.result();threshold=.5 if kind=='bce' else 0
                pred=np.where(score>=threshold,prev,1-prev).astype(int);predictions.append((name,pred,score))
                if name=='FlipBCE28':predictions.append(('FlipBCE28_conservative',np.where(score>=.4,prev,1-prev).astype(int),score))
                logs.append(dict(strategy=name,date=str(date.date()),train_rows=len(tr),train_max_date=str(tr.date.max().date())))
            for name,pred in [('AlwaysDown',np.zeros(50,int)),('AlwaysUp',np.ones(50,int))]:predictions.append((name,pred,pred.astype(float)))
            for name,pred,score in predictions:
                x=te[['date','stock_id','y','realized_return','prev_direction']].copy();x['strategy']=name;x['pred']=pred;x['score']=score;outputs.append(x)
            print(f'DAY {i+1}/{len(dates)} {date.date()} train={len(tr)}',flush=True)
    p=pd.concat(outputs,ignore_index=True)
    # Existing E6 predictions are stored pre-scoring artifacts of their original runs; reuse unchanged.
    controls=[];control_hashes={}
    for path in [ROOT/'data/live/E6.0/stockday_predictions.csv',ROOT/'data/live/E6.0_2026-11-12/stockday_predictions.csv']:
        control_hashes[str(path.relative_to(ROOT))]=sha(path)
        x=pd.read_csv(path,dtype={'stock_id':str},parse_dates=['date'])
        x=x[x.strategy.isin(['R14_mixed','BCE28_return_cap99','H14_uniform_control'])&x.date.isin(dates)]
        x=x.merge(data[['date','stock_id','prev_direction']],on=['date','stock_id'],validate='many_to_one');controls.append(x)
    p=pd.concat([p,*controls],ignore_index=True)
    assert not p.duplicated(['strategy','date','stock_id']).any()
    assert p.groupby(['strategy','date']).size().eq(50).all()
    assert p.groupby('strategy').size().eq(len(dates)*50).all()
    assert np.isfinite(p[['score','realized_return']]).all().all()
    p.to_csv(args.private_dir/'stockday_predictions.csv',index=False);pd.DataFrame(logs).to_csv(args.private_dir/'fit_log.csv',index=False)
    daily,summary,monthly=summarize(p)
    for row in summary.itertuples():
        x=p[p.strategy.eq(row.strategy)];q=(2*x.prev_direction-1)*x.realized_return
        flip=x.pred.ne(x.prev_direction)
        summary.loc[summary.strategy.eq(row.strategy),'flip_pct']=100*flip.mean()
        summary.loc[summary.strategy.eq(row.strategy),'flip_gain_mean_pp']=100*(-2*q[flip]).sum()/len(x)
        independent=np.mean((2*x.pred-1)*x.realized_return)*100
        assert np.isclose(independent,row.mean_AR_pct)
    pivot=daily.pivot(index='date',columns='strategy',values='ar').sort_index();n=len(pivot)
    rng=np.random.default_rng(20261114);starts=rng.integers(0,n,size=(3000,(n+4)//5))
    idx=((starts[:,:,None]+np.arange(5))%n).reshape(3000,-1)[:,:n];boots=[]
    for baseline in ['Yesterday','H14_uniform_control','R14_mixed']:
        for name in pivot:
            if name==baseline:continue
            delta=(pivot[name]-pivot[baseline]).to_numpy();lo,hi=np.quantile(100*delta[idx].mean(axis=1),[.025,.975])
            boots.append(dict(strategy=name,baseline=baseline,mean_delta_pp=100*delta.mean(),ci95_low_pp=lo,ci95_high_pp=hi))
    daily.to_csv(args.private_dir/'daily_metrics.csv',index=False);summary.to_csv(args.outdir/'summary.csv',index=False)
    monthly.to_csv(args.outdir/'monthly_summary.csv',index=False);pd.DataFrame(boots).to_csv(args.outdir/'paired_bootstrap_exploratory.csv',index=False)
    checks.update(unique_predictions=True,all_50_each_date=True,independent_AR=True)
    expected=summary.set_index('strategy').loc['Yesterday','mean_AR_pct']+summary.set_index('strategy').flip_gain_mean_pp
    assert np.allclose(expected,summary.set_index('strategy').mean_AR_pct)
    config.update(completed=True,fits_completed=len(logs),control_file_sha256=control_hashes,integrity_checks=checks)
    (args.outdir/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    print(summary[['strategy','accuracy_pct','mean_AR_pct','sum_daily_AR_pct','positive_AR_days','flip_pct']].to_string(index=False),flush=True)

if __name__=='__main__':main()
