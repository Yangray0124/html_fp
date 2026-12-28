"""E6.0: daily predict-then-update development validation (CPU only).

Raw data and date/stock predictions stay in data/live (gitignored).
Each day refits from scratch using dates strictly before its prediction date.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import os
from pathlib import Path
import re
import time
import zipfile

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import PolynomialFeatures
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = ['us_nasdaq', 'us_vix_delta']
BASE = GLOBAL + ['prev_intraday', 'prev_overnight', 'foreign_net_to_volume',
    'trust_net_to_volume', 'dealer_net_to_volume', 'foreign_hold_delta',
    'foreign_hold_level', 'prev_tx_oi_change', 'prev_intraday_ma5',
    'prev_cc_vol20', 'prev_volume_ratio20', 'prev_cc_momentum5']
MARKET = ['prev_market_return', 'prev_market_up', 'prev_market_std',
    'prev_market_ma3', 'prev_market_ma5', 'prev_market_up_change', 'prev_market_up_ma5']
EXTRA = MARKET + ['prev_peer_return', 'prev_peer_up', 'prev_peer_foreign',
    'prev_relative_return', 'prev_intraday_lag2', 'prev_intraday_lag3', 'prev_cc_momentum3']
COL = dict(foreign='institutional_investors_trading_summary:外陸資買賣超股數(不含外資自營商)',
    trust='institutional_investors_trading_summary:投信買賣超股數',
    dealer_a='institutional_investors_trading_summary:自營商買賣超股數(自行買賣)',
    dealer_b='institutional_investors_trading_summary:自營商買賣超股數(避險)',
    hold='foreign_investors_shareholding:全體外資及陸資持股比率', vol='price:成交股數')

# Defined before evaluating September onward. Same tree complexity as E4.
SPECS = [dict(name='H14_uniform_control', model='huber', features='base', transform='raw', weight='uniform')]
for name, features, transform in [('H14_raw','base','raw'), ('H12_no_US','no_us','raw'),
    ('H28_context','context','raw'), ('H14_abs','base','abs'),
    ('H14_poly2','base','poly2'), ('H14_trig','base','trig'),
    ('H14_signed_square','base','signed_square'), ('H14_mixed','base','mixed')]:
    SPECS.append(dict(name=name, model='huber', features=features, transform=transform, weight='recency'))
for transform in ['raw','poly2','trig','mixed']:
    SPECS.append(dict(name='R14_'+transform, model='ridge', features='base', transform=transform, weight='recency'))
for transform in ['raw','poly2']:
    SPECS.append(dict(name='LR14_'+transform, model='logistic', features='base', transform=transform, weight='recency'))
SPECS.append(dict(name='BCE28_return_cap99',model='bce',features='context',transform='raw',weight='recency'))

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read_inputs(base_zip, update_zip, end):
    with zipfile.ZipFile(base_zip) as z:
        ids=list(map(str,json.loads(z.read('data/info.json'))['Top50@Y']))
    assert len(ids)==len(set(ids))==50
    stock_parts=[]; global_parts=[]
    for path in [base_zip,update_zip]:
        with zipfile.ZipFile(path) as z:
            g=pd.read_csv(io.BytesIO(z.read('data/global/global_data.csv')),parse_dates=['date'])
            global_parts.append(g[g.date<=end])
            for sid in ids:
                x=pd.read_csv(io.BytesIO(z.read(f'data/market/{sid}.csv')),parse_dates=['date'])
                x=x[x.date<=end].copy();x['stock_id']=sid;stock_parts.append(x)
    raw=pd.concat(stock_parts,ignore_index=True).sort_values(['date','stock_id'])
    g=pd.concat(global_parts,ignore_index=True).sort_values('date')
    # Do not silently choose between conflicting snapshots.
    assert not raw.duplicated(['date','stock_id']).any(), 'Overlapping stock snapshots'
    assert not g.date.duplicated().any(), 'Overlapping global snapshots'
    return raw,g,ids

def sector_map():
    result={}
    for line in (ROOT/'docs/TOP50_COMPANIES_TAIEX.md').read_text().splitlines():
        m=re.match(r'\|\s*\d+\s*\|\s*(\d{4})\s*\|\s*([^|]+)\|\s*([^|]+)',line)
        if m:result[m[1]]=m[3].strip()
    # Freeze a broad prior grouping; no outcome-based sector assignments.
    broad={'半導體':'semiconductor','金融':'finance','租賃／金融':'finance',
      '電信':'telecom','航運':'shipping','塑化':'materials','石化／能源':'materials',
      '鋼鐵':'materials','食品':'consumer','零售':'consumer','汽車':'consumer','遊戲／文化':'consumer'}
    return {sid:broad.get(sector,'electronics') for sid,sector in result.items()}

def build_features(raw, global_data):
    raw=raw.copy();g=global_data.copy();audit={}
    valid=np.isfinite(raw['etl:adj_open'])&np.isfinite(raw['etl:adj_close'])&raw['etl:adj_open'].gt(0)&raw['etl:adj_close'].gt(0)
    audit['invalid_price_rows']=int((~valid).sum())
    audit['invalid_price_dates']={str(k.date()):int(v) for k,v in raw.loc[~valid].groupby('date').size().items()}
    raw=raw.loc[valid].copy()
    computed=raw['etl:adj_close'].gt(raw['etl:adj_open']).astype(int)
    assert (computed.to_numpy()==raw.y.to_numpy()).all(), 'Supplied labels disagree with valid prices'
    raw['y']=computed
    for c in ['^IXIC','^VIX','TX_OI']:
        g[c]=g[c].where(np.isfinite(g[c])&g[c].gt(0))
    # Only use causal changes across successive valid observations of each series.
    for source,dest,kind in [('^IXIC','us_nasdaq','return'),('^VIX','us_vix_delta','diff'),('TX_OI','tx_oi_change','return')]:
        series=g.set_index('date')[source].dropna()
        changes=series.pct_change(fill_method=None) if kind=='return' else series.diff()
        g[dest]=g.date.map(changes)
    parts=[]
    for sid,d in raw.groupby('stock_id',sort=True):
        d=d.sort_values('date').copy();o=d['etl:adj_open'];c=d['etl:adj_close']
        v=d[COL['vol']].where(d[COL['vol']]>0);r=c/o-1;cc=c.pct_change(fill_method=None)
        d['realized_return']=r;d['prev_intraday']=r.shift(1)
        d['prev_overnight']=(o/c.shift(1)-1).shift(1)
        for dst,src in [('foreign_net_to_volume',d[COL['foreign']]),('trust_net_to_volume',d[COL['trust']]),('dealer_net_to_volume',d[COL['dealer_a']]+d[COL['dealer_b']])]:
            d[dst]=(src/v).clip(-5,5).shift(1)
        hold=d[COL['hold']].where(d[COL['hold']]>=0)
        d['foreign_hold_delta']=hold.diff().shift(1);d['foreign_hold_level']=hold.shift(1)
        d['prev_intraday_ma5']=r.rolling(5,min_periods=5).mean().shift(1)
        d['prev_cc_vol20']=cc.rolling(20,min_periods=20).std().shift(1)
        d['prev_volume_ratio20']=(v/v.rolling(20,min_periods=20).mean()).shift(1)
        d['prev_cc_momentum5']=(c/c.shift(5)-1).shift(1)
        d['prev_cc_momentum3']=(c/c.shift(3)-1).shift(1)
        d['prev_intraday_lag2']=r.shift(2);d['prev_intraday_lag3']=r.shift(3)
        d['raw_foreign_ratio']=(d[COL['foreign']]/v).clip(-5,5)
        d=d.merge(g[['date','us_nasdaq','us_vix_delta','tx_oi_change']],on='date',how='left').sort_values('date')
        d['prev_tx_oi_change']=d.tx_oi_change.shift(1)
        d['last_stock_source_date']=d.date.shift(1)
        parts.append(d)
    data=pd.concat(parts,ignore_index=True).sort_values(['date','stock_id']).reset_index(drop=True)
    market=data.groupby('date').agg(ret=('realized_return','mean'),up=('y','mean'),std=('realized_return','std'))
    m=pd.DataFrame(index=market.index)
    m[MARKET[0]]=market.ret.shift(1);m[MARKET[1]]=market.up.shift(1);m[MARKET[2]]=market['std'].shift(1)
    m[MARKET[3]]=market.ret.rolling(3,min_periods=3).mean().shift(1)
    m[MARKET[4]]=market.ret.rolling(5,min_periods=5).mean().shift(1)
    m[MARKET[5]]=market.up.diff().shift(1);m[MARKET[6]]=market.up.rolling(5,min_periods=5).mean().shift(1)
    data=data.merge(m,left_on='date',right_index=True,how='left')
    data['sector']=data.stock_id.map(sector_map());assert data.sector.notna().all()
    groups=data.groupby(['date','sector'])
    for source,dest in [('realized_return','peer_return'),('y','peer_up'),('raw_foreign_ratio','peer_foreign')]:
        count=groups[source].transform('count')-data[source].notna().astype(int)
        total=groups[source].transform('sum')-data[source].fillna(0)
        data[dest]=total/count.where(count>0)
        data['prev_'+dest]=data.groupby('stock_id')[dest].shift(1)
    data['prev_relative_return']=data.prev_intraday-data.prev_peer_return
    data[BASE+EXTRA]=data[BASE+EXTRA].replace([np.inf,-np.inf],np.nan)
    present=data.last_stock_source_date.notna()
    assert (data.loc[present,'last_stock_source_date']<data.loc[present,'date']).all()
    audit['valid_rows']=len(data);audit['sector_mapping']=sector_map()
    return data[['date','stock_id','y','realized_return','last_stock_source_date']+BASE+EXTRA],audit

def time_weights(dates, target, scale):
    age=(target-dates).dt.days.to_numpy(dtype=float)
    assert (age>0).all()
    w=1/(1+age/scale)**2
    return w/w.mean()

def weighted_scale(a,b,w):
    mean=np.average(a,axis=0,weights=w)
    sd=np.sqrt(np.average((a-mean)**2,axis=0,weights=w));sd=np.where(sd>1e-10,sd,1)
    return (a-mean)/sd,(b-mean)/sd

def design(train,test,cols,transform,model,w):
    a=train[cols].to_numpy(dtype=float);b=test[cols].to_numpy(dtype=float)
    med=np.nanmedian(a,axis=0);med=np.where(np.isfinite(med),med,0)
    a=np.where(np.isnan(a),med,a);b=np.where(np.isnan(b),med,b)
    if transform=='raw' and model in ['huber','bce']:return a,b
    a,b=weighted_scale(a,b,w)
    a=np.clip(a,-10,10);b=np.clip(b,-10,10)
    def expand(z):
        if transform=='raw':return z
        if transform=='abs':return np.column_stack([z,np.abs(z)])
        if transform=='signed_square':return np.column_stack([z,z*np.abs(z)])
        if transform=='trig':return np.column_stack([z,np.sin(z),np.cos(z)])
        if transform=='poly2':return PolynomialFeatures(2,include_bias=False).fit_transform(z)
        if transform=='mixed':
            interactions=np.column_stack([z[:,i]*z[:,j] for i,j in [(0,1),(0,2),(1,2),(2,3),(2,13)]])
            return np.column_stack([z,np.abs(z),z*np.abs(z),np.sin(z),np.cos(z),interactions])
        raise ValueError(transform)
    a,b=expand(a),expand(b)
    if model in ['ridge','logistic']:a,b=weighted_scale(a,b,w)
    assert np.isfinite(a).all() and np.isfinite(b).all()
    return a,b

def predict_one(spec,train,test,scale):
    start=time.perf_counter();target=test.date.iloc[0]
    w=np.ones(len(train)) if spec['weight']=='uniform' else time_weights(train.date,target,scale)
    cols=BASE if spec['features']=='base' else (BASE[2:] if spec['features']=='no_us' else BASE+EXTRA)
    a,b=design(train,test,cols,spec['transform'],spec['model'],w)
    params=dict(n_estimators=120,num_leaves=7,max_depth=3,min_child_samples=250,
        learning_rate=.04,reg_lambda=100,colsample_bytree=.8,random_state=42,n_jobs=1,verbosity=-1)
    if spec['model']=='huber':model=LGBMRegressor(objective='huber',alpha=.9,**params)
    elif spec['model']=='ridge':model=Ridge(alpha=100)
    elif spec['model']=='logistic':model=LogisticRegression(C=.1,max_iter=1000,tol=1e-5)
    else:
        model=LGBMClassifier(objective='binary',**params)
        magnitude=np.abs(train.realized_return.to_numpy())
        w=w*np.minimum(magnitude,np.quantile(magnitude,.99));w=w/w.mean()
    classification=spec['model'] in ['logistic','bce']
    y=train.y.to_numpy() if classification else train.realized_return.to_numpy()*100
    model.fit(a,y,sample_weight=w)
    score=model.predict_proba(b)[:,1] if classification else model.predict(b)/100
    pred=(score>=.5).astype(int) if classification else (score>0).astype(int)
    return spec['name'],score,pred,dict(strategy=spec['name'],date=str(target.date()),
        train_rows=len(train),train_max_date=str(train.date.max().date()),
        input_features=len(cols),expanded_features=a.shape[1],
        weight_ess=float(w.sum()**2/(w*w).sum()),fit_seconds=time.perf_counter()-start)

def integrity_checks(raw,g,data,start):
    t=data.loc[data.date>=start,'date'].min()
    prefix,_=build_features(raw[raw.date<=t],g[g.date<=t])
    expected=data[data.date<=t].reset_index(drop=True)
    pd.testing.assert_frame_equal(prefix.reset_index(drop=True),expected)
    changed=raw[raw.date<=t].copy();idx=changed.date.eq(t)
    changed.loc[idx,'etl:adj_close']=changed.loc[idx,'etl:adj_open']*1.03
    changed.loc[idx,'y']=1
    mutated,_=build_features(changed,g[g.date<=t])
    pd.testing.assert_frame_equal(mutated.loc[mutated.date.eq(t),BASE+EXTRA].reset_index(drop=True),
        expected.loc[expected.date.eq(t),BASE+EXTRA].reset_index(drop=True))
    assert time_weights(pd.Series(pd.to_datetime(['2026-08-30','2020-01-02'])),pd.Timestamp('2026-09-01'),90)[0]>1
    return dict(prefix_invariance='passed',same_day_outcome_invariance='passed',recency_weight_direction='passed')

def summarize(predictions):
    daily=[]
    for (strategy,date),g in predictions.groupby(['strategy','date']):
        r=g.realized_return.to_numpy();p=g.pred.to_numpy();pnl=(2*p-1)*r
        daily.append(dict(strategy=strategy,date=date,n=len(g),correct=int((p==g.y.to_numpy()).sum()),
          predicted_up=int(p.sum()),actual_up=int(g.y.sum()),ar=float(pnl.mean()),down_ar=float(-r.mean()),
          majority_direction_correct=int((p.mean()>.5)==(g.y.mean()>.5))))
    daily=pd.DataFrame(daily).sort_values(['strategy','date'])
    summaries=[];monthly=[]
    for strategy,g in daily.groupby('strategy'):
        curve=np.r_[1,np.cumprod(1+g.ar.to_numpy())];drawdown=curve/np.maximum.accumulate(curve)-1
        summaries.append(dict(strategy=strategy,days=len(g),correct_stockdays=int(g.correct.sum()),
          stockdays=int(g.n.sum()),accuracy_pct=100*g.correct.sum()/g.n.sum(),
          predicted_up_pct=100*g.predicted_up.sum()/g.n.sum(),
          positive_AR_days=int((g.ar>0).sum()),zero_AR_days=int((g.ar==0).sum()),
          majority_direction_correct_days=int(g.majority_direction_correct.sum()),
          all_50_correct_days=int((g.correct==g.n).sum()),
          days_accuracy_above_50pct=int((g.correct/g.n>.5).sum()),
          win_days_vs_down=int((g.ar>g.down_ar+1e-12).sum()),
          mean_AR_pct=100*g.ar.mean(),sum_daily_AR_pct=100*g.ar.sum(),
          illustrative_compound_pct=100*(curve[-1]-1),max_drawdown_pct=100*drawdown.min(),
          worst_day_AR_pct=100*g.ar.min()))
        for month,m in g.groupby(g.date.astype(str).str[:7]):
            monthly.append(dict(strategy=strategy,month=month,days=len(m),mean_AR_pct=100*m.ar.mean(),
              sum_daily_AR_pct=100*m.ar.sum(),accuracy_pct=100*m.correct.sum()/m.n.sum(),positive_AR_days=int((m.ar>0).sum())))
    return daily,pd.DataFrame(summaries).sort_values('mean_AR_pct',ascending=False),pd.DataFrame(monthly)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--base-zip',type=Path,default=ROOT/'data/fin_pred_data.zip')
    ap.add_argument('--update-zip',type=Path,default=ROOT/'data/1111.zip')
    ap.add_argument('--start',default='2026-09-01');ap.add_argument('--end',default='2026-11-11')
    ap.add_argument('--scale-days',type=float,default=90)
    ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--limit-days',type=int,default=0)
    ap.add_argument('--outdir',type=Path,default=ROOT/'results/E6.0')
    ap.add_argument('--private-dir',type=Path,default=ROOT/'data/live/E6.0')
    args=ap.parse_args();assert args.scale_days>0
    args.outdir.mkdir(parents=True,exist_ok=True);args.private_dir.mkdir(parents=True,exist_ok=True)
    start=pd.Timestamp(args.start);end=pd.Timestamp(args.end)
    raw,g,ids=read_inputs(args.base_zip,args.update_zip,end)
    data,audit=build_features(raw,g)
    checks=integrity_checks(raw,g,data,start)
    dates=sorted(data.loc[data.date>=start,'date'].unique())
    if args.limit_days:dates=dates[:args.limit_days]
    config=dict(experiment='E6.0',protocol='Predict all 50 first; append known labels after date; full refit each next date',
        start=args.start,end=args.end,scale_days=args.scale_days,weight_formula='(1 + calendar_age_days / scale_days)^(-2); normalize train-row mean to 1',
        strategies=SPECS,base_features=BASE,extra_features=EXTRA,validation_days=len(dates),
        tree_parameters=dict(n_estimators=120,num_leaves=7,max_depth=3,min_child_samples=250,
            learning_rate=.04,reg_lambda=100,colsample_bytree=.8,random_state=42,n_jobs=1,huber_alpha=.9),
        linear_parameters=dict(ridge_alpha=100,logistic_C=.1,logistic_max_iter=1000,logistic_tol=1e-5),
        transformations=dict(imputation='Unweighted training-only column median; all-missing column -> 0',
            scaling='Train-only time-weighted mean/std; clip z to [-10,10]; linear models rescale expanded columns',
            raw_tree='Median-imputed original features, no scaling/clipping',
            abs='[z, abs(z)]',signed_square='[z, z*abs(z)]',
            trig='[z, sin(z), cos(z)]; frequency 1 rad per training std',
            poly2='Degree 1 and 2 with all pair interactions, no bias; 119 columns',
            mixed='[z,abs(z),z*abs(z),sin(z),cos(z)] plus five predeclared pair interactions; 75 columns',
            bce_weights='time_weight * min(abs(train_return), unweighted train P99), normalize final mean to 1'),
        source_sha256={args.base_zip.name:sha(args.base_zip),args.update_zip.name:sha(args.update_zip)},
        source_code_sha256=sha(__file__),data_audit=audit,integrity_checks=checks,
        versions={},warnings=['September onward is development validation used for strategy selection, not untouched test.',
          'Course US date alignment and historical publication times not fully audited; this is retrospective date-causal validation.',
          'Current archive may contain revisions unavailable at historic forecast time.',
          'Frozen broad sectors use existing project taxonomy; not a point-in-time industry membership dataset.',
          'All earlier valid rows, including June-August labels, intentionally train under this new authorized protocol.',
          '12-feature control drops Nasdaq and VIX; not a reproduction of the unknown original live generator.',
          'Daily sum AR is sum of daily equal-weight 50-stock signed means, not a compounded return or official mean AR.'])
    import importlib.metadata
    config['versions']={k:importlib.metadata.version(k) for k in ['numpy','pandas','scikit-learn','lightgbm']}
    (args.outdir/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    outputs=[];fit_log=[]
    with threadpool_limits(limits=1),ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i,date in enumerate(dates):
            date=pd.Timestamp(date);tr=data[data.date<date];va=data[data.date.eq(date)]
            assert len(va)==50 and set(va.stock_id)==set(ids) and tr.date.max()<date
            futures=[pool.submit(predict_one,spec,tr,va,args.scale_days) for spec in SPECS]
            predictions=[]
            for f in futures:
                name,score,pred,log=f.result();fit_log.append(log);predictions.append((name,score,pred))
            for name,pred in [('AlwaysDown',np.zeros(50,int)),('AlwaysUp',np.ones(50,int)),('Yesterday',va.prev_intraday.gt(0).to_numpy(int))]:
                predictions.append((name,pred.astype(float),pred))
            for name,score,pred in predictions:
                result=va[['date','stock_id','y','realized_return']].copy()
                result['strategy']=name;result['score']=score;result['pred']=pred;outputs.append(result)
            pd.concat(outputs,ignore_index=True).to_csv(args.private_dir/'stockday_predictions.csv',index=False)
            pd.DataFrame(fit_log).to_csv(args.private_dir/'fit_log.csv',index=False)
            print(f'DAY {i+1}/{len(dates)} {date.date()} train={len(tr)} fits={len(SPECS)}',flush=True)
    predictions=pd.concat(outputs,ignore_index=True)
    daily,summary,monthly=summarize(predictions)
    daily.to_csv(args.private_dir/'daily_metrics.csv',index=False)
    summary.to_csv(args.outdir/'summary.csv',index=False)
    monthly.to_csv(args.outdir/'monthly_summary.csv',index=False)
    # Selection-aware caveat: exploratory paired date-block intervals, no search correction.
    pivot=daily.pivot(index='date',columns='strategy',values='ar').sort_index()
    rng=np.random.default_rng(20261112);n=len(pivot)
    starts=rng.integers(0,n,size=(3000,(n+4)//5))
    idx=((starts[:,:,None]+np.arange(5))%n).reshape(3000,-1)[:,:n]
    boots=[]
    for baseline in ['H14_uniform_control','H14_raw','AlwaysDown']:
        for name in pivot.columns:
            if name==baseline:continue
            delta=(pivot[name]-pivot[baseline]).to_numpy();samples=100*delta[idx].mean(axis=1)
            lo,hi=np.quantile(samples,[.025,.975])
            boots.append(dict(strategy=name,baseline=baseline,mean_delta_pp=100*delta.mean(),ci95_low_pp=lo,ci95_high_pp=hi))
    pd.DataFrame(boots).to_csv(args.outdir/'paired_bootstrap_exploratory.csv',index=False)
    config['completed']=True;config['fits_completed']=len(fit_log)
    config['first_training_rows']=fit_log[0]['train_rows'];config['last_training_rows']=fit_log[-1]['train_rows']
    (args.outdir/'config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    print(summary.to_string(index=False),flush=True)

if __name__=='__main__':main()
