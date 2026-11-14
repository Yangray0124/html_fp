"""E7.1 A yesterday features, B full Ridge, C full grouped Ridge. CPU only."""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.linalg import solve
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
from e6_0_daily_online import ROOT,BASE,EXTRA,COL,read_inputs,build_features,time_weights,summarize,sha

RHOS=[.1,.25,.5,1.,2.,4.]
LAMBDAS=[.001,.01,.1,1.]
YESTERDAY=['prev_intraday','prev_direction','prev_flat','prev_abs_return','prev_normalized_return',
 'prev_overnight','prev_close_position','prev_upper_wick','prev_lower_wick','prev_range',
 'prev_intraday_lag2','prev_intraday_lag3','prev_streak','prev_intraday_ma3','prev_intraday_ma5',
 'prev_market_return','prev_market_up','prev_peer_return','prev_peer_up','prev_relative_return']
OTHER_BASE=['foreign_net_to_volume','trust_net_to_volume','foreign_hold_delta','foreign_hold_level',
 'prev_volume_ratio20','prev_cc_vol20','prev_cc_momentum3','prev_cc_momentum5','prev_peer_foreign']

def features(raw,g):
    existing,audit=build_features(raw,g)
    good=raw['etl:adj_open'].gt(0)&raw['etl:adj_close'].gt(0)&np.isfinite(raw['etl:adj_open'])&np.isfinite(raw['etl:adj_close'])
    parts=[];extras=[]
    for sid,d in raw[good].groupby('stock_id',sort=True):
        d=d.sort_values('date');o=d['etl:adj_open'];c=d['etl:adj_close'];h=d['etl:adj_high'];l=d['etl:adj_low'];r=c/o-1
        validhl=h.ge(np.maximum(o,c))&l.le(np.minimum(o,c))&l.gt(0)
        h=h.where(validhl);l=l.where(validhl);span=(h-l).where(h>l)
        x=d[['date','stock_id']].copy();now={}
        now['direction']=r.gt(0).astype(float);now['flat']=r.eq(0).astype(float);now['abs_return']=r.abs()
        now['normalized_return']=r/r.rolling(20,min_periods=20).std().where(lambda s:s>1e-8)
        now['close_position']=(c-l)/span;now['upper_wick']=(h-np.maximum(o,c))/c;now['lower_wick']=(np.minimum(o,c)-l)/c
        now['range']=(h-l)/c
        direction=np.sign(r);runs=direction.ne(direction.shift()).cumsum();now['streak']=(direction.groupby(runs).cumcount()+1)*direction
        now['intraday_ma3']=r.rolling(3,min_periods=3).mean()
        for col,tag in [(COL['vol'],'volume'),('price:成交金額','amount'),('price:成交筆數','trades')]:
            v=d[col].where(d[col]>0)
            if tag!='volume':now[tag+'_ratio20']=v/v.rolling(20,min_periods=20).mean()
            now[tag+'_change']=v.pct_change(fill_method=None)
        amount=d['price:成交金額'].where(d['price:成交金額']>0);trades=d['price:成交筆數'].where(d['price:成交筆數']>0)
        avg=amount/trades;now['amount_per_trade_ratio20']=avg/avg.rolling(20,min_periods=20).mean()
        v=d[COL['vol']].where(d[COL['vol']]>0)
        for tag,col in [('foreign',COL['foreign']),('trust',COL['trust']),('dealer_a',COL['dealer_a']),('dealer_b',COL['dealer_b'])]:
            ratio=(d[col]/v).clip(-5,5)
            if tag.startswith('dealer'):now[tag+'_ratio']=ratio
            for n in [3,5]:now[tag+f'_ratio_ma{n}']=ratio.rolling(n,min_periods=n).mean()
        hold=d[COL['hold']].where(d[COL['hold']]>=0);now['hold_change5']=hold.diff(5)
        # Preserve provided indicators without mixing unknown SMA price basis with adjusted close.
        rsi=d.RSI.where(d.RSI.between(0,100));sma=d.SMA.where(d.SMA>0);mid=d.BBANDS_mid.where(d.BBANDS_mid>0)
        now['rsi']=rsi;now['rsi_change']=rsi.diff();now['sma_change']=sma.pct_change(fill_method=None)
        now['macd_relative']=d.MACD/sma;now['atr_relative']=d.ATR.where(d.ATR>=0)/sma
        now['bb_upper_relative']=d.BBANDS_upper.where(d.BBANDS_upper>0)/mid-1
        now['bb_lower_relative']=d.BBANDS_lower.where(d.BBANDS_lower>0)/mid-1
        now['bb_mid_change']=mid.pct_change(fill_method=None)
        for n in [10,20]:now[f'cc_momentum{n}']=c/c.shift(n)-1
        for name,series in now.items():x['prev_'+name]=series.shift(1)
        extras=[k for k in x if k not in ['date','stock_id']];parts.append(x)
    d=existing.merge(pd.concat(parts),on=['date','stock_id'],validate='one_to_one')
    # Conservative source rule: ALL six global series must have a teacher row date < target date.
    gg=g.sort_values('date').copy();globalcols=[]
    for source,tag in [('^IXIC','nasdaq'),('^GSPC','sp500'),('^VIX','vix'),('^TWII','taiex'),('^KS11','kospi'),('TX_OI','txoi')]:
        vals=gg.set_index('date')[source];vals=vals.where(np.isfinite(vals)&vals.gt(0)).dropna()
        ff=pd.DataFrame({'global_source_date':vals.index,'g_'+tag+'_change':vals.pct_change(fill_method=None).values})
        cols=['g_'+tag+'_change']
        if tag=='vix':ff['g_vix_level']=vals.values;cols+=['g_vix_level']
        mapped=pd.merge_asof(d[['date']].sort_values('date'),ff,left_on='date',right_on='global_source_date',direction='backward',allow_exact_matches=False)
        assert (mapped.global_source_date.dropna()<mapped.loc[mapped.global_source_date.notna(),'date']).all()
        # data already date/stock sorted, duplicates preserved by stable left-date mapping.
        lookup=mapped.drop_duplicates('date').set_index('date')
        for col in cols:d[col]=d.date.map(lookup[col]);globalcols.append(col)
    other=OTHER_BASE+[c for c in extras if c not in YESTERDAY]+globalcols
    assert len(set(YESTERDAY+other))==len(YESTERDAY+other)
    d[YESTERDAY+other]=d[YESTERDAY+other].replace([np.inf,-np.inf],np.nan)
    d=d[d.prev_intraday.notna()].reset_index(drop=True)
    return d,YESTERDAY+other,audit

def prepare(tr,te,cols,w):
    a=tr[cols].to_numpy(float);b=te[cols].to_numpy(float)
    med=np.nanmedian(a,axis=0);med=np.where(np.isfinite(med),med,0)
    a=np.where(np.isnan(a),med,a);b=np.where(np.isnan(b),med,b)
    mu=np.average(a,axis=0,weights=w);sd=np.sqrt(np.average((a-mu)**2,axis=0,weights=w));sd=np.where(sd>1e-10,sd,1)
    a=np.clip((a-mu)/sd,-10,10);b=np.clip((b-mu)/sd,-10,10)
    center=np.average(a,axis=0,weights=w);a-=center;b-=center
    return a,b

def name_for(group,lam,rho):return f'{group}_lambda{lam:g}_rho{rho:g}'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--limit-days',type=int,default=0)
    ap.add_argument('--outdir',type=Path,default=ROOT/'results/E7.1');ap.add_argument('--private-dir',type=Path,default=ROOT/'data/live/E7.1');args=ap.parse_args()
    args.outdir.mkdir(parents=True,exist_ok=True);args.private_dir.mkdir(parents=True,exist_ok=True)
    raw,g,ids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',pd.Timestamp('2026-11-12'))
    data,cols,audit=features(raw,g)
    for t in pd.to_datetime(['2026-09-01','2026-10-27','2026-11-12']):
        p,_,_=features(raw[raw.date<=t],g[g.date<=t]);expected=data[data.date<=t].reset_index(drop=True)
        pd.testing.assert_frame_equal(p[cols],expected[cols])
        changed=raw[raw.date<=t].copy();idx=changed.date.eq(t)
        changed.loc[idx,'etl:adj_close']=changed.loc[idx,'etl:adj_open']*1.03;changed.loc[idx,'y']=1
        changed.loc[idx,'etl:adj_high']=changed.loc[idx,'etl:adj_close'];changed.loc[idx,'etl:adj_low']=changed.loc[idx,'etl:adj_open']
        # All non-date/id current stock fields can change without altering forecast features.
        for c in changed.columns:
            if c not in ['date','stock_id','etl:adj_close','etl:adj_open','etl:adj_high','etl:adj_low','y']:changed.loc[idx,c]=123.
        gm=g[g.date<=t].copy();gm.loc[gm.date.eq(t),gm.columns!='date']=123.
        mut,_,_=features(changed,gm)
        pd.testing.assert_frame_equal(mut.loc[mut.date.eq(t),cols].reset_index(drop=True),expected.loc[expected.date.eq(t),cols].reset_index(drop=True))
    dates=sorted(data.loc[data.date>='2026-09-01','date'].unique());dates=dates[:args.limit_days] if args.limit_days else dates
    specs=[('A',l,1.) for l in LAMBDAS]+[('B' if rho==1 else 'C',l,rho) for l in LAMBDAS for rho in RHOS]
    config=dict(experiment='E7.1',completed=False,start='2026-09-01',end='2026-11-12',days=len(dates),
        feature_groups={'yesterday':YESTERDAY,'other':[c for c in cols if c not in YESTERDAY]},
        lambdas=LAMBDAS,rhos=RHOS,specifications=specs,scale_days=90,
        objective='sum(w*(100*r-intercept-Xbeta)^2)/sum(w) + lambda*(rho*sum(beta_yesterday^2)+sum(beta_other^2)); intercept unpenalized',
        preprocessing='Train-only median, weighted mean/std, z clipped [-10,10], weighted recenter for intercept. Same for all rho/lambda.',
        global_rule='All global source teacher row dates strictly < target; no same-date US input. Conservative extra lag vs original E6.',
        technical_indicators='Provided RSI, SMA pctchange, MACD/SMA, ATR/SMA, upper/mid-1, lower/mid-1, mid pctchange, all stock-lagged. No adjusted-close versus unknown indicator price-basis ratios.',
        source_sha256={p:sha(ROOT/p) for p in ['data/fin_pred_data.zip','data/1112.zip','experiments/e7_1_grouped_ridge.py','experiments/e6_0_daily_online.py']},
        data_audit=audit,checks={'prefix_invariance':True,'all_current_stock_and_global_features_perturbed':True},
        cautions=['Already inspected development validation; rho/lambda selection here is not independent testing.',
        'Published-time and snapshot revisions not fully audited. Conservative date lag is not a complete publication-time audit.',
        'Fixed broad industry mapping; correlated features prevent causal coefficient interpretation.',
        'A vs B tests all other features together. B vs C changes only group penalty.',
        'No new external sources or future submission.'])
    (args.outdir/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    outputs=[];logs=[];coefficients=[];k=len(YESTERDAY)
    with threadpool_limits(limits=4):
        for i,date in enumerate(dates):
            date=pd.Timestamp(date);tr=data[data.date<date];te=data[data.date.eq(date)]
            assert len(te)==50 and set(te.stock_id)==set(ids)
            w=time_weights(tr.date,date,90);a,b=prepare(tr,te,cols,w)
            y=100*tr.realized_return.to_numpy();ym=np.average(y,weights=w);yc=y-ym
            gram=a.T@(w[:,None]*a)/w.sum();rhs=a.T@(w*yc)/w.sum()
            for group,lam,rho in specs:
                n=k if group=='A' else len(cols);penalty=np.ones(n);penalty[:k]=rho
                beta=solve(gram[:n,:n]+lam*np.diag(penalty),rhs[:n],assume_a='pos');score=(ym+b[:,:n]@beta)/100
                if i==0:
                    # Independent sklearn formulation of generalized Ridge; scaling AFTER standardization.
                    root=np.sqrt(penalty);model=Ridge(alpha=lam*w.sum(),fit_intercept=True)
                    model.fit(a[:,:n]/root,y,sample_weight=w)
                    np.testing.assert_allclose(model.predict(b[:,:n]/root)/100,score,rtol=1e-9,atol=1e-10)
                name=name_for(group,lam,rho);x=te[['date','stock_id','y','realized_return']].copy()
                x['strategy']=name;x['score']=score;x['pred']=(score>0).astype(int);outputs.append(x)
                logs.append(dict(strategy=name,date=str(date.date()),train_rows=len(tr),train_max_date=str(tr.date.max().date()),
                    yesterday_coef_norm=float(np.linalg.norm(beta[:k])),other_coef_norm=float(np.linalg.norm(beta[k:]))))
                coefficients.extend(dict(strategy=name,date=str(date.date()),feature=c,coefficient=float(v)) for c,v in zip(cols[:n],beta))
            print(f'DAY {i+1}/{len(dates)} {date.date()} train={len(tr)} fits={len(specs)} features={k}/{len(cols)}',flush=True)
    # Reuse existing controls on exactly these dates, never refit/select on current outcomes.
    controlpath=ROOT/'data/live/E7.0/stockday_predictions.csv';controls=pd.read_csv(controlpath,dtype={'stock_id':str},parse_dates=['date'])
    controls=controls[controls.strategy.isin(['Yesterday','ReverseYesterday','AlwaysDown','AlwaysUp','Transition_sector','R14_mixed','BCE28_return_cap99','H14_uniform_control'])&controls.date.isin(dates)]
    predictions=pd.concat([*outputs,controls[['date','stock_id','y','realized_return','strategy','score','pred']]],ignore_index=True)
    assert not predictions.duplicated(['strategy','date','stock_id']).any()
    assert predictions.groupby(['strategy','date']).size().eq(50).all()
    assert predictions.groupby('strategy').size().eq(50*len(dates)).all()
    assert predictions.groupby(['date','stock_id']).y.nunique().eq(1).all()
    actual=predictions.groupby(['date','stock_id']).realized_return.agg(['min','max'])
    np.testing.assert_allclose(actual['min'],actual['max'],rtol=0,atol=1e-14)
    daily,summary,monthly=summarize(predictions)
    predictions.to_csv(args.private_dir/'stockday_predictions.csv',index=False);daily.to_csv(args.private_dir/'daily_metrics.csv',index=False)
    pd.DataFrame(logs).to_csv(args.private_dir/'fit_log.csv',index=False);co=pd.DataFrame(coefficients);co.to_csv(args.private_dir/'coefficients.csv',index=False)
    co.groupby(['strategy','feature']).coefficient.agg(['mean','std']).reset_index().to_csv(args.outdir/'coefficient_summary.csv',index=False)
    summary.to_csv(args.outdir/'summary.csv',index=False);monthly.to_csv(args.outdir/'monthly_summary.csv',index=False)
    # Match each C to B with same lambda, and B to A with same lambda.
    pivot=daily.pivot(index='date',columns='strategy',values='ar');n=len(pivot);rng=np.random.default_rng(20261114)
    starts=rng.integers(0,n,size=(3000,(n+4)//5));idx=((starts[:,:,None]+np.arange(5))%n).reshape(3000,-1)[:,:n];pairs=[]
    for group,lam,rho in specs:
        name=name_for(group,lam,rho)
        baseline=name_for('B' if group=='C' else 'A',lam,1.) if group!='A' else 'Yesterday'
        delta=(pivot[name]-pivot[baseline]).to_numpy();lo,hi=np.quantile(100*delta[idx].mean(axis=1),[.025,.975])
        pairs.append(dict(strategy=name,baseline=baseline,mean_delta_pp=100*delta.mean(),ci95_low_pp=lo,ci95_high_pp=hi))
    pd.DataFrame(pairs).to_csv(args.outdir/'paired_bootstrap_exploratory.csv',index=False)
    config.update(completed=True,fits_completed=len(logs),control_source_sha256=sha(controlpath));config['checks']['sklearn_equivalence_all_first_date_specs']=True
    (args.outdir/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    print(summary[['strategy','mean_AR_pct','accuracy_pct','positive_AR_days']].to_string(index=False),flush=True)

if __name__=='__main__':main()
