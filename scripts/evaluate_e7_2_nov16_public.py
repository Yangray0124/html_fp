"""Score the frozen Nov16 D forecast against saved public regular-session prices.
This is provisional, not the teacher-adjusted-price competition score.
"""
import hashlib,json,io,zipfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
PRIVATE=ROOT/'data/live/E7.2_score_2026-11-16_public'
FORECAST=ROOT/'data/live/E7.2_forecast_2026-11-16'
OUT=ROOT/'results/E7.2/2026-11-16_public'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def number(x):return float(str(x).replace(',',''))
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    meta=json.loads((FORECAST/'metadata.json').read_text());path=FORECAST/'prediction_2026-11-16_E7.2_D.csv'
    assert sha(path)==meta['prediction_sha256']
    for key in ['twse','mis_direct','yahoo_8069','yahoo_3293']:
        source=json.loads((PRIVATE/f'{key}_metadata.json').read_text());assert sha(PRIVATE/f'{key}.json')==source['sha256']
    pred=pd.read_csv(path,dtype={'id':str});names=pd.read_csv(FORECAST/'prediction_details.csv',dtype={'id':str})[['id','name']]
    with zipfile.ZipFile(ROOT/'data/1116.zip') as z:
        for sid in pred.id:
            teacher=pd.read_csv(io.BytesIO(z.read(f'data/market/{sid}.csv')))
            target=teacher[teacher.date.eq('2026-11-16')]
            assert len(target)==1 and target[['etl:adj_open','etl:adj_close','y']].eq(-1).all().all(),'Teacher answers updated: score them separately instead of retaining placeholder claim'
    obj=json.loads((PRIVATE/'twse.json').read_text());assert obj['date']=='20261116' and obj['stat']=='OK'
    tab=next(t for t in obj['tables'] if '證券代號' in (t.get('fields') or []));d=pd.DataFrame(tab['data'],columns=tab['fields']);d=d[d['證券代號'].isin(pred.id)]
    assert len(d)==48
    rows=[dict(id=r['證券代號'],open=number(r['開盤價']),close=number(r['收盤價']),source='TWSE daily close') for _,r in d.iterrows()]
    mis=json.loads((PRIVATE/'mis_direct.json').read_text());assert mis['rtcode']=='0000'
    for r in mis['msgArray']:
        assert r['d']=='20261116' and r['t']=='13:30:00' and r['trade']['t']=='13:30:00' and r['c'] in ['8069','3293']
        assert number(r['z'])==number(r['trade']['z'])
        yahoo=json.loads((PRIVATE/f"yahoo_{r['c']}.json").read_text())['chart']['result'][0];q=yahoo['indicators']['quote'][0]
        idx=[i for i,t in enumerate(yahoo['timestamp']) if pd.Timestamp(t,unit='s',tz='UTC').tz_convert('Asia/Taipei').strftime('%Y%m%d')=='20261116'];assert len(idx)==1;i=idx[0]
        assert number(r['o'])==q['open'][i] and number(r['z'])==q['close'][i]
        rows.append(dict(id=r['c'],open=number(r['o']),close=number(r['z']),source='Official MIS OTC regular close 13:30; not after-hours oz'))
    actual=pd.DataFrame(rows);assert len(actual)==actual.id.nunique()==50 and set(actual.id)==set(pred.id)
    x=pred.rename(columns={'2026-11-16':'prediction'}).merge(names,on='id',validate='one_to_one').merge(actual,on='id',validate='one_to_one')
    assert np.isfinite(x[['open','close']]).all().all() and x[['open','close']].gt(0).all().all()
    x['return_pct']=100*(x.close/x.open-1);x['actual']=x.close.gt(x.open).astype(int);x['correct']=x.prediction.eq(x.actual)
    x['signed_contribution_pct']=(2*x.prediction-1)*x.return_pct
    x.to_csv(PRIVATE/'public_scored_50stocks.csv',index=False)
    summary=[]
    for name,p in [('D_original',x.prediction.to_numpy()),('AlwaysDown',np.zeros(50,int)),('AlwaysUp',np.ones(50,int))]:
        correct=int((p==x.actual.to_numpy()).sum());ar=float(np.where(p==1,x.return_pct,-x.return_pct).mean())
        summary.append(dict(strategy=name,correct=correct,accuracy_pct=2*correct,AR_pct=ar,predicted_up=int(p.sum())))
    np.testing.assert_allclose(summary[0]['AR_pct'],x.signed_contribution_pct.mean(),atol=1e-12)
    report=dict(experiment='E7.2',date='2026-11-16',status='provisional public raw-price score; teacher file still placeholders at inspection',scored_at_utc=datetime.now(timezone.utc).isoformat(),
        up=int(x.close.gt(x.open).sum()),down=int(x.close.lt(x.open).sum()),flat=int(x.close.eq(x.open).sum()),
        TP=int(((x.prediction==1)&(x.actual==1)).sum()),FP=int(((x.prediction==1)&(x.actual==0)).sum()),FN=int(((x.prediction==0)&(x.actual==1)).sum()),TN=int(((x.prediction==0)&(x.actual==0)).sum()),
        models=summary,prediction_sha256=sha(path),teacher_archive_sha256=sha(ROOT/'data/1116.zip'),
        source_urls={k:json.loads((PRIVATE/f'{k}_metadata.json').read_text())['url'] for k in ['twse','mis_direct','yahoo_8069','yahoo_3293']},
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [PRIVATE/'twse.json',PRIVATE/'mis_direct.json',PRIVATE/'yahoo_8069.json',PRIVATE/'yahoo_3293.json',Path(__file__)]},
        checks={'frozen_forecast_hash_matches':True,'50_unique_positive_finite_open_close':True,'all_source_dates_20261116':True,'otc_regular_1330_close_not_after_hours':True,'otc_two_source_OHLC_agreement':True,'independent_AR_recalculation':True},
        limitations=['No teacher adjusted Nov16 prices available: all 50 target open, close and y values were -1 on inspection.',
        'Public unadjusted open/close used provisionally; final course labels/AR require updated teacher file. A common positive adjustment factor would preserve same-day ratio, but has not been verified for this snapshot.',
        'TPEx daily OpenAPI still dated Nov13 and target-day report empty: rejected; used date-checked official MIS regular close instead.',
        'No retraining or changes to saved pre-open prediction. Nov16 public outcomes now inspected; no platform submission claim.'])
    (OUT/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');pd.DataFrame(summary).to_csv(OUT/'summary.csv',index=False)
    print(json.dumps({k:report[k] for k in ['up','down','flat','TP','FP','FN','TN','models']},ensure_ascii=False,indent=2))
    print('FLAT',x[x.close.eq(x.open)][['id','name']].to_dict('records'))
if __name__=='__main__':main()
