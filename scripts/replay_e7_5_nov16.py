"""Replay previously fixed new strategies on an already-opened Nov16, no selection."""
import json,sys
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from scipy.linalg import solve
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experiments'),str(ROOT/'scripts')]
from forecast_input_snapshots import stocks,public,placeholder,public_actual,source_paths
from e7_5_market_stock import build,predict
from e7_1_grouped_ridge import features,prepare,YESTERDAY
from e7_2_public_futures import add_public,public_features,PUBLIC
from e6_0_daily_online import time_weights,summarize,sha

def main():
    target=pd.Timestamp('2026-11-16');out=ROOT/'results/E7.5/2026-11-16_replay';private=ROOT/'data/live/E7.5/2026-11-16_replay'
    out.mkdir(parents=True,exist_ok=True);private.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((ROOT/'results/E7.5/test/config.json').read_text())
    for p in ['experiments/e7_5_market_stock.py','experiments/e7_1_grouped_ridge.py','experiments/e7_2_public_futures.py','experiments/e6_0_daily_online.py']:
        assert sha(ROOT/p)==cfg['source_sha256'][p],p
    selection=json.loads((ROOT/'results/E7.5/selection.json').read_text())
    forecast=ROOT/'data/live/E7.2_forecast_2026-11-16';fm=json.loads((forecast/'metadata.json').read_text());saved=forecast/'prediction_2026-11-16_E7.2_D.csv';assert sha(saved)==fm['prediction_sha256']
    raw,g,ids=stocks('2026-11-13');pub=public(target)
    synthetic=placeholder(raw,ids,target)
    d,mc,sc,dc,audit,_=build(synthetic,g,pub)
    changed,*_=build(placeholder(raw,ids,target,2.),g,pub)
    cols=list(dict.fromkeys(mc+sc+dc))
    pd.testing.assert_frame_equal(d.loc[d.date.eq(target),cols],changed.loc[changed.date.eq(target),cols])
    train=d[d.date<target];test=d[d.date.eq(target)].drop(columns=['y','realized_return','market_target','residual_target'])
    with threadpool_limits(limits=4):
        scores,diag=predict(train,test,mc,sc,dc,verify=True)
        full,base,_=features(synthetic,g);full,_=add_public(full,public_features(pub));tr=full[full.date<target];te=full[full.date.eq(target)]
        cols=base+PUBLIC;w=time_weights(tr.date,target,90);a,b=prepare(tr,te,cols,w);y=100*tr.realized_return.to_numpy();ym=np.average(y,weights=w)
        for rho,name in [(1.,'D_original_reproduced'),(.1,'E7_4_night01_original_rows')]:
            penalty=np.array([.1 if c in YESTERDAY else rho if c in PUBLIC else 1. for c in cols])
            beta=solve(a.T@(w[:,None]*a)/w.sum()+np.diag(penalty),a.T@(w*(y-ym))/w.sum(),assume_a='pos')
            values=(ym+b@beta)/100
            scores[name]=pd.Series(values,index=te.stock_id).loc[test.stock_id].to_numpy()
    old=pd.read_csv(forecast/'prediction_details.csv',dtype={'id':str}).set_index('id').loc[test.stock_id]
    np.testing.assert_allclose(scores['D_original_reproduced']*100,old.predicted_intraday_return_pct.to_numpy(),rtol=1e-9,atol=1e-10)
    records=[]
    for name,values in scores.items():
        x=test[['date','stock_id']].copy();x['strategy']=name;x['score']=values;x['pred']=(values>0).astype(int);records.append(x)
    p=pd.concat(records,ignore_index=True);p.to_csv(private/'unscored_predictions.csv',index=False);prediction_hash=sha(private/'unscored_predictions.csv')
    # The outcome was already known to the researcher; loading it here only avoids code-level label leakage.
    actual=public_actual()
    for name,value in [('AlwaysDown',-1.),('AlwaysUp',1.)]:
        x=test[['date','stock_id']].copy();x['strategy']=name;x['score']=value;x['pred']=int(value>0);p=pd.concat([p,x],ignore_index=True)
    scored=p.merge(actual,on=['date','stock_id'],validate='many_to_one');daily,summary,_=summarize(scored)
    scored.to_csv(private/'public_scored_predictions.csv',index=False);summary.to_csv(out/'summary.csv',index=False)
    calls=scored[scored.stock_id.isin(['1216','2615'])][['strategy','stock_id','name','pred']];calls.to_csv(private/'two_actual_up_calls.csv',index=False)
    record=dict(experiment='E7.5',date='2026-11-16',status='After-close retrospective replay on already-opened public outcomes, not submitted pre-open',run_at_utc=datetime.now(timezone.utc).isoformat(),
        train_max_date='2026-11-13',decomposed_train_rows=len(train),original_D_train_rows=len(tr),selected_on_Sep_Oct=selection['selected_new_strategy'],
        prediction_sha256=prediction_hash,original_preopen_prediction_sha256=sha(saved),public_actual_sha256=sha(ROOT/'data/live/E7.2_score_2026-11-16_public/public_scored_50stocks.csv'),
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in source_paths(target)+[ROOT/'experiments/e7_5_market_stock.py',Path(__file__)]},
        market_pred=float(diag['market_pred']),checks={'fixed_model_code_hashes':True,'synthetic_today_outcome_invariance':True,'original_preopen_D_scores_reproduced':True,'independent_linear_equivalence':True},
        limitation='Public raw-price provisional scores; teacher adjusted prices not used. No Nov16 observations in fitting. No model reselection from this day.')
    (out/'audit.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(summary[['strategy','mean_AR_pct','accuracy_pct','predicted_up_pct']].to_string(index=False));print(calls.to_string(index=False))
if __name__=='__main__':main()
