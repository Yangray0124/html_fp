"""Freeze updated Nov16 teacher data; score saved forecasts; prepare original D.
--forecast may run only Nov17 05:00 <= Taipei time < 08:55 with fresh TX data.
No scheduling or platform submission is performed.
"""
import argparse,json,sys,shutil,urllib.parse,urllib.request
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'experiments')]
from forecast_input_snapshots import stocks,public
from predict_e7_1 import forecast_frame
from e6_0_daily_online import read_inputs,sha
from e7_2_public_futures import predict,add_public,public_features,PUBLIC,SOURCE,LAMBDA,RHO
from collect_taifex_tx import parse,URL
TARGET=pd.Timestamp('2026-11-17');LAST=pd.Timestamp('2026-11-16')
PRIVATE=ROOT/'data/live/E7.2_forecast_2026-11-17';OUT=ROOT/'results/E7.2/2026-11-16_teacher'

def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def clock_guard():
    now=pd.Timestamp.now(tz='Asia/Taipei')
    assert pd.Timestamp('2026-11-17 05:00',tz='Asia/Taipei')<=now<pd.Timestamp('2026-11-17 08:55',tz='Asia/Taipei'),'Final original D requires completed Nov17 night, fresh download after 05:00, and generation before 08:55 Taipei.'
    return now

def load_teacher():
    snap=PRIVATE/'teacher_1116.zip'
    if not snap.exists():shutil.copyfile(ROOT/'data/1116.zip',snap)
    old,g,ids=stocks('2026-11-13');new,ng,nids=read_inputs(ROOT/'data/fin_pred_data.zip',snap,LAST);assert ids==nids
    for a,b,keys in [(old,new,['date','stock_id']),(g,ng,['date'])]:
        a=a.set_index(keys).sort_index();b=b.set_index(keys).sort_index();common=a.index.intersection(b.index)
        assert len(common)==len(a);pd.testing.assert_frame_equal(a.loc[common],b.loc[common])
    actual=new[new.date.eq(LAST)].copy();assert len(actual)==50 and set(actual.stock_id)==set(ids)
    assert actual[['etl:adj_open','etl:adj_close']].gt(0).all().all()
    assert np.isfinite(actual[['etl:adj_open','etl:adj_close']]).all().all()
    assert actual.y.eq(actual['etl:adj_close'].gt(actual['etl:adj_open']).astype(int)).all()
    raw=pd.concat([old,actual],ignore_index=True).sort_values(['date','stock_id']).reset_index(drop=True)
    g=pd.concat([g,ng[ng.date.eq(LAST)]],ignore_index=True).sort_values('date').reset_index(drop=True)
    assert raw.date.max()==g.date.max()==LAST
    return raw,g,ids,actual,snap

def score_teacher(actual,snap):
    prior=ROOT/'data/live/E7.2_forecast_2026-11-16';predpath=prior/'prediction_2026-11-16_E7.2_D.csv';meta=json.loads((prior/'metadata.json').read_text());assert sha(predpath)==meta['prediction_sha256']
    x=pd.read_csv(prior/'prediction_details.csv',dtype={'id':str}).merge(actual.rename(columns={'stock_id':'id'}),on='id',validate='one_to_one')
    x['return_pct']=100*(x['etl:adj_close']/x['etl:adj_open']-1)
    pub=pd.read_csv(ROOT/'data/live/E7.2_score_2026-11-16_public/public_scored_50stocks.csv',dtype={'id':str}).set_index('id').loc[x.id]
    assert np.array_equal(x.y.to_numpy(),pub.actual.to_numpy())
    maxdiff=float(np.max(np.abs(x.return_pct.to_numpy()-pub.return_pct.to_numpy())))
    candidates={'D_original':x.prediction.to_numpy(),'AlwaysDown':np.zeros(50,int),'AlwaysUp':np.ones(50,int)}
    mate=ROOT/'data/submission-2-2026-11-16.csv'
    if mate.exists():
        m=pd.read_csv(mate,encoding='utf-8-sig',dtype={'id':str});assert len(m)==m.id.nunique()==50 and set(m.id)==set(x.id) and m['2026-11-16'].isin([0,1]).all()
        candidates['Teammate']=m.set_index('id').loc[x.id,'2026-11-16'].to_numpy()
    rows=[]
    for name,p in candidates.items():
        rows.append(dict(strategy=name,correct=int((p==x.y).sum()),accuracy_pct=100*float((p==x.y).mean()),AR_pct=float(((2*p-1)*x.return_pct).mean()),predicted_up=int(p.sum())))
    x.to_csv(PRIVATE/'nov16_teacher_scored.csv',index=False)
    summary=dict(date='2026-11-16',status='Teacher adjusted-price local score; not a platform submission/status confirmation',scored_at_utc=datetime.now(timezone.utc).isoformat(),teacher_archive_sha256=sha(snap),prediction_sha256=sha(predpath),up=int(x.y.sum()),down=int((x.return_pct<0).sum()),flat=int((x.return_pct==0).sum()),max_public_vs_teacher_return_difference_pp=maxdiff,models=rows)
    if mate.exists():summary['teammate_csv_sha256']=sha(mate)
    dump(OUT/'summary.json',summary);pd.DataFrame(rows).to_csv(OUT/'summary.csv',index=False);print(json.dumps(summary,ensure_ascii=False,indent=2))

def download_tx(day):
    clock_guard();params=dict(down_type='1',commodity_id='TX',commodity_id2='',queryStartDate=day.strftime('%Y/%m/%d'),queryEndDate=day.strftime('%Y/%m/%d'))
    req=urllib.request.Request(URL,data=urllib.parse.urlencode(params).encode(),headers={'User-Agent':'Mozilla/5.0 (academic research)','Referer':'https://www.taifex.com.tw/cht/3/futDailyMarketView'})
    with urllib.request.urlopen(req,timeout=30) as response:body=response.read();status=response.status
    x=parse(body);assert len(x)>0 and x['契約'].eq('TX').all() and pd.to_datetime(x['交易日期']).eq(day).all()
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');p=PRIVATE/f'TX_{day:%Y%m%d}_{stamp}.csv';p.write_bytes(body)
    dump(p.with_suffix('.json'),dict(url=URL,params=params,http_status=status,downloaded_at_utc=datetime.now(timezone.utc).isoformat(),sha256=sha(p)))
    return x,p

def main(forecast=False):
    if forecast:clock_guard()  # Refuse before any forecast artifacts or downloads.
    PRIVATE.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((ROOT/'results/E7.2/config.json').read_text())
    for path in ['experiments/e7_2_public_futures.py','experiments/e7_1_grouped_ridge.py','experiments/e6_0_daily_online.py',str(SOURCE.relative_to(ROOT))]:assert sha(ROOT/path)==cfg['source_sha256'][path]
    assert LAMBDA==1 and RHO==.1
    raw,g,ids,actual,snap=load_teacher();score_teacher(actual,snap)
    if forecast:
        readiness=json.loads((ROOT/'results/E7.2/forecast_2026-11-17_readiness.json').read_text());assert readiness['teacher_archive_sha256']==sha(snap)
    night_raw=public(LAST)
    with threadpool_limits(limits=4):
        tr,te,base=forecast_frame(raw,g,ids,TARGET);tr2,te2,base2=forecast_frame(raw,g,ids,TARGET,2.)
        assert base==base2==cfg['base_features'];pd.testing.assert_frame_equal(te[base],te2[base]);pd.testing.assert_frame_equal(tr[base+['y','realized_return']],tr2[base+['y','realized_return']])
        rt,re,rb=forecast_frame(raw,g,ids,LAST);replay,_=add_public(pd.concat([rt,re],ignore_index=True),public_features(night_raw))
        rs,_,_=predict(replay[replay.date<LAST],replay[replay.date.eq(LAST)].set_index('stock_id').loc[ids].reset_index(),rb+PUBLIC)
        previous=pd.read_csv(ROOT/'data/live/E7.2_forecast_2026-11-16/prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids]
        np.testing.assert_allclose(rs,previous.predicted_intraday_return_pct/100,rtol=1e-9,atol=1e-10);assert np.array_equal(rs>0,previous.prediction)
        record=dict(target_date='2026-11-17',status='teacher data ready; waiting for completed target night; no forecast CSV generated',prepared_at_utc=datetime.now(timezone.utc).isoformat(),train_max_date=str(tr.date.max().date()),train_rows=len(tr),features=70,teacher_archive_sha256=sha(snap),teacher_snapshot=str(snap.relative_to(ROOT)),lambda_value=1,rho_yesterday=.1,rho_night=1,time_scale_days=90,
            snapshot_policy='Keep frozen 1112 history; append Nov13 from 1113 and Nov16 from frozen 1116 only. Ignore four backfilled historical placeholder/global dates.',checks={'common_historical_rows_unchanged':True,'teacher_50_valid_prices_labels':True,'original_D_Nov16_scores_reproduced':True,'target_placeholder_invariance':True,'train_dates_strictly_before_target':True},limitations=['Historical teacher/global publication and revision provenance still not fully audited.','No official Nov17 template supplied: fixed course ID order and date header.','No scheduler installed and no platform submission performed.'])
        te[['stock_id']+base].to_csv(PRIVATE/'prepared_base_features.csv',index=False)
        if not forecast:
            dump(ROOT/'results/E7.2/forecast_2026-11-17_readiness.json',record);print('READY',json.dumps(record,ensure_ascii=False));return
        # Prior day close is needed; preserve the previously frozen Nov16 night.
        day16,p16=download_tx(LAST);day17,p17=download_tx(TARGET)
        day16=day16[day16['交易時段'].eq('一般')];day17=day17[day17['交易時段'].eq('盤後')];assert len(day16)>0 and len(day17)>0
        night=public_features(pd.concat([night_raw,day16,day17],ignore_index=True))
        joined,alignment=add_public(pd.concat([tr,te],ignore_index=True),night);train=joined[joined.date<TARGET];test=joined[joined.date.eq(TARGET)].set_index('stock_id').loc[ids].reset_index();assert test.tx_night_missing.eq(0).all()
        score,beta,(a,b,y,w,pen)=predict(train,test,base+PUBLIC)
        independent=Ridge(alpha=w.sum()).fit(a/np.sqrt(pen),y,sample_weight=w);np.testing.assert_allclose(independent.predict(b/np.sqrt(pen))/100,score,rtol=1e-9,atol=1e-10)
        pred=(score>0).astype(int);assert len(pred)==50 and np.isfinite(score).all();clock_guard()
        path=PRIVATE/'prediction_2026-11-17_E7.2_D.csv';csv=pd.DataFrame({'id':ids,'2026-11-17':pred}).to_csv(index=False)
        if path.exists():assert path.read_text()==csv,'Refuse to overwrite a different saved forecast'
        else:path.write_text(csv)
        details=pd.DataFrame({'id':ids,'name':previous.name.to_numpy(),'prediction':pred,'predicted_intraday_return_pct':100*score});details.to_csv(PRIVATE/'prediction_details.csv',index=False)
        test[['stock_id']+base+PUBLIC].to_csv(PRIVATE/'forecast_features.csv',index=False);pd.DataFrame({'feature':base+PUBLIC,'coefficient':beta,'penalty_multiplier':pen}).to_csv(PRIVATE/'model_coefficients.csv',index=False);alignment.to_csv(PRIVATE/'public_alignment.csv',index=False)
        record.update(status='pre-open original D forecast saved; not submitted',generated_at_taipei=clock_guard().isoformat(),predicted_up=int(pred.sum()),predicted_down=int(50-pred.sum()),prediction_sha256=sha(path),prediction_path=str(path.relative_to(ROOT)),source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [snap,p16,p17,SOURCE,Path(__file__),ROOT/'scripts/forecast_input_snapshots.py',ROOT/'scripts/predict_e7_1.py',ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',ROOT/'data/1113.zip']},public_target=alignment[alignment.date.eq(TARGET)].astype(str).to_dict('records'))
        record['checks'].update(independent_sklearn_solution=True,target_night_complete_before_download=True,target_day_session_excluded=True)
        dump(PRIVATE/'metadata.json',record);dump(ROOT/'results/E7.2/forecast_2026-11-17_metadata.json',record);print(details.to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--forecast',action='store_true');args=p.parse_args();main(args.forecast)
