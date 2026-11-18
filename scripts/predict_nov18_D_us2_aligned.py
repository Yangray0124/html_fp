"""E7.7 D_US2_aligned: same teacher-row NASDAQ/SP500, consistent train/forecast.
Fixed original D otherwise; preserve prior C and D forecasts. No Nov18 outcomes.
"""
import json,sys,shutil
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'experiments')]
from forecast_nov18 import teacher,prior_public
from predict_e7_1 import forecast_frame
from e6_0_daily_online import read_inputs,sha
from e7_2_public_futures import public_features,add_public,predict,PUBLIC
from collect_taifex_tx import parse
TARGET=pd.Timestamp('2026-11-18');PRIVATE=ROOT/'data/live/E7.7_forecast_2026-11-18';OUT=ROOT/'results/E7.7'
US2=['g_nasdaq_change','g_sp500_change']
def clock():
    t=pd.Timestamp.now(tz='Asia/Taipei');assert pd.Timestamp('2026-11-18 05:00',tz='Asia/Taipei')<=t<pd.Timestamp('2026-11-18 08:55',tz='Asia/Taipei'),'Pre-open generation only';return t

def align(d,g):
    d=d.copy();audit=[]
    for source,dest in [('^IXIC','g_nasdaq_change'),('^GSPC','g_sp500_change')]:
        s=g.set_index('date')[source].sort_index();s=s.where(s.gt(0)&np.isfinite(s)).dropna();f=pd.DataFrame({'source_date':s.index,dest:s.pct_change(fill_method=None).to_numpy()})
        m=pd.merge_asof(d[['date']].drop_duplicates().sort_values('date'),f,left_on='date',right_on='source_date',direction='backward',allow_exact_matches=True)
        assert (m.loc[m.source_date.notna(),'source_date']<=m.loc[m.source_date.notna(),'date']).all()
        d[dest]=d.date.map(m.set_index('date')[dest]);m['feature']=dest;audit.append(m)
    return d,pd.concat(audit,ignore_index=True)

def main():
    clock();PRIVATE.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
    snap=PRIVATE/'teacher_1118.zip'
    if not snap.exists():shutil.copyfile(ROOT/'data/1118.zip',snap)
    captured=clock().isoformat();raw,g,ids,_,prior_snap=teacher();new,ng,ni=read_inputs(ROOT/'data/fin_pred_data.zip',snap,TARGET);assert ids==ni
    for a,b,keys in [(raw,new,['date','stock_id']),(g,ng,['date'])]:
        a=a.set_index(keys).sort_index();b=b.set_index(keys).sort_index();ix=a.index.intersection(b.index);assert len(ix)==len(a);pd.testing.assert_frame_equal(a.loc[ix],b.loc[ix])
    target=new[new.date.eq(TARGET)];assert len(target)==50 and target[['etl:adj_open','etl:adj_close','y']].eq(-1).all().all(),'Expected only target placeholders; refuse unmarked outcome inspection'
    row=ng[ng.date.eq(TARGET)];assert len(row)==1 and row[['^IXIC','^GSPC']].gt(0).all().all()
    g=pd.concat([g,row],ignore_index=True).sort_values('date').reset_index(drop=True)
    # Cross-check supplied two current US closes with date-checked external snapshots.
    for key,source in [('nasdaq','^IXIC'),('sp500','^GSPC')]:
        q=json.loads((ROOT/f'data/live/E7.2_forecast_2026-11-18/us_check/{key}.json').read_text())['chart']['result'][0]
        assert str(pd.Timestamp(q['timestamp'][-1],unit='s',tz='UTC').tz_convert('America/New_York').date())=='2026-11-17'
        np.testing.assert_allclose(row[source].iloc[0],q['indicators']['quote'][0]['close'][-1],rtol=1e-8,atol=.01)
    md=json.loads((ROOT/'data/live/E7.2_forecast_2026-11-18/metadata.json').read_text());assert sha(ROOT/md['prediction_path'])==md['prediction_sha256']
    for p,h in md['source_sha256'].items():assert sha(ROOT/p)==h,p
    pub,paths=prior_public()
    for p,h in md['source_sha256'].items():
        if '/E7.2_forecast_2026-11-18/TX_' in p:
            path=ROOT/p;x=parse(path.read_bytes());session='一般' if 'TX_20261117_' in p else '盤後';x=x[x['交易時段'].eq(session)];pub=pd.concat([pub,x],ignore_index=True);paths.append(path)
    night=public_features(pub)
    with threadpool_limits(limits=4):
        tr,te,base=forecast_frame(raw,g,ids,TARGET);legacy,_=add_public(pd.concat([tr,te],ignore_index=True),night);cols=base+PUBLIC
        oldtr=legacy[legacy.date<TARGET];oldte=legacy[legacy.date.eq(TARGET)].set_index('stock_id').loc[ids].reset_index();oldscore,oldbeta,(oa,ob,oy,ow,op)=predict(oldtr,oldte,cols)
        saved=pd.read_csv(ROOT/'data/live/E7.2_forecast_2026-11-18/prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids];np.testing.assert_allclose(oldscore*100,saved.predicted_intraday_return_pct,rtol=1e-9,atol=1e-10)
        aligned,audit=align(legacy,g);train=aligned[aligned.date<TARGET];test=aligned[aligned.date.eq(TARGET)].set_index('stock_id').loc[ids].reset_index();assert len(train)==83374 and test.tx_night_missing.eq(0).all()
        unchanged=[c for c in cols if c not in US2];pd.testing.assert_frame_equal(oldtr[unchanged+['y','realized_return']].reset_index(drop=True),train[unchanged+['y','realized_return']].reset_index(drop=True));pd.testing.assert_frame_equal(oldte[unchanged],test[unchanged])
        score,beta,(a,b,y,w,pen)=predict(train,test,cols);ind=Ridge(alpha=w.sum()).fit(a/np.sqrt(pen),y,sample_weight=w);np.testing.assert_allclose(ind.predict(b/np.sqrt(pen))/100,score,rtol=1e-9,atol=1e-10)
        # Prefix test includes an artificial future US observation; current features unchanged.
        extra=g.tail(1).copy();extra['date']=TARGET+pd.Timedelta(days=1);extra[['^IXIC','^GSPC']]=999999.;future,_=align(legacy,pd.concat([g,extra],ignore_index=True));pd.testing.assert_frame_equal(aligned[cols],future[cols])
        for cutoff in pd.to_datetime(['2026-09-01','2026-11-17']):
            part,_=align(legacy[legacy.date<=cutoff],g[g.date<=cutoff]);pd.testing.assert_frame_equal(part[US2].reset_index(drop=True),aligned.loc[aligned.date<=cutoff,US2].reset_index(drop=True))
        rt,re,rb=forecast_frame(raw,g,ids,TARGET,2.);changed,_=add_public(pd.concat([rt,re],ignore_index=True),night);changed,_=align(changed,g);pd.testing.assert_frame_equal(aligned[cols].reset_index(drop=True),changed[cols].reset_index(drop=True))
    clock();pred=(score>0).astype(int);assert np.isfinite(score).all() and len(pred)==50
    path=PRIVATE/'prediction_2026-11-18_E7.7_D_US2_aligned.csv';csv=pd.DataFrame({'id':ids,'2026-11-18':pred}).to_csv(index=False)
    if path.exists():assert path.read_text()==csv,'Refuse to overwrite a different frozen forecast'
    else:path.write_text(csv)
    details=pd.DataFrame({'id':ids,'name':saved.name.to_numpy(),'prediction':pred,'predicted_intraday_return_pct':100*score});details.to_csv(PRIVATE/'prediction_details.csv',index=False)
    test[['stock_id']+cols].to_csv(PRIVATE/'forecast_features.csv',index=False);pd.DataFrame({'feature':cols,'coefficient':beta}).to_csv(PRIVATE/'model_coefficients.csv',index=False);audit.to_csv(PRIVATE/'US2_source_alignment.csv',index=False)
    compare=details.copy();compare['original_D_prediction']=saved.prediction.to_numpy();compare['original_D_return_pct']=oldscore*100;compare.to_csv(PRIVATE/'comparison_with_original_D.csv',index=False)
    summary=pd.DataFrame([dict(strategy='original_D',predicted_up=int((oldscore>0).sum()),mean_predicted_return_pct=100*float(oldscore.mean())),dict(strategy='D_US2_aligned',predicted_up=int(pred.sum()),mean_predicted_return_pct=100*float(score.mean()))]);summary.to_csv(OUT/'forecast_2026-11-18_comparison.csv',index=False)
    record=dict(experiment='E7.7',strategy='D_US2_aligned',target_date='2026-11-18',generated_at_taipei=clock().isoformat(),status='pre-open separate input-alignment variant; not submitted',teacher_archive_captured_at_taipei=captured,user_reported_update_time='05:00 Taipei, not independently verified as original archive publication timestamp',train_max_date=str(train.date.max().date()),train_rows=len(train),features=70,lambda_value=1,rho_yesterday=.1,rho_night=1,time_scale_days=90,changed_features=US2,alignment_rule='NASDAQ/SP500 allow same teacher row date <= target for both training and prediction; other global fields retain original strictly earlier date rule; target stock placeholders excluded',predicted_up=int(pred.sum()),predicted_down=int(50-pred.sum()),prediction_path=str(path.relative_to(ROOT)),prediction_sha256=sha(path),US2_target_features=test[US2].iloc[0].to_dict(),original_D_sha256=md['prediction_sha256'],checks={'all_historical_common_rows_unchanged':True,'target_stock_rows_all_invalid_placeholders':True,'US2_levels_match_public_US_Nov17_close':True,'original_D_scores_reproduced':True,'only_two_features_changed_train_and_target':True,'prefix_and_future_US_invariance':True,'target_stock_placeholder_invariance':True,'independent_sklearn_solution':True,'preopen_before_0855':True},source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [snap,prior_snap,Path(__file__),ROOT/'scripts/forecast_nov18.py',ROOT/'scripts/predict_e7_1.py',ROOT/'experiments/e7_1_grouped_ridge.py',ROOT/'experiments/e7_2_public_futures.py',ROOT/'experiments/e6_0_daily_online.py',ROOT/'data/live/E7.2_forecast_2026-11-18/us_check/nasdaq.json',ROOT/'data/live/E7.2_forecast_2026-11-18/us_check/sp500.json',*paths]},limitations=['New alignment variant not yet evaluated on full historical validation/test; no claim of improved performance.','Same-date US2 historical alignment follows teacher convention confirmed on recent records, not a full historical publication/revision audit.','VIX unchanged because field definition differs from published close; other target global placeholders never used.','No Nov18 outcomes used, no platform submission, prior C/D files unchanged. No official Nov18 template supplied.'])
    (PRIVATE/'metadata.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');(OUT/'forecast_2026-11-18_metadata.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');print(json.dumps(record,ensure_ascii=False,indent=2));print(details.to_string(index=False));print('CHANGED');print(compare[compare.prediction.ne(compare.original_D_prediction)].to_string(index=False))
if __name__=='__main__':main()
