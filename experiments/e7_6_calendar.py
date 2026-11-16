"""E7.6 fixed D + calendar / Monday interactions. No day-specific tuning."""
import argparse,json,sys
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from scipy.linalg import solve
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experiments'),str(ROOT/'scripts')]
from forecast_input_snapshots import stocks,public,placeholder,public_actual,source_paths
from e7_1_grouped_ridge import features,prepare,YESTERDAY
from e7_2_public_futures import add_public,public_features,PUBLIC
from e6_0_daily_online import time_weights,summarize,sha
OUT=ROOT/'results/E7.6';PRIVATE=ROOT/'data/live/E7.6'
CAL=['weekday_mon','weekday_tue','weekday_wed','weekday_thu','days_since_market_observation','after_observation_gap3']
INTERACT=['monday_x_'+c for c in ['tx_night_return','tx_night_vs_prev_day_close','prev_market_return','prev_market_up']]
STRATEGIES=['D_control','D_calendar','D_calendar_monday']

def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def now():return datetime.now(timezone.utc).isoformat()

def calendar(d):
    d=d.copy();assert d.date.dt.weekday.lt(5).all()
    for i,c in enumerate(CAL[:4]):d[c]=d.date.dt.weekday.eq(i).astype(float)
    # Gap in observed valid market dates, NOT a verified exchange-holiday calendar.
    dates=d.date.drop_duplicates().sort_values();gap=pd.Series(dates.diff().dt.days.to_numpy(float),index=dates)
    d['days_since_market_observation']=d.date.map(gap)
    d['after_observation_gap3']=d.days_since_market_observation.ge(3).astype(float)
    d.loc[d.days_since_market_observation.isna(),'after_observation_gap3']=np.nan
    for c in INTERACT:
        source=c.removeprefix('monday_x_');d[c]=np.where(d.weekday_mon.eq(1),d[source],0.)
    return d

def build(raw,g,pub):
    d,base,audit=features(raw,g);d,alignment=add_public(d,public_features(pub));d=calendar(d)
    return d,base+PUBLIC,audit,alignment

def fit(tr,te,base,verify=False):
    assert tr.date.max()<te.date.iloc[0] and len(te)==50
    w=time_weights(tr.date,te.date.iloc[0],90);y=100*tr.realized_return.to_numpy();mu=np.average(y,weights=w)
    output={}
    for name,cols in zip(STRATEGIES,[base,base+CAL,base+CAL+INTERACT]):
        a,b=prepare(tr,te,cols,w);pen=np.array([.1 if c in YESTERDAY else 1. for c in cols])
        beta=solve(a.T@(w[:,None]*a)/w.sum()+np.diag(pen),a.T@(w*(y-mu))/w.sum(),assume_a='pos')
        score=(mu+b@beta)/100
        if verify:
            root=np.sqrt(pen);m=Ridge(alpha=w.sum()).fit(a/root,y,sample_weight=w)
            np.testing.assert_allclose(m.predict(b/root)/100,score,rtol=1e-9,atol=1e-10)
        output[name]=score
    return output

def checks(raw,g,pub,data,base,target):
    target=pd.Timestamp(target);r=raw[raw.date<=target].copy();gg=g[g.date<=target].copy();pp=pub[pd.to_datetime(pub['交易日期'])<=target]
    pref,*_=build(r,gg,pp);cols=base+CAL+INTERACT
    pd.testing.assert_frame_equal(pref[['date','stock_id']+cols].reset_index(drop=True),data.loc[data.date<=target,['date','stock_id']+cols].reset_index(drop=True))
    idx=r.date.eq(target)
    for c in r.columns:
        if c not in ['date','stock_id']:r.loc[idx,c]=123.
    r.loc[idx,'etl:adj_open']=100.;r.loc[idx,'etl:adj_close']=103.;r.loc[idx,'etl:adj_high']=103.;r.loc[idx,'etl:adj_low']=100.;r.loc[idx,'y']=1
    gg.loc[gg.date.eq(target),gg.columns!='date']=123.
    changed,*_=build(r,gg,pp)
    pd.testing.assert_frame_equal(pref.loc[pref.date.eq(target),cols].reset_index(drop=True),changed.loc[changed.date.eq(target),cols].reset_index(drop=True))
    pd.testing.assert_frame_equal(pref.loc[pref.date<target,cols+['y','realized_return']].reset_index(drop=True),changed.loc[changed.date<target,cols+['y','realized_return']].reset_index(drop=True))

def verify_control(p,stage):
    x=p[p.strategy.eq('D_control')].sort_values(['date','stock_id'])
    if stage=='nov16':
        folder=ROOT/'data/live/E7.2_forecast_2026-11-16';meta=json.loads((folder/'metadata.json').read_text())
        assert sha(folder/'prediction_2026-11-16_E7.2_D.csv')==meta['prediction_sha256']
        old=pd.read_csv(folder/'prediction_details.csv',dtype={'id':str}).rename(columns={'id':'stock_id'})
        old['date']=pd.Timestamp('2026-11-16');old['score']=old.predicted_intraday_return_pct/100;old['pred']=old.prediction
    else:
        old=pd.read_csv(ROOT/'data/live/E7.2/evaluation/stockday_predictions.csv',dtype={'stock_id':str},parse_dates=['date']);old=old[old.strategy.eq('D_public_night')]
        if stage=='test':
            extra=pd.read_csv(ROOT/'data/live/E7.2/2026-11-13/unscored_predictions.csv',dtype={'id':str}).rename(columns={'id':'stock_id','prediction':'pred'})
            extra=extra[extra.strategy.eq('D_public_night')];extra['date']=pd.Timestamp('2026-11-13');old=pd.concat([old,extra],ignore_index=True)
        old=old[old.date.isin(x.date)]
    old=old.sort_values(['date','stock_id'])
    assert np.array_equal(x.stock_id.to_numpy(),old.stock_id.to_numpy())
    np.testing.assert_allclose(x.score.to_numpy(),old.score.to_numpy(),rtol=1e-9,atol=1e-10);assert np.array_equal(x.pred,old.pred)

def run(stage):
    OUT.mkdir(parents=True,exist_ok=True);out=OUT/stage;private=PRIVATE/stage;out.mkdir(exist_ok=True);private.mkdir(parents=True,exist_ok=True)
    end=pd.Timestamp({'validation':'2026-10-31','test':'2026-11-13','nov16':'2026-11-16'}[stage])
    selection=None
    if stage!='validation':
        selection=json.loads((OUT/'selection.json').read_text());cfgv=json.loads((OUT/'validation/config.json').read_text())
        assert cfgv['completed'] and sha(OUT/'selection.json')==cfgv['selection_sha256']
        for p,h in cfgv['source_sha256'].items():assert sha(ROOT/p)==h,p
        assert sha(OUT/'validation/summary.csv')==selection['summary_sha256']
    cfg=dict(experiment='E7.6',stage=stage,started_utc=now(),completed=False,lambda_value=1.,rho_yesterday=.1,rho_night=1.,rho_calendar=1.,time_scale_days=90,
        calendar_features=CAL,monday_interactions=INTERACT,feature_counts=[70,76,80],strategies=STRATEGIES,
        split='Initial train<=Aug31; Sep-Oct validation; Nov2-13 previously opened online test; Nov16 separately retrospective/public provisional.',
        selection_rule='Max 39-day validation mean Signed AR among all 3 including unchanged D; ties follow D, calendar, interactions. No choice based on Monday subgroup or November.',
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in source_paths(end)+[Path(__file__)]},
        limitations=['Weekday motivation proposed after viewing Nov16 Monday outcomes; neither November period is pristine.',
        'Gap feature measures days since previous available valid market observation, may reflect missing data as well as nontrading days.',
        'Monday subgroup has few validation/test dates; stock rows are not independent weekday observations.',
        'Known teacher/global/public snapshot timing limitations persist. No news, no GPU, no changed live forecast.'])
    if selection:cfg['selection_sha256']=sha(OUT/'selection.json')
    dump(out/'config.json',cfg)
    raw,g,ids=stocks(min(end,pd.Timestamp('2026-11-13')));pub=public(end)
    if stage=='nov16':raw=placeholder(raw,ids,end)
    d,base,audit,alignment=build(raw,g,pub)
    if stage=='validation':dates=sorted(d.loc[d.date.between('2026-09-01','2026-10-31'),'date'].unique());assert len(dates)==39
    elif stage=='test':dates=sorted(d.loc[d.date.between('2026-11-01','2026-11-13'),'date'].unique());assert len(dates)==10
    else:dates=[end]
    checks(raw,g,pub,d,base,dates[-1])
    assert d.loc[d.date.isin(dates),'tx_night_missing'].eq(0).all()
    outputs=[];logs=[]
    with threadpool_limits(limits=4):
        for i,date in enumerate(dates):
            date=pd.Timestamp(date);tr=d[d.date<date];te=d[d.date.eq(date)].copy();assert set(te.stock_id)==set(ids)
            scores=fit(tr,te.drop(columns=['y','realized_return']),base,verify=i==0)
            records=[]
            for name,value in scores.items():
                x=te[['date','stock_id']].copy();x['strategy']=name;x['score']=value;x['pred']=(value>0).astype(int);records.append(x)
            p=pd.concat(records,ignore_index=True);p.to_csv(private/f'unscored_{date.date()}.csv',index=False)
            actual=public_actual().drop(columns='name') if stage=='nov16' else te[['date','stock_id','y','realized_return']]
            outputs.append(p.merge(actual,on=['date','stock_id'],validate='many_to_one'))
            logs.append(dict(date=str(date.date()),weekday=int(date.weekday()),train_max_date=str(tr.date.max().date()),train_rows=len(tr),fits=3,prediction_sha256=sha(private/f'unscored_{date.date()}.csv')))
            print(f'{stage} {i+1}/{len(dates)} {date.date()}',flush=True)
    p=pd.concat(outputs,ignore_index=True);verify_control(p,stage)
    assert not p.duplicated(['strategy','date','stock_id']).any() and p.groupby(['strategy','date']).size().eq(50).all()
    daily,summary,monthly=summarize(p)
    for row in summary.itertuples():
        x=p[p.strategy.eq(row.strategy)];np.testing.assert_allclose(row.mean_AR_pct,100*np.where(x.pred==1,x.realized_return,-x.realized_return).mean(),atol=1e-12)
        assert row.correct_stockdays==int(x.pred.eq(x.y).sum())
    p.to_csv(private/'stockday_predictions.csv',index=False);daily.to_csv(private/'daily_metrics.csv',index=False);pd.DataFrame(logs).to_csv(private/'fit_log.csv',index=False)
    summary.to_csv(out/'summary.csv',index=False);monthly.to_csv(out/'monthly_summary.csv',index=False)
    weekday=[]
    for (name,wd),x in daily.groupby(['strategy',daily.date.dt.weekday]):
        weekday.append(dict(strategy=name,weekday=int(wd),dates=len(x),stockdays=int(x.n.sum()),mean_AR_pct=100*x.ar.mean(),sum_daily_AR_pct=100*x.ar.sum(),accuracy_pct=100*x.correct.sum()/x.n.sum(),positive_AR_days=int(x.ar.gt(0).sum())))
    pd.DataFrame(weekday).to_csv(out/'weekday_summary.csv',index=False)
    # Equal-date descriptive returns, not a causal or predictive weekday claim.
    obs=[]
    actual=p[p.strategy.eq('D_control')]
    periods=[('current_stage',actual)]
    if stage=='validation':periods.append(('initial_train',d[d.date<'2026-09-01']))
    for label,x in periods:
        z=x.groupby('date').agg(market_return=('realized_return','mean'),up_fraction=('y','mean'));z['weekday']=z.index.weekday
        for wd,sub in z.groupby('weekday'):obs.append(dict(period=label,weekday=int(wd),dates=len(sub),mean_market_return_pct=100*sub.market_return.mean(),median_market_return_pct=100*sub.market_return.median(),positive_market_dates=int(sub.market_return.gt(0).sum()),mean_stock_up_pct=100*sub.up_fraction.mean()))
    pd.DataFrame(obs).to_csv(out/'actual_weekday_profile.csv',index=False)
    pivot=daily.pivot(index='date',columns='strategy',values='ar');n=len(pivot);rng=np.random.default_rng(20261116)
    starts=rng.integers(0,n,size=(3000,(n+4)//5));idx=((starts[:,:,None]+np.arange(5))%n).reshape(3000,-1)[:,:n];pairs=[]
    for name in STRATEGIES[1:]:
        delta=100*(pivot[name]-pivot.D_control);lo,hi=np.quantile(delta.to_numpy()[idx].mean(axis=1),[.025,.975]) if n>1 else (None,None)
        pairs.append(dict(strategy=name,mean_delta_pp=delta.mean(),sum_delta_pp=delta.sum(),ci95_low_pp=lo,ci95_high_pp=hi,win_days=int(delta.gt(1e-10).sum()),lose_days=int(delta.lt(-1e-10).sum()),tie_days=int(delta.abs().le(1e-10).sum())))
    pd.DataFrame(pairs).to_csv(out/'paired_comparison.csv',index=False)
    if stage=='validation':
        rank=summary.set_index('strategy').loc[STRATEGIES].sort_values('mean_AR_pct',ascending=False,kind='stable');selection=dict(selected_at_utc=now(),strategy=rank.index[0],rule=cfg['selection_rule'],summary_sha256=sha(out/'summary.csv'),code_sha256=sha(Path(__file__)),November_used_for_this_selection=False)
        dump(OUT/'selection.json',selection);cfg['selection_sha256']=sha(OUT/'selection.json')
    cfg.update(completed=True,completed_utc=now(),days=len(dates),fits=len(dates)*3,base_features=base,data_audit=audit,
        checks={'prefix_invariance':True,'target_day_outcome_invariance':True,'calendar_known_before_open':True,'independent_sklearn_first_day':True,'original_D_all_dates_reproduced':True,'independent_metric_recalculation':True,'strict_train_dates':True})
    if stage=='nov16':cfg['public_actual_sha256']=sha(ROOT/'data/live/E7.2_score_2026-11-16_public/public_scored_50stocks.csv')
    dump(out/'config.json',cfg)
    print(summary[['strategy','mean_AR_pct','accuracy_pct','positive_AR_days','predicted_up_pct']].to_string(index=False));print('SELECTION',selection)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['validation','test','nov16'],required=True);args=ap.parse_args();run(args.stage)
