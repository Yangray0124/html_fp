"""Nov18 fixed C evening forecast and original D morning forecast. No submission."""
import argparse,json,sys,shutil,urllib.parse,urllib.request
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'experiments')]
from prepare_e7_2_nov17 import load_teacher as load_nov16
from forecast_input_snapshots import public
from predict_e7_1 import forecast_frame,fit_predict
from e6_0_daily_online import read_inputs,sha
from e7_2_public_futures import add_public,public_features,predict,PUBLIC,SOURCE,LAMBDA,RHO
from collect_taifex_tx import parse,URL
TARGET=pd.Timestamp('2026-11-18');LAST=pd.Timestamp('2026-11-17')
D_DIR=ROOT/'data/live/E7.2_forecast_2026-11-18';C_DIR=ROOT/'data/live/E7.1_forecast_2026-11-18_evening'
MANIFEST=ROOT/'results/E7.2/forecast_2026-11-18_readiness.json'

def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def now():return pd.Timestamp.now(tz='Asia/Taipei')
def guard_d():
    t=now();assert pd.Timestamp('2026-11-18 05:00',tz='Asia/Taipei')<=t<pd.Timestamp('2026-11-18 08:55',tz='Asia/Taipei'),'D requires finished Nov18 night and pre-08:55 generation';return t

def teacher():
    D_DIR.mkdir(parents=True,exist_ok=True);snap=D_DIR/'teacher_1117.zip'
    if not snap.exists():shutil.copyfile(ROOT/'data/1117.zip',snap)
    old,g,ids,_,_=load_nov16();new,ng,ni=read_inputs(ROOT/'data/fin_pred_data.zip',snap,LAST);assert ids==ni
    for a,b,keys in [(old,new,['date','stock_id']),(g,ng,['date'])]:
        a=a.set_index(keys).sort_index();b=b.set_index(keys).sort_index();ix=a.index.intersection(b.index);assert len(ix)==len(a);pd.testing.assert_frame_equal(a.loc[ix],b.loc[ix])
    actual=new[new.date.eq(LAST)].copy();assert len(actual)==actual.stock_id.nunique()==50 and set(actual.stock_id)==set(ids)
    assert actual[['etl:adj_open','etl:adj_close']].gt(0).all().all() and np.isfinite(actual[['etl:adj_open','etl:adj_close']]).all().all()
    assert actual.y.eq(actual['etl:adj_close'].gt(actual['etl:adj_open']).astype(int)).all()
    raw=pd.concat([old,actual],ignore_index=True).sort_values(['date','stock_id']).reset_index(drop=True)
    g=pd.concat([g,ng[ng.date.eq(LAST)]],ignore_index=True).sort_values('date').reset_index(drop=True);assert g.date.max()==raw.date.max()==LAST
    return raw,g,ids,actual,snap

def prior_public():
    md=json.loads((ROOT/'data/live/E7.2_forecast_2026-11-17/metadata.json').read_text());parts=[public('2026-11-16')];paths=[]
    for p,h in md['source_sha256'].items():
        if '/TX_20261116_' in p or '/TX_20261117_' in p:
            path=ROOT/p;assert sha(path)==h;d=parse(path.read_bytes());session='一般' if '/TX_20261116_' in p else '盤後';parts.append(d[d['交易時段'].eq(session)]);paths.append(path)
    return pd.concat(parts,ignore_index=True),paths

def inputs(snap,public_paths):
    files=['data/fin_pred_data.zip','data/1112.zip','data/1113.zip','data/live/E7.2_forecast_2026-11-17/teacher_1116.zip','data/live/E7.2/2026-11-13/TX_20261113.csv','data/live/E7.2_forecast_2026-11-16/TX_20261116.csv','scripts/prepare_e7_2_nov17.py','scripts/forecast_input_snapshots.py','scripts/predict_e7_1.py','scripts/collect_taifex_tx.py','experiments/e6_0_daily_online.py','experiments/e7_1_grouped_ridge.py','experiments/e7_2_public_futures.py','docs/TOP50_COMPANIES_TAIEX.md']
    return {str(p.relative_to(ROOT)):sha(p) for p in [*[ROOT/f for f in files],snap,SOURCE,Path(__file__),*public_paths]}

def verify_manifest():
    m=json.loads(MANIFEST.read_text())
    for p,h in m['source_sha256'].items():assert sha(ROOT/p)==h,p
    return m

def teacher_score(actual,snap):
    p=actual.set_index('stock_id');ids=p.index.tolist();r=100*(p['etl:adj_close']/p['etl:adj_open']-1);rows=[];hashes={}
    for key,folder in [('C_evening','E7.1_forecast_2026-11-17_evening'),('D_original','E7.2_forecast_2026-11-17')]:
        meta=json.loads((ROOT/'data/live'/folder/'metadata.json').read_text());fp=ROOT/meta['prediction_path'];assert sha(fp)==meta['prediction_sha256'];pred=pd.read_csv(fp,dtype={'id':str}).set_index('id').loc[ids,'2026-11-17'];rows.append(dict(strategy=key,correct=int(pred.eq(p.y).sum()),accuracy_pct=100*float(pred.eq(p.y).mean()),AR_pct=float(((2*pred.to_numpy()-1)*r.to_numpy()).mean()),predicted_up=int(pred.sum())));hashes[key]=sha(fp)
    pub=pd.read_csv(ROOT/'data/live/score_2026-11-17_public/scored_50stocks.csv',dtype={'id':str}).set_index('id').loc[ids];assert np.array_equal(p.y,pub.actual)
    diff=float(np.max(np.abs(r.to_numpy()-pub.return_pct.to_numpy())))
    out=ROOT/'results/E7.1/2026-11-17_teacher';out.mkdir(parents=True,exist_ok=True);pd.DataFrame(rows).to_csv(out/'summary.csv',index=False)
    dump(out/'summary.json',dict(date='2026-11-17',status='Local teacher adjusted-price confirmation; user reports C submission, exact platform file not verified',up=int(p.y.sum()),down=int((r<0).sum()),flat=int((r==0).sum()),models=rows,teacher_sha256=sha(snap),forecast_hashes=hashes,max_public_return_difference_pp=diff))
    print('TEACHER',rows,'public_delta_pp',diff,flush=True)

def check_frames(raw,g,ids):
    tr,te,base=forecast_frame(raw,g,ids,TARGET);tr2,te2,b2=forecast_frame(raw,g,ids,TARGET,2.);assert base==b2
    pd.testing.assert_frame_equal(tr[base+['realized_return','y']],tr2[base+['realized_return','y']]);pd.testing.assert_frame_equal(te[base],te2[base]);return tr,te,base

def replay(raw,g,ids,pub):
    tr,te,base=forecast_frame(raw,g,ids,LAST);j,_=add_public(pd.concat([tr,te],ignore_index=True),public_features(pub));score,_,_=predict(j[j.date<LAST],j[j.date.eq(LAST)].set_index('stock_id').loc[ids].reset_index(),base+PUBLIC)
    old=pd.read_csv(ROOT/'data/live/E7.2_forecast_2026-11-17/prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids];np.testing.assert_allclose(score*100,old.predicted_intraday_return_pct,rtol=1e-9,atol=1e-10);assert np.array_equal(score>0,old.prediction)
    gg=g.copy();gg.loc[gg.date>pd.Timestamp('2026-11-13'),['^IXIC','^GSPC','^VIX']]=np.nan;tr,te,base=forecast_frame(raw,gg,ids,LAST);score,_=fit_predict(tr,te,base)
    old=pd.read_csv(ROOT/'data/live/E7.1_forecast_2026-11-17_evening/prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids];np.testing.assert_allclose(score*100,old.predicted_intraday_return_pct,rtol=1e-9,atol=1e-10)

def save(version,score,beta,te,cols,ids,record):
    folder=C_DIR if version=='C' else D_DIR;folder.mkdir(parents=True,exist_ok=True);suffix='E7.1_C_evening' if version=='C' else 'E7.2_D';path=folder/f'prediction_2026-11-18_{suffix}.csv'
    pred=(score>0).astype(int);assert len(pred)==len(set(ids))==50 and np.isfinite(score).all()
    text=pd.DataFrame({'id':ids,'2026-11-18':pred}).to_csv(index=False)
    if path.exists():assert path.read_text()==text,'Refuse to overwrite frozen forecast'
    else:
        temp=path.with_suffix('.tmp');temp.write_text(text);temp.replace(path)
    names=pd.read_csv(ROOT/'data/live/E7.2_forecast_2026-11-17/prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids].name.to_numpy()
    details=pd.DataFrame({'id':ids,'name':names,'prediction':pred,'predicted_intraday_return_pct':100*score});details.to_csv(folder/'prediction_details.csv',index=False);te[['stock_id']+cols].to_csv(folder/'forecast_features.csv',index=False);pd.DataFrame({'feature':cols,'coefficient':beta}).to_csv(folder/'model_coefficients.csv',index=False)
    record.update(generated_at_taipei=now().isoformat(),predicted_up=int(pred.sum()),predicted_down=int(50-pred.sum()),prediction_sha256=sha(path),prediction_path=str(path.relative_to(ROOT)),status='pre-open forecast saved; not submitted to platform')
    dump(folder/'metadata.json',record);dump(ROOT/f'results/{"E7.1" if version=="C" else "E7.2"}/forecast_2026-11-18_{"evening_" if version=="C" else ""}metadata.json',record)
    check=pd.read_csv(path,dtype={'id':str});assert check.id.tolist()==ids and np.array_equal(check['2026-11-18'],pred);print('FORECAST',json.dumps(record,ensure_ascii=False),flush=True);print(details.to_string(index=False),flush=True)

def download(day):
    guard_d();params=dict(down_type='1',commodity_id='TX',commodity_id2='',queryStartDate=day.strftime('%Y/%m/%d'),queryEndDate=day.strftime('%Y/%m/%d'));req=urllib.request.Request(URL,data=urllib.parse.urlencode(params).encode(),headers={'User-Agent':'Mozilla/5.0 (academic research)','Referer':'https://www.taifex.com.tw/cht/3/futDailyMarketView'})
    with urllib.request.urlopen(req,timeout=30) as response:body=response.read();status=response.status
    x=parse(body);assert len(x)>0 and x['契約'].eq('TX').all() and pd.to_datetime(x['交易日期']).eq(day).all()
    path=D_DIR/f'TX_{day:%Y%m%d}_{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}.csv';path.write_bytes(body);dump(path.with_suffix('.json'),dict(url=URL,params=params,status=status,downloaded_at_taipei=now().isoformat(),sha256=sha(path)));return x,path

def main(mode):
    if mode=='D':guard_d();verify_manifest()
    else:assert pd.Timestamp('2026-11-17 13:30',tz='Asia/Taipei')<=now()<pd.Timestamp('2026-11-18 08:55',tz='Asia/Taipei')
    cfg=json.loads((ROOT/'results/E7.2/config.json').read_text());assert LAMBDA==1 and RHO==.1
    for f in ['experiments/e7_2_public_futures.py','experiments/e7_1_grouped_ridge.py','experiments/e6_0_daily_online.py',str(SOURCE.relative_to(ROOT))]:assert sha(ROOT/f)==cfg['source_sha256'][f]
    raw,g,ids,actual,snap=teacher();pub,pp=prior_public()
    with threadpool_limits(limits=4):
        replay(raw,g,ids,pub)
        gg=g.copy()
        if mode=='C':gg.loc[gg.date>pd.Timestamp('2026-11-16'),['^IXIC','^GSPC','^VIX']]=np.nan
        tr,te,base=check_frames(raw,gg,ids);assert base==cfg['base_features'];assert tr.date.max()==LAST and te.last_stock_source_date.eq(LAST).all()
        record=dict(target_date='2026-11-18',strategy='C_evening_US_through_Nov16' if mode=='C' else 'original_D',train_max_date=str(tr.date.max().date()),train_rows=len(tr),features=63 if mode=='C' else 70,lambda_value=1,rho_yesterday=.1,rho_other=1,time_scale_days=90,source_sha256=inputs(snap,pp),checks={'frozen_original_implementation':True,'historical_common_rows_unchanged':True,'original_D_Nov17_reproduced':True,'C_evening_Nov17_reproduced':True,'target_placeholder_invariance':True,'strict_training_dates':True},limitations=['Historical teacher/global session/publication/revision provenance remains incompletely audited.','No official Nov18 template supplied; fixed Top50 order and id/date header. No Nov18 target outcomes loaded; no platform submission.'])
        if mode=='C':
            teacher_score(actual,snap);score,beta=fit_predict(tr,te,base);record['checks']['independent_sklearn_solution']=True;record['US_source_max_date']='2026-11-16';record['limitations'].append('Evening C excludes teacher US rows dated Nov17 because session alignment is unverified; not identical to original morning C input timing.')
            assert now()<pd.Timestamp('2026-11-18 08:55',tz='Asia/Taipei');save('C',score,beta,te,base,ids,record)
            readiness=dict(target_date='2026-11-18',status='C saved; D waiting for completed target night',train_rows=len(tr),train_max_date=str(LAST.date()),source_sha256=inputs(snap,pp),checks=record['checks']);dump(MANIFEST,readiness)
        else:
            yesterday,p1=download(LAST);today,p2=download(TARGET);yesterday=yesterday[yesterday['交易時段'].eq('一般')];today=today[today['交易時段'].eq('盤後')];assert len(yesterday)>0 and len(today)>0
            night=public_features(pd.concat([pub,yesterday,today],ignore_index=True));j,alignment=add_public(pd.concat([tr,te],ignore_index=True),night);tr=j[j.date<TARGET];te=j[j.date.eq(TARGET)].set_index('stock_id').loc[ids].reset_index();assert te.tx_night_missing.eq(0).all()
            score,beta,(a,b,y,w,pen)=predict(tr,te,base+PUBLIC);m=Ridge(alpha=w.sum()).fit(a/np.sqrt(pen),y,sample_weight=w);np.testing.assert_allclose(m.predict(b/np.sqrt(pen))/100,score,rtol=1e-9,atol=1e-10)
            record['source_sha256'].update({str(p.relative_to(ROOT)):sha(p) for p in [p1,p2]});record['rho_night']=1;record['public_target']=alignment[alignment.date.eq(TARGET)].astype(str).to_dict('records');record['checks'].update(independent_sklearn_solution=True,target_night_finished=True,target_day_session_excluded=True);alignment.to_csv(D_DIR/'public_alignment.csv',index=False);guard_d();save('D',score,beta,te,base+PUBLIC,ids,record)
            # Put an up-to-date run note in both repository entry points; no git push from timer.
            note=f'> **11/18原D盤前預測已產生（{record["generated_at_taipei"]}）。** 完整夜盤已取得，{record["predicted_up"]} UP／{record["predicted_down"]} DOWN；train截至11/17，83,374股票日。原D固定設定，未提交平台；細節見results/E7.2/forecast_2026-11-18_metadata.json。\n\n'
            for f in ['README.md','docs/PROJECT_CONTEXT.md']:
                path=ROOT/f;text=path.read_text();header,rest=text.split('\n\n',1);path.write_text(header+'\n\n'+note+rest)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['C','D'],required=True);main(ap.parse_args().mode)
