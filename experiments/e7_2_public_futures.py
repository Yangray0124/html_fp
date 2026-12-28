"""E7.2 D: frozen E7.1 C plus free official TX night-market information.
No Nov13 outcome archive is loaded. Fixed spec; no parameter sweep.
"""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.linalg import solve
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
from e7_1_grouped_ridge import features,prepare,YESTERDAY
from e6_0_daily_online import ROOT,read_inputs,time_weights,summarize,sha

PUBLIC=['tx_night_return','tx_night_vs_prev_day_close','tx_night_range','tx_night_close_position',
        'tx_night_volume_ratio20','tx_night_abs_return','tx_night_missing']
LAMBDA=1.;RHO=.1
SOURCE=ROOT/'data/live/E7.2/taifex/TX_all.csv'

def public_features(raw):
    d=raw.rename(columns={'交易日期':'date','到期月份(週別)':'contract','交易時段':'session','開盤價':'open','最高價':'high','最低價':'low','收盤價':'close','成交量':'volume'}).copy()
    d['date']=pd.to_datetime(d.date);d['contract']=d.contract.astype(str).str.strip();d=d[d.contract.str.fullmatch(r'\d{6}')]
    for c in ['open','high','low','close','volume']:d[c]=pd.to_numeric(d[c],errors='coerce')
    assert not d.duplicated(['date','contract','session']).any()
    day=d[d.session.eq('一般')&d.close.gt(0)][['date','contract','close']].rename(columns={'date':'day_source_date','close':'prev_day_close'})
    n=d[d.session.eq('盤後')&d.open.gt(0)&d.close.gt(0)&d.volume.gt(0)].copy()
    # Choose the nearest monthly contract using only the finished night session.
    n=n.sort_values(['date','contract']).drop_duplicates('date').sort_values('date')
    assert n.high.ge(n[['open','close']].max(axis=1)).all() and n.low.le(n[['open','close']].min(axis=1)).all()
    n=pd.merge_asof(n,day.sort_values('day_source_date'),left_on='date',right_on='day_source_date',by='contract',direction='backward',allow_exact_matches=False)
    matched=n.day_source_date.notna();assert (n.loc[matched,'day_source_date']<n.loc[matched,'date']).all()
    n['tx_night_return']=n.close/n.open-1
    n['tx_night_vs_prev_day_close']=n.close/n.prev_day_close-1
    n['tx_night_range']=(n.high-n.low)/n.open
    n['tx_night_close_position']=(n.close-n.low)/(n.high-n.low).where(n.high>n.low)
    n['tx_night_volume_ratio20']=n.volume/n.volume.rolling(20,min_periods=5).mean().shift(1)
    n['tx_night_abs_return']=n.tx_night_return.abs()
    n['tx_night_missing']=n[PUBLIC[:-1]].isna().any(axis=1).astype(float)
    # Conservative latest end bound: official attributed trading date 05:00 Taipei.
    # Weekend nights can actually end earlier. It is not a download publication timestamp.
    n['night_end_bound']=n.date+pd.Timedelta(hours=5)
    return n[['date','contract','day_source_date','night_end_bound']+PUBLIC]

def add_public(data,night,lagged=False):
    d=data.copy()
    if lagged:
        left=d[['date']].drop_duplicates().sort_values('date')
        mapping=pd.merge_asof(left,night.rename(columns={'date':'night_source_date'}).sort_values('night_source_date'),left_on='date',right_on='night_source_date',direction='backward',allow_exact_matches=False)
        mapping.loc[(mapping.date-mapping.night_source_date).dt.days>7,PUBLIC[:-1]]=np.nan
    else:
        mapping=d[['date']].drop_duplicates().merge(night.rename(columns={'date':'night_source_date'}),left_on='date',right_on='night_source_date',how='left',validate='one_to_one')
    mapping['tx_night_missing']=mapping[PUBLIC[:-1]].isna().any(axis=1).astype(float)
    present=mapping.night_source_date.notna()
    assert (mapping.loc[present,'night_end_bound']<mapping.loc[present,'date']+pd.Timedelta(hours=8,minutes=55)).all()
    d=d.merge(mapping[['date']+PUBLIC],on='date',how='left',validate='many_to_one')
    return d,mapping

def predict(tr,te,cols):
    w=time_weights(tr.date,te.date.iloc[0],90);a,b=prepare(tr,te,cols,w);y=100*tr.realized_return.to_numpy();ym=np.average(y,weights=w)
    penalty=np.ones(len(cols));penalty[:len(YESTERDAY)]=RHO
    beta=solve(a.T@(w[:,None]*a)/w.sum()+LAMBDA*np.diag(penalty),a.T@(w*(y-ym))/w.sum(),assume_a='pos')
    return (ym+b@beta)/100,beta,(a,b,y,w,penalty)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--limit-days',type=int,default=0);ap.add_argument('--outdir',type=Path,default=ROOT/'results/E7.2');ap.add_argument('--private-dir',type=Path,default=ROOT/'data/live/E7.2/evaluation');args=ap.parse_args()
    args.outdir.mkdir(parents=True,exist_ok=True);args.private_dir.mkdir(parents=True,exist_ok=True)
    raw,g,ids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',pd.Timestamp('2026-11-12'))
    data,basecols,baseaudit=features(raw,g)
    pubraw=pd.read_csv(SOURCE,dtype=str);pubraw=pubraw[pd.to_datetime(pubraw['交易日期'])<=pd.Timestamp('2026-11-12')]
    night=public_features(pubraw);aug,aligned=add_public(data,night);lag,lagaligned=add_public(data,night,True)
    # Source-causal tests. Today's day session and every future source row cannot affect today's inputs.
    for date in pd.to_datetime(['2026-09-01','2026-10-27','2026-11-12']):
        prefix=public_features(pubraw[pd.to_datetime(pubraw['交易日期'])<=date]);pd.testing.assert_frame_equal(prefix.reset_index(drop=True),night[night.date<=date].reset_index(drop=True))
        altered=pubraw.copy();idx=pd.to_datetime(altered['交易日期']).ge(date)&altered['交易時段'].eq('一般')
        altered.loc[idx,['開盤價','最高價','最低價','收盤價','成交量']]='999999'
        changed=public_features(altered)
        pd.testing.assert_frame_equal(changed.loc[changed.date.eq(date),PUBLIC].reset_index(drop=True),night.loc[night.date.eq(date),PUBLIC].reset_index(drop=True))
    night.to_csv(args.private_dir/'public_night_features.csv',index=False);aligned.to_csv(args.private_dir/'public_alignment.csv',index=False)
    dates=sorted(data.loc[data.date>='2026-09-01','date'].unique());dates=dates[:args.limit_days] if args.limit_days else dates
    validation=aligned[aligned.date.isin(dates)];coverage=dict(training_dates=int(aligned[aligned.date<'2026-09-01'].shape[0]),
        training_complete_dates=int(aligned.loc[aligned.date<'2026-09-01','tx_night_missing'].eq(0).sum()),
        validation_dates=len(validation),validation_complete_dates=int(validation.tx_night_missing.eq(0).sum()),
        missing_validation_dates=validation.loc[validation.tx_night_missing.eq(1),'date'].astype(str).tolist())
    assert coverage['validation_complete_dates']==len(dates),'Public features not complete on all evaluation dates'
    config=dict(experiment='E7.2',variant='D_public_TX_night',completed=False,lambda_value=LAMBDA,rho=RHO,scale_days=90,
        start='2026-09-01',end='2026-11-12',validation_days=len(dates),base_features=basecols,public_features=PUBLIC,
        strategies={'C_control':'Frozen E7.1 C, 63 features','D_public_night':'C + 7 public inputs (6 numerical + missing flag), same-date attributed night session','D_public_lagged':'Sensitivity: strictly previous attributed night date, max age 7 calendar days'},
        selection='No new lambda/rho/threshold/feature search; public inputs defined before D evaluation. Nov13 outcomes already seen but never loaded by this experiment.',
        contract_rule='Nearest monthly contract with valid traded night OHLC; choose using only night-session values, never future day volume.',
        timestamp_rule='Official attributed night date t ends no later than t 05:00 Taipei (weekends may end earlier). OHLC/volume disclosed during night trading. Historical download is retrospective, no original pre-open snapshot.',
        exclusions='No same-day daytime OHLC/volume, settlement, open interest, best quotes, historical extrema, Nov13 data, news/announcements without historical snapshots.',
        source_urls=['https://www.taifex.com.tw/cht/3/futDailyMarketView','https://www.taifex.com.tw/cht/3/futDataDown','https://www.taifex.com.tw/cht/4/tradingAndMargingControl'],
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [SOURCE,ROOT/'data/live/E7.2/taifex/manifest.json',ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',Path(__file__),ROOT/'experiments/e7_1_grouped_ridge.py',ROOT/'experiments/e6_0_daily_online.py']},
        coverage=coverage,base_data_audit=baseaudit,checks={'public_prefix_invariance':True,'same_day_day_session_mutation_invariance':True},
        limitations=['Sep-Nov12 is inspected development validation. Nov13 is already opened and cannot be made unseen.',
        'Historical market-end availability is supported by trading rules; original data download publication times and subsequent revisions are not fully audited.',
        'Base E7.1 indicators, global alignment, snapshot revision and fixed industry limitations remain.',
        'RSS and official announcement API work free but latest snapshots cannot be backfilled as historic pre-open observations. They are not D features.'])
    (args.outdir/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    outputs=[];logs=[];coeffs=[]
    with threadpool_limits(limits=4):
        for i,date in enumerate(dates):
            date=pd.Timestamp(date)
            for name,frame,cols in [('C_control',data,basecols),('D_public_night',aug,basecols+PUBLIC),('D_public_lagged',lag,basecols+PUBLIC)]:
                tr=frame[frame.date<date];te=frame[frame.date.eq(date)];assert len(te)==50 and set(te.stock_id)==set(ids)
                score,beta,cache=predict(tr,te,cols)
                if i==0:
                    a,b,y,w,penalty=cache;root=np.sqrt(penalty);model=Ridge(alpha=LAMBDA*w.sum());model.fit(a/root,y,sample_weight=w)
                    np.testing.assert_allclose(model.predict(b/root)/100,score,rtol=1e-9,atol=1e-10)
                x=te[['date','stock_id','y','realized_return']].copy();x['strategy']=name;x['score']=score;x['pred']=(score>0).astype(int);outputs.append(x)
                logs.append(dict(strategy=name,date=str(date.date()),train_rows=len(tr),train_max_date=str(tr.date.max().date())))
                coeffs.extend(dict(strategy=name,date=str(date.date()),feature=c,coefficient=float(v)) for c,v in zip(cols,beta))
            print(f'DAY {i+1}/{len(dates)} {date.date()}',flush=True)
    p=pd.concat(outputs,ignore_index=True)
    old=pd.read_csv(ROOT/'data/live/E7.1/stockday_predictions.csv',dtype={'stock_id':str},parse_dates=['date']);old=old[old.date.isin(dates)]
    prior=old[old.strategy.eq('C_lambda1_rho0.1')].sort_values(['date','stock_id']);replay=p[p.strategy.eq('C_control')].sort_values(['date','stock_id'])
    np.testing.assert_allclose(replay.score.to_numpy(),prior.score.to_numpy(),rtol=1e-9,atol=1e-10);assert np.array_equal(replay.pred,prior.pred)
    controls=old[old.strategy.isin(['R14_mixed','BCE28_return_cap99','H14_uniform_control','Transition_sector','Yesterday','AlwaysDown','AlwaysUp'])]
    p=pd.concat([p,controls],ignore_index=True);assert not p.duplicated(['strategy','date','stock_id']).any()
    assert p.groupby(['strategy','date']).size().eq(50).all();assert np.isfinite(p[['score','realized_return']]).all().all()
    daily,summary,monthly=summarize(p);p.to_csv(args.private_dir/'stockday_predictions.csv',index=False);daily.to_csv(args.private_dir/'daily_metrics.csv',index=False)
    pd.DataFrame(logs).to_csv(args.private_dir/'fit_log.csv',index=False);co=pd.DataFrame(coeffs);co.to_csv(args.private_dir/'coefficients.csv',index=False)
    co.groupby(['strategy','feature']).coefficient.agg(['mean','std']).reset_index().to_csv(args.outdir/'coefficient_summary.csv',index=False)
    summary.to_csv(args.outdir/'summary.csv',index=False);monthly.to_csv(args.outdir/'monthly_summary.csv',index=False)
    pivot=daily.pivot(index='date',columns='strategy',values='ar');n=len(pivot);rng=np.random.default_rng(20261114)
    starts=rng.integers(0,n,size=(3000,(n+4)//5));idx=((starts[:,:,None]+np.arange(5))%n).reshape(3000,-1)[:,:n];pairs=[]
    for name in ['D_public_night','D_public_lagged']:
        for baseline in ['C_control','R14_mixed','AlwaysDown']:
            delta=(pivot[name]-pivot[baseline]).to_numpy();lo,hi=np.quantile(100*delta[idx].mean(axis=1),[.025,.975])
            pairs.append(dict(strategy=name,baseline=baseline,mean_delta_pp=100*delta.mean(),ci95_low_pp=lo,ci95_high_pp=hi))
    pd.DataFrame(pairs).to_csv(args.outdir/'paired_bootstrap_exploratory.csv',index=False)
    config.update(completed=True,fits_completed=len(logs));config['checks'].update(frozen_C_predictions_reproduced=True,independent_sklearn_first_day=True)
    (args.outdir/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    print(summary[['strategy','mean_AR_pct','accuracy_pct','positive_AR_days']].to_string(index=False))

if __name__=='__main__':main()
