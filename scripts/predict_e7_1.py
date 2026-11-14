"""Generate a retrospective E7.1 forecast using only rows before the target date.
Current-date rows are structural placeholders, never observed outcomes; their
values are perturbed to prove invariance of the full feature vector.
"""
import argparse,json,sys,re
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.linalg import solve
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'experiments'))
from e7_1_grouped_ridge import features,prepare,YESTERDAY
from e6_0_daily_online import read_inputs,time_weights,sha

LAMBDA=1.;RHO=.1

def forecast_frame(raw,g,ids,target,placeholder=1.):
    hist=raw[raw.date<target].copy();global_hist=g[g.date<target].copy()
    blank=pd.DataFrame(np.nan,index=range(len(ids)),columns=[c for c in hist if c not in ['date','stock_id']])
    blank['date']=target;blank['stock_id']=ids
    # No same-day observations are available or loaded. Only these valid synthetic
    # prices enable the existing lag builder; no synthetic labels enter training.
    for col in ['etl:adj_open','etl:adj_close','etl:adj_high','etl:adj_low']:blank[col]=placeholder
    blank['y']=0
    if placeholder!=1.:
        blank['etl:adj_close']=placeholder*1.03;blank['etl:adj_high']=placeholder*1.03;blank['y']=1
        for col in blank:
            if col not in ['date','stock_id','y','etl:adj_open','etl:adj_close','etl:adj_high','etl:adj_low']:blank[col]=123.
    d,cols,_=features(pd.concat([hist,blank],ignore_index=True),global_hist)
    tr=d[d.date<target];te=d[d.date.eq(target)].set_index('stock_id').loc[ids].reset_index()
    assert len(te)==50 and tr.date.max()<target
    assert te.last_stock_source_date.eq(hist.date.max()).all()
    return tr,te,cols

def fit_predict(tr,te,cols):
    w=time_weights(tr.date,te.date.iloc[0],90);a,b=prepare(tr,te,cols,w)
    y=100*tr.realized_return.to_numpy();ym=np.average(y,weights=w)
    penalty=np.ones(len(cols));penalty[:len(YESTERDAY)]=RHO
    beta=solve(a.T@(w[:,None]*a)/w.sum()+LAMBDA*np.diag(penalty),a.T@(w*(y-ym))/w.sum(),assume_a='pos')
    score=(ym+b@beta)/100
    root=np.sqrt(penalty);model=Ridge(alpha=LAMBDA*w.sum());model.fit(a/root,y,sample_weight=w)
    np.testing.assert_allclose(model.predict(b/root)/100,score,rtol=1e-9,atol=1e-10)
    return score,beta

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--date',default='2026-11-13');args=ap.parse_args();target=pd.Timestamp(args.date)
    out=ROOT/'data/live'/f'E7.1_forecast_{args.date}';out.mkdir(parents=True,exist_ok=True)
    raw,g,ids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',target-pd.Timedelta(days=1))
    cfg=json.loads((ROOT/'results/E7.1/config.json').read_text())
    with threadpool_limits(limits=4):
        tr,te,cols=forecast_frame(raw,g,ids,target)
        assert cols==cfg['feature_groups']['yesterday']+cfg['feature_groups']['other']
        tr2,te2,cols2=forecast_frame(raw,g,ids,target,2.)
        pd.testing.assert_frame_equal(tr[cols+['y','realized_return']],tr2[cols+['y','realized_return']])
        pd.testing.assert_frame_equal(te[cols],te2[cols]);assert cols==cols2
        scores,beta=fit_predict(tr,te,cols)
        # Boundary generation must reproduce an existing actual-row feature evaluation.
        replay=pd.Timestamp('2026-11-12');rtr,rte,rcols=forecast_frame(raw,g,ids,replay)
        replay_scores,_=fit_predict(rtr,rte,rcols)
        recorded=pd.read_csv(ROOT/'data/live/E7.1/stockday_predictions.csv',dtype={'stock_id':str})
        recorded=recorded[recorded.date.eq('2026-11-12')&recorded.strategy.eq('C_lambda1_rho0.1')].set_index('stock_id').loc[ids]
        np.testing.assert_allclose(replay_scores,recorded.score.to_numpy(),rtol=1e-9,atol=1e-10)
    names={}
    for line in (ROOT/'docs/TOP50_COMPANIES_TAIEX.md').read_text().splitlines():
        m=re.match(r'\|\s*\d+\s*\|\s*(\d{4})\s*\|\s*([^|]+)',line)
        if m:names[m[1]]=m[2].strip()
    pred=(scores>0).astype(int)
    submission=pd.DataFrame({'id':ids,args.date:pred})
    csv=out/f'prediction_{args.date}_E7.1_C_lambda1_rho0.1.csv';submission.to_csv(csv,index=False)
    details=pd.DataFrame({'id':ids,'name':[names[s] for s in ids],'prediction':pred,'predicted_intraday_return_pct':100*scores})
    details.to_csv(out/'prediction_details.csv',index=False)
    te[['stock_id']+cols].to_csv(out/'forecast_features.csv',index=False)
    pd.DataFrame({'feature':cols,'coefficient':beta}).to_csv(out/'model_coefficients.csv',index=False)
    # Match known prior template ordering, without pretending it is the Nov13 official template.
    prior=pd.read_csv(ROOT/'data/live/phase2_2026-11-11_E4_HuberLightGBM_12features_NO_US_CLOSE.csv',dtype={'id':str})
    assert prior.id.tolist()==ids
    assert len(submission)==50 and submission.id.nunique()==50 and submission[args.date].isin([0,1]).all()
    meta=dict(experiment='E7.1',strategy='C_lambda1_rho0.1',target_date=args.date,
        generated_at_utc=datetime.now(timezone.utc).isoformat(),status='retrospective forecast, not a pre-open recorded submission',
        train_max_date=str(tr.date.max().date()),train_rows=len(tr),features=len(cols),lambda_value=LAMBDA,rho=RHO,
        predicted_up=int(pred.sum()),predicted_down=int((1-pred).sum()),
        source_sha256={p:sha(ROOT/p) for p in ['data/fin_pred_data.zip','data/1112.zip','experiments/e7_1_grouped_ridge.py','experiments/e6_0_daily_online.py','scripts/predict_e7_1.py','results/E7.1/config.json']},
        prediction_sha256=sha(csv),checks={'synthetic_target_row_invariance':True,'independent_sklearn_solution':True,'Nov12_prediction_replay':True,'50_unique_binary_predictions':True,'Top50_order_matches_previous_uploaded_file':True},
        limitations=['No official Nov13 template present; header id/date and Top50 order inferred from existing Nov11 file and teacher info.',
         'Nov13 actual outcomes not available or used; no accuracy or AR score calculated.',
         'Historical publication-time/revision audit remains incomplete. All source dates strictly before target.',
         'Parameters selected on opened data through Nov12; forecast generated after Nov13. No platform submission made.'])
    (out/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:meta[k] for k in ['target_date','train_max_date','train_rows','features','predicted_up','predicted_down','prediction_sha256']},indent=2))
    print(details.to_string(index=False))

if __name__=='__main__':main()
