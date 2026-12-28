"""Describe fixed course Top50 actual intraday returns; no forecast scoring."""
import argparse,json,zipfile,hashlib
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def num(s):return float(str(s).replace(',',''))
def main(day):
    t=pd.Timestamp(day);compact=t.strftime('%Y%m%d');roc=f'{t.year-1911}{t:%m%d}';private=ROOT/'data/live'/f'market_{day}_public';out=ROOT/'results/market_observations'/day;out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(ROOT/'data/fin_pred_data.zip') as z:ids=list(map(str,json.loads(z.read('data/info.json'))['Top50@Y']))
    for key in ['twse','tpex','mis_otc']:
        meta=json.loads((private/f'{key}_metadata.json').read_text());assert sha(private/f'{key}.json')==meta['sha256']
    obj=json.loads((private/'twse.json').read_text());assert obj['date']==compact and obj['stat']=='OK'
    tab=next(t for t in obj['tables'] if '證券代號' in (t.get('fields') or []));x=pd.DataFrame(tab['data'],columns=tab['fields']);x=x[x['證券代號'].isin(ids)];assert len(x)==48
    rows=[dict(id=r['證券代號'],name=r['證券名稱'],open=num(r['開盤價']),close=num(r['收盤價']),source='TWSE daily report') for _,r in x.iterrows()]
    otc=[r for r in json.loads((private/'tpex.json').read_text()) if r['SecuritiesCompanyCode'] in ids];assert len(otc)==2
    mis=json.loads((private/'mis_otc.json').read_text());assert mis['rtcode']=='0000'
    for r in otc:
        sid=r['SecuritiesCompanyCode'];assert r['Date']==roc and sid in ['8069','3293'];q=next(q for q in mis['msgArray'] if q['c']==sid);assert q['d']==compact and q['t']==q['trade']['t']=='13:30:00';assert num(q['z'])==num(q['trade']['z'])==num(r['Close']) and num(q['o'])==num(r['Open'])
        rows.append(dict(id=sid,name=r['CompanyName'],open=num(r['Open']),close=num(r['Close']),source='TPEx daily report; MIS regular13:30 crosscheck'))
    x=pd.DataFrame(rows).set_index('id').loc[ids].reset_index();assert len(x)==x.id.nunique()==50 and np.isfinite(x[['open','close']]).all().all() and x[['open','close']].gt(0).all().all()
    x['date']=day;x['intraday_return_pct']=100*(x.close/x.open-1);x['actual_up']=x.close.gt(x.open).astype(int);x.to_csv(private/'actual_50stocks.csv',index=False)
    table=obj['tables'][0];index=pd.DataFrame(table['data'],columns=table['fields']);r=index[index['指數'].eq('發行量加權股價指數')].iloc[0];pct=num(r['漲跌百分比(%)']);points=abs(num(r['漲跌點數']))*(1 if pct>=0 else -1)
    report=dict(date=day,inspected_at_utc=datetime.now(timezone.utc).isoformat(),status='Public actual-price description; not a model forecast score',TAIEX=dict(close=num(r['收盤指數']),change_points_vs_previous_close=points,change_pct_vs_previous_close=pct),course_top50=dict(up=int(x.actual_up.sum()),down=int(x.close.lt(x.open).sum()),flat=int(x.close.eq(x.open).sum()),equal_weight_mean_intraday_return_pct=float(x.intraday_return_pct.mean()),always_up_AR_pct=float(x.intraday_return_pct.mean()),always_down_AR_pct=-float(x.intraday_return_pct.mean())),top_up=x[x.actual_up.eq(1)].nlargest(5,'intraday_return_pct')[['id','name','open','close','intraday_return_pct']].to_dict('records'),top_down=x.nsmallest(5,'intraday_return_pct')[['id','name','open','close','intraday_return_pct']].to_dict('records'),source_urls={k:json.loads((private/f'{k}_metadata.json').read_text())['url'] for k in ['twse','tpex','mis_otc']},source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [private/'twse.json',private/'tpex.json',private/'mis_otc.json',ROOT/'data/fin_pred_data.zip',Path(__file__)]},checks={'all_sources_target_date':True,'fixed_50_unique_ids':True,'positive_finite_open_close':True,'OTC_regular_close_crosscheck':True},limitations=['Public unadjusted prices; teacher adjusted-price confirmation pending.','TAIEX day change is vs previous close; course stock returns are own same-day close/open.','No target-date prediction file found in current workspace at inspection; earlier-date predictions not scored against this date.','This date is now opened for research. No retraining or new forecast generated.'])
    (out/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');pd.DataFrame([dict(date=day,**report['course_top50'])]).to_csv(out/'summary.csv',index=False);print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--date',required=True);main(p.parse_args().date)
