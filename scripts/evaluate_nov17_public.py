"""Score frozen Nov17 forecasts using official public regular-session prices.
User reports submitting C; exact platform receipt/file not independently verified.
"""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];PRIVATE=ROOT/'data/live/score_2026-11-17_public';OUT=ROOT/'results/E7.1/2026-11-17_public'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def num(s):return float(str(s).replace(',',''))
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    forecasts={};metas={}
    for key,folder in [('C_evening','E7.1_forecast_2026-11-17_evening'),('D_original','E7.2_forecast_2026-11-17')]:
        p=ROOT/'data/live'/folder;meta=json.loads((p/'metadata.json').read_text());f=ROOT/meta['prediction_path'];assert sha(f)==meta['prediction_sha256']
        x=pd.read_csv(f,dtype={'id':str});assert len(x)==x.id.nunique()==50 and x['2026-11-17'].isin([0,1]).all();forecasts[key]=x.set_index('id')['2026-11-17'];metas[key]=meta
    ids=forecasts['C_evening'].index.tolist();assert ids==forecasts['D_original'].index.tolist()
    for key in ['twse','tpex','mis','yahoo_8069','yahoo_3293']:
        m=json.loads((PRIVATE/f'{key}_metadata.json').read_text());assert sha(PRIVATE/f'{key}.json')==m['sha256']
    obj=json.loads((PRIVATE/'twse.json').read_text());assert obj['date']=='20261117' and obj['stat']=='OK'
    t=next(t for t in obj['tables'] if '證券代號' in (t.get('fields') or []));x=pd.DataFrame(t['data'],columns=t['fields']);x=x[x['證券代號'].isin(ids)];assert len(x)==48
    rows=[dict(id=r['證券代號'],name=r['證券名稱'],open=num(r['開盤價']),close=num(r['收盤價']),source='TWSE daily report') for _,r in x.iterrows()]
    otc=json.loads((PRIVATE/'tpex.json').read_text());otc=[r for r in otc if r['SecuritiesCompanyCode'] in ids];assert len(otc)==2
    mis=json.loads((PRIVATE/'mis.json').read_text());assert mis['rtcode']=='0000'
    for r in otc:
        sid=r['SecuritiesCompanyCode'];assert r['Date']=='1151117' and sid in ['8069','3293']
        q=next(q for q in mis['msgArray'] if q['c']==sid);assert q['d']=='20261117' and q['t']==q['trade']['t']=='13:30:00'
        assert num(r['Open'])==num(q['o']) and num(r['Close'])==num(q['z'])==num(q['trade']['z'])
        yahoo=json.loads((PRIVATE/f'yahoo_{sid}.json').read_text())['chart']['result'][0];indices=[i for i,v in enumerate(yahoo['timestamp']) if pd.Timestamp(v,unit='s',tz='UTC').tz_convert('Asia/Taipei').strftime('%Y%m%d')=='20261117'];assert len(indices)==1;i=indices[0];yy=yahoo['indicators']['quote'][0]
        assert num(r['Open'])==yy['open'][i] and num(r['Close'])==yy['close'][i]
        rows.append(dict(id=sid,name=r['CompanyName'],open=num(r['Open']),close=num(r['Close']),source='TPEx daily report; MIS 13:30 and Yahoo agree'))
    x=pd.DataFrame(rows).set_index('id').loc[ids].reset_index();assert len(x)==x.id.nunique()==50 and x[['open','close']].gt(0).all().all() and np.isfinite(x[['open','close']]).all().all()
    x['actual']=x.close.gt(x.open).astype(int);x['return_pct']=100*(x.close/x.open-1)
    forecasts['AlwaysDown']=pd.Series(0,index=ids);forecasts['AlwaysUp']=pd.Series(1,index=ids);metrics=[]
    for key,p in forecasts.items():
        p=p.loc[ids].to_numpy();x[key]=p;x[key+'_contribution_pct']=(2*p-1)*x.return_pct;correct=p==x.actual.to_numpy()
        metrics.append(dict(strategy=key,predicted_up=int(p.sum()),correct=int(correct.sum()),accuracy_pct=100*float(correct.mean()),AR_pct=float(x[key+'_contribution_pct'].mean()),TP=int(((p==1)&(x.actual==1)).sum()),FP=int(((p==1)&(x.actual==0)).sum()),FN=int(((p==0)&(x.actual==1)).sum()),TN=int(((p==0)&(x.actual==0)).sum())))
    np.testing.assert_allclose(x.C_evening_contribution_pct.mean(),np.where(x.C_evening.eq(x.actual),x.return_pct.abs(),-x.return_pct.abs()).mean(),atol=1e-12)
    x['C_minus_D_AR_contribution_pp']=(x.C_evening_contribution_pct-x.D_original_contribution_pct)/50
    x.to_csv(PRIVATE/'scored_50stocks.csv',index=False);x[x.C_evening.eq(1)].to_csv(PRIVATE/'C_up_calls.csv',index=False)
    pd.DataFrame(metrics).to_csv(OUT/'summary.csv',index=False)
    report=dict(date='2026-11-17',status='public raw-price provisional evaluation; teacher Nov17 zip not present at inspection',scored_at_utc=datetime.now(timezone.utc).isoformat(),submission_status='User reports choosing C; assume saved 4-UP evening C CSV. Platform receipt and exact uploaded file not independently verified.',up=int(x.actual.sum()),down=int(x.close.lt(x.open).sum()),flat=int(x.close.eq(x.open).sum()),models=metrics,C_minus_D_AR_pp=float(x.C_minus_D_AR_contribution_pp.sum()),C_UP_calls=x[x.C_evening.eq(1)][['id','name','open','close','return_pct','actual','C_minus_D_AR_contribution_pp']].to_dict('records'),forecast_hashes={k:m['prediction_sha256'] for k,m in metas.items()},source_urls={k:json.loads((PRIVATE/f'{k}_metadata.json').read_text())['url'] for k in ['twse','tpex','mis']},source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [PRIVATE/'twse.json',PRIVATE/'tpex.json',PRIVATE/'mis.json',PRIVATE/'yahoo_8069.json',PRIVATE/'yahoo_3293.json',Path(__file__)]},checks={'forecast_hashes_unchanged':True,'50_unique_same_date_positive_finite_prices':True,'OTC_regular_session_three_source_agreement':True,'independent_C_AR_calculation':True},limitations=['Public unadjusted prices; await teacher adjusted prices and official platform score.','Nov17 outcomes are now opened; no model or threshold changes, no retraining, no forecast overwrites.'])
    (OUT/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2));print('ACTUAL_UP');print(x[x.actual.eq(1)][['id','name','return_pct','C_evening']].to_string(index=False));print('WORST_C');print(x.nsmallest(5,'C_evening_contribution_pct')[['id','name','return_pct','C_evening','C_evening_contribution_pct']].to_string(index=False))
if __name__=='__main__':main()
