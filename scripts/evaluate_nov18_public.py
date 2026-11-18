"""Score frozen Nov18 C/D versions using official MIS 13:30 regular close."""
import json,hashlib,io,zipfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];PRIVATE=ROOT/'data/live/score_2026-11-18_public';OUT=ROOT/'results/E7.7/2026-11-18_public'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def num(v):return float(str(v).replace(',',''))
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    specs=[('D_US2_selected','E7.7_forecast_2026-11-18','metadata.json'),('C_evening_old','E7.1_forecast_2026-11-18_evening','metadata.json'),('C_US2_updated','E7.7_forecast_2026-11-18','C_metadata.json'),('D_original_old','E7.2_forecast_2026-11-18','metadata.json')]
    preds={};metas={}
    for name,folder,mfile in specs:
        m=json.loads((ROOT/'data/live'/folder/mfile).read_text());p=ROOT/m['prediction_path'];assert sha(p)==m['prediction_sha256'];x=pd.read_csv(p,dtype={'id':str});assert list(x)==['id','2026-11-18'] and len(x)==x.id.nunique()==50 and x['2026-11-18'].isin([0,1]).all();assert pd.Timestamp(m['generated_at_taipei'])<pd.Timestamp('2026-11-18 09:00',tz='Asia/Taipei');preds[name]=x.set_index('id')['2026-11-18'];metas[name]=m
    ids=preds['D_US2_selected'].index.tolist();assert all(p.index.tolist()==ids for p in preds.values())
    with zipfile.ZipFile(ROOT/'data/1118.zip') as z:
        for sid in ids:
            a=pd.read_csv(io.BytesIO(z.read(f'data/market/{sid}.csv')));a=a[a.date.eq('2026-11-18')];assert len(a)==1 and a[['etl:adj_open','etl:adj_close','y']].eq(-1).all().all(),'Teacher answers updated: evaluate teacher separately'
    for key in ['twse','tpex','mis','yahoo_8069','yahoo_3293']:
        meta=json.loads((PRIVATE/f'{key}_metadata.json').read_text());assert sha(PRIVATE/f'{key}.json')==meta['sha256']
    mis=json.loads((PRIVATE/'mis.json').read_text());assert mis['rtcode']=='0000' and len(mis['msgArray'])==50
    rows=[]
    for r in mis['msgArray']:
        assert r['c'] in ids and r['d']=='20261118' and r['t']==r['trade']['t']=='13:30:00';assert num(r['z'])==num(r['trade']['z'])
        rows.append(dict(id=r['c'],name=r['n'],open=num(r['o']),close=num(r['z']),source='Official MIS 20261118 regular trade at 13:30'))
    x=pd.DataFrame(rows).set_index('id').loc[ids].reset_index();assert len(x)==x.id.nunique()==50 and x[['open','close']].gt(0).all().all() and np.isfinite(x[['open','close']]).all().all()
    for sid in ['8069','3293']:
        d=json.loads((PRIVATE/f'yahoo_{sid}.json').read_text())['chart']['result'][0];ix=[i for i,t in enumerate(d['timestamp']) if pd.Timestamp(t,unit='s',tz='UTC').tz_convert('Asia/Taipei').strftime('%Y%m%d')=='20261118'];assert len(ix)==1;i=ix[0];q=d['indicators']['quote'][0];r=x[x.id.eq(sid)].iloc[0];assert r.open==q['open'][i] and r.close==q['close'][i]
    x['actual']=x.close.gt(x.open).astype(int);x['return_pct']=100*(x.close/x.open-1);preds['AlwaysDown']=pd.Series(0,index=ids);preds['AlwaysUp']=pd.Series(1,index=ids);metrics=[]
    for name,p in preds.items():
        p=p.loc[ids].to_numpy();x[name]=p;x[name+'_correct']=p==x.actual;x[name+'_contribution_pct']=(2*p-1)*x.return_pct
        metrics.append(dict(strategy=name,predicted_up=int(p.sum()),correct=int((p==x.actual).sum()),accuracy_pct=100*float((p==x.actual).mean()),AR_pct=float(x[name+'_contribution_pct'].mean()),TP=int(((p==1)&(x.actual==1)).sum()),FP=int(((p==1)&(x.actual==0)).sum()),FN=int(((p==0)&(x.actual==1)).sum()),TN=int(((p==0)&(x.actual==0)).sum())))
        np.testing.assert_allclose(np.where(p==x.actual,x.return_pct.abs(),-x.return_pct.abs()).mean(),x[name+'_contribution_pct'].mean(),atol=1e-12)
    x['D_minus_C_evening_AR_pp']=(x.D_US2_selected_contribution_pct-x.C_evening_old_contribution_pct)/50
    x.to_csv(PRIVATE/'scored_50stocks.csv',index=False);pd.DataFrame(metrics).to_csv(OUT/'summary.csv',index=False)
    report=dict(date='2026-11-18',status='Provisional official MIS regular-close scoring; teacher target prices still placeholders',scored_at_utc=datetime.now(timezone.utc).isoformat(),chosen='User said using updated D (22 UP); platform receipt/exact upload not independently verified',up=int(x.actual.sum()),down=int(x.close.lt(x.open).sum()),flat=int(x.close.eq(x.open).sum()),models=metrics,D_minus_C_evening_AR_pp=float(x.D_minus_C_evening_AR_pp.sum()),forecast_hashes={k:m['prediction_sha256'] for k,m in metas.items()},teacher_zip_sha256=sha(ROOT/'data/1118.zip'),public_source_url=json.loads((PRIVATE/'mis_metadata.json').read_text())['url'],rejected_sources={'TWSE':'20261118 stat OK but daily stock table empty','TPEx':'latest response still1151117'},source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [PRIVATE/'mis.json',PRIVATE/'yahoo_8069.json',PRIVATE/'yahoo_3293.json',PRIVATE/'twse.json',PRIVATE/'tpex.json',Path(__file__)]},checks={'all_frozen_prediction_hashes_verified':True,'all_50_source_dates_and_regular_1330_trade_verified':True,'all_50_positive_finite_open_close':True,'OTC_yahoo_crosscheck':True,'independent_AR_recalculation_all_versions':True},limitations=['Unadjusted public prices, await teacher valid adjusted-price data and platform score.','No target-day labels used for new training or model changes; Nov18 now opened.','Regular-session z/trade.z only; after-hours oz is not used.'])
    (OUT/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['up','down','flat','models','D_minus_C_evening_AR_pp']},ensure_ascii=False,indent=2))
    print('C_EVENING_DIFF');print(x[x.D_US2_selected.ne(x.C_evening_old)][['id','name','return_pct','C_evening_old','D_US2_selected','D_minus_C_evening_AR_pp']].to_string(index=False))
    print('CORRECT_UP');print(x[x.D_US2_selected.eq(1)&x.actual.eq(1)][['id','name','return_pct']].to_string(index=False));print('WORST_D');print(x.nsmallest(6,'D_US2_selected_contribution_pct')[['id','name','return_pct','D_US2_selected','D_US2_selected_contribution_pct']].to_string(index=False))
if __name__=='__main__':main()
