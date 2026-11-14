"""Retrospective Nov13 evaluation of frozen D; forecast is saved before scoring."""
import sys,json,urllib.request,urllib.parse,io,zipfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experiments'),str(ROOT/'scripts')]
from e7_2_public_futures import public_features,add_public,predict,PUBLIC,LAMBDA,RHO,SOURCE
from e6_0_daily_online import read_inputs,sha
from predict_e7_1 import forecast_frame
from collect_taifex_tx import parse,URL


def main():
    target=pd.Timestamp('2026-11-13');private=ROOT/'data/live/E7.2/2026-11-13';out=ROOT/'results/E7.2/2026-11-13'
    private.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((ROOT/'results/E7.2/config.json').read_text())
    assert LAMBDA==cfg['lambda_value']==1 and RHO==cfg['rho']==.1
    for name in ['experiments/e7_2_public_futures.py','experiments/e7_1_grouped_ridge.py','experiments/e6_0_daily_online.py']:
        assert sha(ROOT/name)==cfg['source_sha256'][name],'Frozen implementation changed'
    assert sha(SOURCE)==cfg['source_sha256'][str(SOURCE.relative_to(ROOT))]
    path=private/'TX_20261113.csv';mp=private/'download_metadata.json'
    params=dict(down_type='1',commodity_id='TX',commodity_id2='',queryStartDate='2026/11/13',queryEndDate='2026/11/13')
    if not path.exists():
        req=urllib.request.Request(URL,data=urllib.parse.urlencode(params).encode(),headers={'User-Agent':'Mozilla/5.0 (academic research)','Referer':'https://www.taifex.com.tw/cht/3/futDailyMarketView'})
        with urllib.request.urlopen(req,timeout=30) as r:body=r.read();status=r.status
        parse(body);path.write_bytes(body)
        mp.write_text(json.dumps(dict(url=URL,params=params,http_status=status,downloaded_at_utc=datetime.now(timezone.utc).isoformat(),sha256=sha(path)),indent=2)+'\n')
    assert sha(path)==json.loads(mp.read_text())['sha256']
    today=parse(path.read_bytes());assert pd.to_datetime(today['交易日期']).eq(target).all()
    # Today's day session is explicitly removed before generating public features.
    night_only=today[today['交易時段'].eq('盤後')].copy();assert len(night_only)>0
    historic=pd.read_csv(SOURCE,dtype=str);assert pd.to_datetime(historic['交易日期']).max()<target
    pubraw=pd.concat([historic,night_only],ignore_index=True);night=public_features(pubraw)
    raw,g,ids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',target-pd.Timedelta(days=1))
    with threadpool_limits(limits=4):
        tr,te,basecols=forecast_frame(raw,g,ids,target)
        assert basecols==cfg['base_features'] and PUBLIC==cfg['public_features']
        joined=pd.concat([tr,te],ignore_index=True);d,alignment=add_public(joined,night);lag,_=add_public(joined,night,True)
        aligned=alignment[alignment.date.eq(target)];assert len(aligned)==1 and aligned.tx_night_missing.eq(0).all()
        results=[]
        for name,frame,cols in [('C_control',joined,basecols),('D_public_night',d,basecols+PUBLIC),('D_public_lagged',lag,basecols+PUBLIC)]:
            fit=frame[frame.date<target];test=frame[frame.date.eq(target)].set_index('stock_id').loc[ids].reset_index()
            score,beta,cache=predict(fit,test,cols);a,b,y,w,penalty=cache;root=np.sqrt(penalty)
            independent=Ridge(alpha=LAMBDA*w.sum());independent.fit(a/root,y,sample_weight=w)
            np.testing.assert_allclose(independent.predict(b/root)/100,score,rtol=1e-9,atol=1e-10)
            pd.DataFrame({'id':ids,'2026-11-13':(score>0).astype(int)}).to_csv(private/f'prediction_{name}.csv',index=False)
            results.append(pd.DataFrame({'id':ids,'strategy':name,'score':score,'prediction':(score>0).astype(int)}))
        p=pd.concat(results,ignore_index=True)
    # Reproduce the saved C scores and binary predictions without changing that file.
    cm=json.loads((ROOT/'data/live/E7.1_forecast_2026-11-13/metadata.json').read_text())
    cp=ROOT/'data/live/E7.1_forecast_2026-11-13/prediction_2026-11-13_E7.1_C_lambda1_rho0.1.csv'
    assert sha(cp)==cm['prediction_sha256']
    prior=pd.read_csv(ROOT/'data/live/E7.1_forecast_2026-11-13/prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids]
    control=p[p.strategy.eq('C_control')].set_index('id').loc[ids]
    np.testing.assert_allclose(control.score.to_numpy()*100,prior.predicted_intraday_return_pct.to_numpy(),rtol=1e-9,atol=1e-10)
    assert np.array_equal(control.prediction,prior.prediction)
    p.to_csv(private/'unscored_predictions.csv',index=False);forecast_hash=sha(private/'unscored_predictions.csv')
    alignment.to_csv(private/'public_alignment.csv',index=False)
    # Only now read the stock outcomes. This date was already opened in an earlier task.
    outcomes=[]
    with zipfile.ZipFile(ROOT/'data/1113.zip') as z:
        for sid in ids:
            x=pd.read_csv(io.BytesIO(z.read(f'data/market/{sid}.csv')));r=x[x.date.eq('2026-11-13')];assert len(r)==1;r=r.iloc[0]
            o,c=float(r['etl:adj_open']),float(r['etl:adj_close']);assert np.isfinite([o,c]).all() and min(o,c)>0
            actual=int(c>o);assert actual==r.y
            outcomes.append(dict(id=sid,actual=actual,realized_return=c/o-1))
    actual=pd.DataFrame(outcomes)
    for name,pred in [('AlwaysDown',np.zeros(50,int)),('AlwaysUp',np.ones(50,int)),('Yesterday',te.set_index('stock_id').loc[ids].prev_direction.to_numpy(int))]:
        p=pd.concat([p,pd.DataFrame({'id':ids,'strategy':name,'score':pred.astype(float),'prediction':pred})],ignore_index=True)
    scored=p.merge(actual,on='id',validate='many_to_one').merge(prior[['name']].reset_index(),on='id',validate='many_to_one')
    scored['actual_return_pct']=100*scored.realized_return;scored['correct']=scored.prediction.eq(scored.actual)
    scored['signed_contribution_pct']=100*(2*scored.prediction-1)*scored.realized_return
    scored.to_csv(private/'scored_predictions.csv',index=False)
    summary=[]
    for name,x in scored.groupby('strategy'):
        assert len(x)==x.id.nunique()==50
        summary.append(dict(strategy=name,date='2026-11-13',predicted_up=int(x.prediction.sum()),correct=int(x.correct.sum()),accuracy_pct=100*x.correct.mean(),AR_pct=x.signed_contribution_pct.mean(),TP=int(((x.prediction==1)&(x.actual==1)).sum()),FP=int(((x.prediction==1)&(x.actual==0)).sum()),FN=int(((x.prediction==0)&(x.actual==1)).sum()),TN=int(((x.prediction==0)&(x.actual==0)).sum())))
    summary=pd.DataFrame(summary).sort_values('AR_pct',ascending=False);summary.to_csv(out/'summary.csv',index=False)
    history=pd.read_csv(ROOT/'results/E7.2/summary.csv');cumulative=[]
    for name in ['C_control','D_public_night','D_public_lagged']:
        h=history[history.strategy.eq(name)].iloc[0];s=summary[summary.strategy.eq(name)].iloc[0]
        cumulative.append(dict(strategy=name,days=49,mean_AR_pct=(h.sum_daily_AR_pct+s.AR_pct)/49,sum_daily_AR_pct=h.sum_daily_AR_pct+s.AR_pct,accuracy_pct=100*(h.correct_stockdays+s.correct)/2450,positive_AR_days=int(h.positive_AR_days+(s.AR_pct>0))))
    pd.DataFrame(cumulative).to_csv(out/'cumulative_summary.csv',index=False)
    changes=scored[scored.strategy.eq('D_public_night')].merge(control[['prediction']].rename(columns={'prediction':'C_prediction'}),on='id',validate='one_to_one')
    changes=changes[changes.prediction.ne(changes.C_prediction)];changes.to_csv(private/'changes_vs_C.csv',index=False)
    audit=dict(experiment='E7.2',date='2026-11-13',train_max_date=str(tr.date.max().date()),train_rows=len(tr),lambda_value=LAMBDA,rho=RHO,
        actual_up=int(actual.actual.sum()),actual_down=int((actual.realized_return<0).sum()),actual_flat=int((actual.realized_return==0).sum()),
        public_target_features=aligned[PUBLIC+['night_source_date','day_source_date','night_end_bound','contract']].astype(str).to_dict('records'),
        source_sha256={str(f.relative_to(ROOT)):sha(f) for f in [SOURCE,path,ROOT/'data/1112.zip',ROOT/'data/1113.zip',ROOT/'results/E7.2/config.json',Path(__file__)]},
        predictions_saved_before_scoring_sha256=forecast_hash,
        checks={'frozen_implementation_hashes':True,'target_day_session_excluded':True,'independent_sklearn':True,'saved_C_reproduced':True,'valid_actual_prices_labels':True},
        changed_vs_C=len(changes),helpful_changes=int(changes.correct.sum()),harmful_changes=int((~changes.correct).sum()),
        limitation='Nov13 was already seen before D design. This is a fixed-parameter retrospective replay, never an unseen test or pre-open live forecast; public snapshot publication/revision limitations remain.')
    (out/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
    print(summary.to_string(index=False));print(pd.DataFrame(cumulative).to_string(index=False));print('CHANGES VS C');print(changes[['id','name','C_prediction','prediction','actual_return_pct','correct']].to_string(index=False));print(json.dumps(audit,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
