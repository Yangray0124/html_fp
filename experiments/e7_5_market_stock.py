"""E7.5 market + centered stock residuals. Sep-Oct validation; opened Nov test.
Two separate processes lock selection before November evaluation. CPU only.
"""
import argparse,json,sys,time
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.linalg import solve
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from lightgbm import LGBMRegressor
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experiments'),str(ROOT/'scripts')]
from e7_1_grouped_ridge import features,prepare,YESTERDAY
from e7_2_public_futures import public_features,add_public,PUBLIC,SOURCE
from e6_0_daily_online import read_inputs,time_weights,summarize,sha
from collect_taifex_tx import parse
OUT=ROOT/'results/E7.5';PRIVATE=ROOT/'data/live/E7.5'
GLOBAL=['g_nasdaq_change','g_sp500_change','g_vix_change','g_vix_level','g_taiex_change','g_kospi_change','g_txoi_change']
MARKET=['m_lag1','m_lag2','m_lag3','m_ma5','m_std20','m_up_lag1','m_dispersion_lag1']
STRATEGIES=['Market_only','Residual_Ridge','Residual_Huber','MarketStock_Ridge','MarketStock_Huber','Direct_Huber','D_matched','D_night01_matched']
ELIGIBLE=['Market_only','MarketStock_Ridge','MarketStock_Huber','Direct_Huber']
TREE=dict(objective='huber',alpha=.9,n_estimators=120,num_leaves=7,max_depth=3,min_child_samples=250,learning_rate=.04,reg_lambda=100,colsample_bytree=.8,random_state=42,n_jobs=1,verbosity=-1)

def now():return datetime.now(timezone.utc).isoformat()
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')

def public_input(end):
    x=pd.read_csv(SOURCE,dtype=str)
    if end>=pd.Timestamp('2026-11-13'):
        path=ROOT/'data/live/E7.2/2026-11-13/TX_20261113.csv'
        assert sha(path)==json.loads((path.parent/'download_metadata.json').read_text())['sha256']
        extra=parse(path.read_bytes());extra=extra[extra['交易時段'].eq('盤後')]
        x=pd.concat([x,extra],ignore_index=True)
    return x[pd.to_datetime(x['交易日期'])<=end].copy()

def build(raw,g,pub):
    d,base,audit=features(raw,g)
    assert len(base)==63
    s_cols=[c for c in base if c not in GLOBAL+['prev_market_return','prev_market_up']]
    m_cols=PUBLIC+GLOBAL+MARKET;assert len(s_cols)==54 and len(m_cols)==21
    # Aggregate only complete, valid fixed-universe dates. Lag via strict as-of join.
    valid=np.isfinite(raw['etl:adj_open'])&np.isfinite(raw['etl:adj_close'])&raw['etl:adj_open'].gt(0)&raw['etl:adj_close'].gt(0)
    v=raw[valid].copy();v['r']=v['etl:adj_close']/v['etl:adj_open']-1
    daily=v.groupby('date').agg(n=('stock_id','nunique'),m=('r','mean'),up=('y','mean'),disp=('r','std'))
    full=daily[daily.n.eq(50)].copy()
    mh=pd.DataFrame(index=full.index)
    mh['m_lag1']=full.m;mh['m_lag2']=full.m.shift(1);mh['m_lag3']=full.m.shift(2)
    mh['m_ma5']=full.m.rolling(5,min_periods=5).mean();mh['m_std20']=full.m.rolling(20,min_periods=20).std()
    mh['m_up_lag1']=full.up;mh['m_dispersion_lag1']=full.disp
    mh=mh.rename_axis('market_source_date').reset_index()
    mapping=pd.merge_asof(d[['date']].drop_duplicates().sort_values('date'),mh,left_on='date',right_on='market_source_date',direction='backward',allow_exact_matches=False)
    has=mapping.market_source_date.notna();assert (mapping.loc[has,'market_source_date']<mapping.loc[has,'date']).all()
    d=d.merge(mapping,on='date',validate='many_to_one')
    d,alignment=add_public(d,public_features(pub))
    counts=d.groupby('date').stock_id.nunique()
    excluded=counts[counts.ne(50)]
    d=d[d.date.isin(counts[counts.eq(50)].index)].sort_values(['date','stock_id']).reset_index(drop=True)
    d['market_target']=d.groupby('date').realized_return.transform('mean')
    d['residual_target']=d.realized_return-d.market_target
    assert d.groupby('date').stock_id.nunique().eq(50).all()
    np.testing.assert_allclose(d.groupby('date').residual_target.mean(),0,atol=1e-14)
    audit.update(incomplete_valid_raw_dates={str(t.date()):int(n) for t,n in daily.loc[daily.n.ne(50),'n'].items()},
                 excluded_incomplete_feature_dates={str(t.date()):int(n) for t,n in excluded.items()},
                 retained_dates=int(d.date.nunique()),retained_rows=len(d))
    return d,m_cols,s_cols,base+PUBLIC,audit,alignment

def center_dates(a,n=50):
    assert len(a)%n==0
    z=a.reshape(-1,n,a.shape[1]);z=z-z.mean(axis=1,keepdims=True)
    np.testing.assert_allclose(z.mean(axis=1),0,atol=1e-12)
    return z.reshape(a.shape)

def ridge(a,b,y,w,intercept=True,penalty=None):
    mu=float(np.average(y,weights=w)) if intercept else 0.
    penalty=np.ones(a.shape[1]) if penalty is None else penalty
    beta=solve(a.T@(w[:,None]*a)/w.sum()+np.diag(penalty),a.T@(w*(y-mu))/w.sum(),assume_a='pos')
    return mu+b@beta,beta

def predict(tr,te,mc,sc,dc,verify=False):
    assert tr.date.max()<te.date.iloc[0] and len(te)==50
    assert tr.groupby('date').size().eq(50).all()
    target=te.date.iloc[0];w=time_weights(tr.date,target,90)
    tm=tr.drop_duplicates('date');em=te.iloc[[0]];wm=time_weights(tm.date,target,90)
    a,b=prepare(tm,em,mc,wm);sa,sb=prepare(tr,te,sc,w)
    sa=center_dates(sa);sb=center_dates(sb)
    ym=100*tm.market_target.to_numpy();ys=100*tr.residual_target.to_numpy();y=100*tr.realized_return.to_numpy()
    market,bm=ridge(a,b,ym,wm)
    sr,bs=ridge(sa,sb,ys,w,intercept=False);sr-=sr.mean()
    huber=LGBMRegressor(**TREE).fit(sa,ys,sample_weight=w)
    sh=np.asarray(huber.predict(sb));sh-=sh.mean()
    ma=np.repeat(a,50,axis=0);mb=np.repeat(b,50,axis=0)
    direct=LGBMRegressor(**TREE).fit(np.column_stack([ma,sa]),y,sample_weight=w)
    direct_score=direct.predict(np.column_stack([mb,sb]))
    da,db=prepare(tr,te,dc,w);ds={}
    for rho,name in [(1.,'D_matched'),(.1,'D_night01_matched')]:
        pen=np.array([.1 if c in YESTERDAY else rho if c in PUBLIC else 1. for c in dc])
        ds[name],_=ridge(da,db,y,w,penalty=pen)
    if verify:
        check=Ridge(alpha=wm.sum()).fit(a,ym,sample_weight=wm)
        np.testing.assert_allclose(check.predict(b),market,rtol=1e-9,atol=1e-9)
        check=Ridge(alpha=w.sum(),fit_intercept=False).fit(sa,ys,sample_weight=w)
        np.testing.assert_allclose(check.predict(sb),sr,rtol=1e-9,atol=1e-9)
        combined=Ridge(alpha=w.sum()).fit(np.column_stack([ma,sa]),y,sample_weight=w)
        np.testing.assert_allclose(combined.predict(np.column_stack([mb,sb])),market[0]+sr,rtol=1e-9,atol=1e-9)
        np.testing.assert_allclose(ma.T@(w[:,None]*sa)/w.sum(),0,atol=1e-11)
    scores={'Market_only':np.full(50,market[0]),'Residual_Ridge':sr,'Residual_Huber':sh,
            'MarketStock_Ridge':market[0]+sr,'MarketStock_Huber':market[0]+sh,'Direct_Huber':direct_score,**ds}
    np.testing.assert_allclose(scores['MarketStock_Huber'].mean(),market[0],atol=1e-12)
    np.testing.assert_allclose(scores['MarketStock_Ridge'].mean(),market[0],atol=1e-12)
    return {k:v/100 for k,v in scores.items()},dict(market_pred=float(market[0]/100),residual_ridge=sr/100,residual_huber=sh/100)

def source_checks(raw,g,pub,d,mc,sc,dc,dates):
    for target in dates:
        sub=raw[raw.date<=target].copy();gg=g[g.date<=target].copy();pp=pub[pd.to_datetime(pub['交易日期'])<=target].copy()
        prefix,*_=build(sub,gg,pp)
        cols=list(dict.fromkeys(mc+sc+dc))
        pd.testing.assert_frame_equal(prefix[['date','stock_id']+cols].reset_index(drop=True),d.loc[d.date<=target,['date','stock_id']+cols].reset_index(drop=True))
        idx=sub.date.eq(target)
        for c in sub.columns:
            if c not in ['date','stock_id']:sub.loc[idx,c]=123.
        sub.loc[idx,'etl:adj_open']=100.;sub.loc[idx,'etl:adj_close']=103.;sub.loc[idx,'etl:adj_high']=103.;sub.loc[idx,'etl:adj_low']=100.;sub.loc[idx,'y']=1
        gg.loc[gg.date.eq(target),gg.columns!='date']=123.
        dd=pd.to_datetime(pp['交易日期']).eq(target)&pp['交易時段'].eq('一般')
        pp.loc[dd,['開盤價','最高價','最低價','收盤價','成交量']]='999999'
        changed,*_=build(sub,gg,pp)
        pd.testing.assert_frame_equal(changed.loc[changed.date.eq(target),cols].reset_index(drop=True),prefix.loc[prefix.date.eq(target),cols].reset_index(drop=True))
        pd.testing.assert_frame_equal(changed.loc[changed.date<target,cols+['realized_return','market_target','residual_target']].reset_index(drop=True),prefix.loc[prefix.date<target,cols+['realized_return','market_target','residual_target']].reset_index(drop=True))
    return dict(prefix_invariance=True,target_stock_global_and_day_futures_perturbation=True,past_training_labels_unchanged=True)

def run(stage,smoke=False):
    val=stage=='validation';end=pd.Timestamp('2026-10-31' if val else '2026-11-13');start=pd.Timestamp('2026-09-01' if val else '2026-11-01')
    name=stage+('_smoke' if smoke else '');out=OUT/name;private=PRIVATE/name
    out.mkdir(parents=True,exist_ok=True);private.mkdir(parents=True,exist_ok=True)
    selection=None
    if not val:
        selection=json.loads((OUT/'selection.json').read_text());oldcfg=json.loads((OUT/'validation/config.json').read_text())
        assert oldcfg['completed'] and sha(OUT/'selection.json')==oldcfg['selection_sha256']
        for p,h in oldcfg['source_sha256'].items():assert sha(ROOT/p)==h,p
        assert sha(OUT/'validation/summary.csv')==selection['validation_summary_sha256']
    # Validation loader filters every teacher row before feature creation.
    update=ROOT/('data/1112.zip' if val else 'data/1113.zip')
    paths=[ROOT/'data/fin_pred_data.zip',update,SOURCE,Path(__file__),ROOT/'experiments/e7_1_grouped_ridge.py',ROOT/'experiments/e7_2_public_futures.py',ROOT/'experiments/e6_0_daily_online.py']
    if not val:paths.extend([ROOT/'data/live/E7.2/2026-11-13/TX_20261113.csv',ROOT/'data/1112.zip'])
    cfg=dict(experiment='E7.5',stage=name,client_run_date='2026-11-16',started_utc=now(),completed=False,
        split={'initial_train_end':'2026-08-31','validation':'2026-09-01..2026-10-31','test':'2026-11-01..2026-11-13'},
        update_protocol='Daily expanding online fit on dates<t; each realized validation/test date may enter NEXT day training. Hyperparameters and selected architecture frozen after validation.',
        opened_test=True,selection_eligible=ELIGIBLE,lambda_market=1.,lambda_stock=1.,time_scale_days=90,tree_params=TREE,
        selection_rule='Highest Sep-Oct mean Signed AR among eligible new models; exact tie follows eligibility order. Also freeze best of the two decomposed variants. Controls/ablations reported, not used to retune.',
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},
        limitations=['November was already inspected and influenced prior designs; retrospective opened test, not pristine holdout.',
        'Historical public-data publication/revision and teacher indicator provenance caveats remain.',
        'No news, no new external sources, no platform submissions. Same fixed course Top50 universe.'])
    if selection:cfg['selection_sha256']=sha(OUT/'selection.json')
    dump(out/'config.json',cfg)
    raw,g,ids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',end)
    if not val:
        new,ng,nids=read_inputs(ROOT/'data/fin_pred_data.zip',update,end);assert ids==nids
        old_index=raw.set_index(['date','stock_id']).sort_index();new_index=new.set_index(['date','stock_id']).sort_index()
        common=old_index.index.intersection(new_index.index)
        assert len(common)==len(old_index)
        pd.testing.assert_frame_equal(old_index.loc[common],new_index.loc[common])
        oldg=g.set_index('date').sort_index();newg=ng.set_index('date').sort_index();cg=oldg.index.intersection(newg.index)
        assert len(cg)==len(oldg);pd.testing.assert_frame_equal(oldg.loc[cg],newg.loc[cg])
        added=new_index.loc[new_index.index.difference(old_index.index)].reset_index()
        older=added[added.date<=raw.date.max()]
        audit_snapshot=dict(shared_stock_rows_identical=True,shared_global_rows_identical=True,
            ignored_historical_stock_additions={str(k.date()):int(v) for k,v in older.groupby('date').size().items()},
            ignored_historical_global_additions=[str(k.date()) for k in newg.index.difference(oldg.index) if k<=oldg.index.max()],
            policy='Freeze all historical rows from 1112.zip; append only dates after its final stock/global date from 1113.zip.')
        raw=pd.concat([raw,new[new.date>raw.date.max()]],ignore_index=True).sort_values(['date','stock_id']).reset_index(drop=True)
        g=pd.concat([g,ng[ng.date>g.date.max()]],ignore_index=True).sort_values('date').reset_index(drop=True)
        dump(out/'snapshot_append_audit.json',audit_snapshot)
        cfg['snapshot_append_policy']=audit_snapshot
    assert raw.date.max()<=end and g.date.max()<=end
    pub=public_input(end);d,mc,sc,dc,audit,alignment=build(raw,g,pub)
    dates=sorted(d.loc[d.date.between(start,end),'date'].unique());assert len(dates)==(39 if val else 10)
    if smoke:dates=dates[:1]
    assert d.loc[d.date.isin(dates),'tx_night_missing'].eq(0).all()
    cfg.update(feature_groups={'market':mc,'stock':sc,'D_control':dc},data_audit=audit,evaluation_dates=[str(pd.Timestamp(x).date()) for x in dates])
    dump(out/'config.json',cfg)
    # One date per stage covers prefix/current-outcome invariance of the new builder.
    checks=source_checks(raw,g,pub,d,mc,sc,dc,[pd.Timestamp(dates[-1])]) if not smoke else {}
    outputs=[];logs=[];diagnostics=[];manifest=[]
    with threadpool_limits(limits=4):
        for i,date in enumerate(dates):
            before=time.monotonic();date=pd.Timestamp(date)
            train=d[d.date<date].copy();test=d[d.date.eq(date)].copy();assert set(test.stock_id)==set(ids)
            # Inference receives no target-day outcomes or market/residual labels.
            inputs=test.drop(columns=['y','realized_return','market_target','residual_target'])
            scores,diag=predict(train,inputs,mc,sc,dc,verify=i==0)
            records=[]
            for strategy,score in scores.items():
                x=inputs[['date','stock_id']].copy();x['strategy']=strategy;x['score']=score;x['pred']=(score>0).astype(int);records.append(x)
            for strategy,score in [('AlwaysDown',np.full(50,-1.)),('AlwaysUp',np.ones(50)),('Yesterday',inputs.prev_direction.to_numpy()-.5)]:
                x=inputs[['date','stock_id']].copy();x['strategy']=strategy;x['score']=score;x['pred']=(score>0).astype(int);records.append(x)
            unscored=pd.concat(records,ignore_index=True);path=private/f'predictions_{date.date()}.csv';unscored.to_csv(path,index=False)
            manifest.append(dict(date=str(date.date()),sha256=sha(path),train_max_date=str(train.date.max().date()),train_rows=len(train)))
            scored=unscored.merge(test[['date','stock_id','y','realized_return']],on=['date','stock_id'],validate='many_to_one');outputs.append(scored)
            true_m=float(test.market_target.iloc[0]);u=test.residual_target.to_numpy()
            dr=dict(date=str(date.date()),market_pred=diag['market_pred'],market_actual=true_m,
                market_error=diag['market_pred']-true_m,market_direction_correct=int((diag['market_pred']>0)==(true_m>0)))
            for tag in ['ridge','huber']:
                r=diag['residual_'+tag];dr[tag+'_residual_rmse']=float(np.sqrt(np.mean((r-u)**2)))
                dr[tag+'_residual_spearman']=float(spearmanr(r,u).statistic) if np.ptp(r)>1e-14 and np.ptp(u)>1e-14 else np.nan
                dr[tag+'_residual_mean']=float(r.mean())
            diagnostics.append(dr)
            logs.append(dict(date=str(date.date()),train_rows=len(train),train_dates=train.date.nunique(),train_max_date=str(train.date.max().date()),primary_fits=6,elapsed_seconds=time.monotonic()-before))
            print(f'{name} {i+1}/{len(dates)} {date.date()} train={len(train)} time={logs[-1]["elapsed_seconds"]:.1f}s',flush=True)
    p=pd.concat(outputs,ignore_index=True);daily,summary,monthly=summarize(p)
    assert not p.duplicated(['strategy','date','stock_id']).any() and p.groupby(['strategy','date']).size().eq(50).all()
    for row in summary.itertuples():
        x=p[p.strategy.eq(row.strategy)];np.testing.assert_allclose(row.mean_AR_pct,100*np.mean(np.where(x.pred==1,x.realized_return,-x.realized_return)),atol=1e-12)
        assert row.correct_stockdays==int(x.pred.eq(x.y).sum())
        summary.loc[summary.strategy.eq(row.strategy),'up_recall_pct']=100*int((x.pred.eq(1)&x.y.eq(1)).sum())/int(x.y.eq(1).sum())
        q=daily[daily.strategy.eq(row.strategy)]
        summary.loc[summary.strategy.eq(row.strategy),'all_same_direction_days']=int(q.predicted_up.isin([0,50]).sum())
    p.to_csv(private/'stockday_predictions.csv',index=False);daily.to_csv(private/'daily_metrics.csv',index=False)
    summary.to_csv(out/'summary.csv',index=False);monthly.to_csv(out/'monthly_summary.csv',index=False)
    pd.DataFrame(logs).to_csv(private/'fit_log.csv',index=False);pd.DataFrame(diagnostics).to_csv(private/'component_daily.csv',index=False)
    dump(private/'prediction_manifest.json',manifest);alignment.to_csv(private/'public_alignment.csv',index=False)
    di=pd.DataFrame(diagnostics)
    comp=dict(days=len(di),market_MAE_pct=float(100*di.market_error.abs().mean()),market_RMSE_pct=float(100*np.sqrt(np.mean(di.market_error**2))),market_direction_accuracy_pct=float(100*di.market_direction_correct.mean()))
    for tag in ['ridge','huber']:
        comp[tag+'_mean_daily_spearman']=float(di[tag+'_residual_spearman'].mean());comp[tag+'_valid_spearman_days']=int(di[tag+'_residual_spearman'].notna().sum())
        comp[tag+'_residual_RMSE_pct']=float(100*np.sqrt(np.mean(di[tag+'_residual_rmse']**2)))
    dump(out/'component_summary.json',comp)
    pivot=daily.pivot(index='date',columns='strategy',values='ar');rng=np.random.default_rng(20261116);n=len(pivot)
    starts=rng.integers(0,n,size=(3000,(n+4)//5));idx=((starts[:,:,None]+np.arange(5))%n).reshape(3000,-1)[:,:n]
    pairs=[]
    for strategy in ['MarketStock_Ridge','MarketStock_Huber','Direct_Huber']:
        for baseline in ['D_matched','D_night01_matched','Market_only']+(['Direct_Huber'] if strategy!='Direct_Huber' else []):
            delta=100*(pivot[strategy]-pivot[baseline]);lo,hi=np.quantile(delta.to_numpy()[idx].mean(axis=1),[.025,.975]);best=delta.idxmax()
            pairs.append(dict(strategy=strategy,baseline=baseline,mean_delta_pp=delta.mean(),sum_delta_pp=delta.sum(),ci95_low_pp=lo,ci95_high_pp=hi,
                win_days=int((delta>1e-10).sum()),lose_days=int((delta < -1e-10).sum()),tie_days=int((delta.abs()<=1e-10).sum()),
                largest_gain_date=str(best.date()),largest_gain_pp=delta.loc[best],mean_delta_excluding_largest_gain_pp=delta.drop(best).mean() if n>1 else None))
    pd.DataFrame(pairs).to_csv(out/'paired_comparison.csv',index=False)
    if val and not smoke:
        rank=summary.set_index('strategy').loc[ELIGIBLE].sort_values('mean_AR_pct',ascending=False,kind='stable')
        split=summary.set_index('strategy').loc[['MarketStock_Ridge','MarketStock_Huber']].sort_values('mean_AR_pct',ascending=False,kind='stable')
        selection=dict(selected_at_utc=now(),selected_new_strategy=rank.index[0],selected_decomposed_strategy=split.index[0],validation_end='2026-10-31',validation_days=len(dates),
            eligible=ELIGIBLE,rule=cfg['selection_rule'],validation_summary_sha256=sha(out/'summary.csv'),code_sha256=sha(Path(__file__)),november_used_for_this_selection=False,
            caveat='November already opened in previous experiments; designs may be influenced by it.')
        dump(OUT/'selection.json',selection);cfg['selection_sha256']=sha(OUT/'selection.json')
    checks.update(market_residual_labels_centered=True,stock_features_and_predictions_centered=True,combined_mean_equals_market_prediction=True,
        independent_sklearn_and_pooled_linear_equivalence=True,target_labels_removed_from_predict_inputs=True,strict_train_date_cutoff=True,
        independent_metric_recalculation=True,primary_fits=len(logs)*6)
    cfg.update(completed=True,completed_utc=now(),checks=checks,days_completed=len(dates),primary_fits_completed=len(logs)*6)
    dump(out/'config.json',cfg)
    print(summary[['strategy','mean_AR_pct','accuracy_pct','positive_AR_days','predicted_up_pct']].to_string(index=False),flush=True)
    if selection:print('FROZEN SELECTION',json.dumps(selection),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['validation','test'],required=True);ap.add_argument('--smoke',action='store_true');args=ap.parse_args();run(args.stage,args.smoke)
