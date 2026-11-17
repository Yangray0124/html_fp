"""Fixed original C Nov17 replay after outcomes were opened; train through Nov16."""
import json,sys
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'experiments')]
from prepare_e7_2_nov17 import load_teacher
from predict_e7_1 import forecast_frame,fit_predict
from e6_0_daily_online import sha
TARGET=pd.Timestamp('2026-11-17');PRIVATE=ROOT/'data/live/E7.1_replay_2026-11-17';OUT=ROOT/'results/E7.1/2026-11-17_replay'
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def main():
    PRIVATE.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((ROOT/'results/E7.1/config.json').read_text())
    for p in ['experiments/e7_1_grouped_ridge.py','experiments/e6_0_daily_online.py']:assert sha(ROOT/p)==cfg['source_sha256'][p]
    raw,g,ids,_,snap=load_teacher();ready=json.loads((ROOT/'results/E7.2/forecast_2026-11-17_readiness.json').read_text());assert sha(snap)==ready['teacher_archive_sha256']
    with threadpool_limits(limits=4):
        tr,te,cols=forecast_frame(raw,g,ids,TARGET);assert cols==cfg['feature_groups']['yesterday']+cfg['feature_groups']['other'] and len(cols)==63
        tr2,te2,_=forecast_frame(raw,g,ids,TARGET,2.);pd.testing.assert_frame_equal(tr[cols+['realized_return','y']],tr2[cols+['realized_return','y']]);pd.testing.assert_frame_equal(te[cols],te2[cols])
        score,beta=fit_predict(tr,te,cols)
    # Before opening actual labels for evaluation, reproduce the earlier diagnostic C scores.
    diagpath=ROOT/'data/live/E7.2_diagnostic_2026-11-17/stock_comparison.csv';diag=pd.read_csv(diagpath,dtype={'id':str}).set_index('id').loc[ids]
    np.testing.assert_allclose(score*100,diag.C_morning_pct,rtol=1e-9,atol=1e-10)
    pred=(score>0).astype(int);assert len(pred)==50 and np.isfinite(score).all()
    path=PRIVATE/'prediction_2026-11-17_C_original_RETROSPECTIVE.csv';csv=pd.DataFrame({'id':ids,'2026-11-17':pred}).to_csv(index=False)
    if path.exists():assert path.read_text()==csv
    else:path.write_text(csv)
    details=pd.DataFrame({'id':ids,'name':diag.name.to_numpy(),'prediction':pred,'predicted_intraday_return_pct':100*score});details.to_csv(PRIVATE/'prediction_details.csv',index=False)
    te[['stock_id']+cols].to_csv(PRIVATE/'forecast_features.csv',index=False);pd.DataFrame({'feature':cols,'coefficient':beta}).to_csv(PRIVATE/'model_coefficients.csv',index=False)
    scoredpath=ROOT/'data/live/score_2026-11-17_public/scored_50stocks.csv';actual=pd.read_csv(scoredpath,dtype={'id':str}).set_index('id').loc[ids]
    np.testing.assert_allclose(actual.return_pct,100*(actual.close/actual.open-1),atol=1e-10);assert actual.actual.eq(actual.close.gt(actual.open).astype(int)).all()
    choices={'C_original_replay':pred,'C_evening_user_reported':actual.C_evening.to_numpy(),'D_original':actual.D_original.to_numpy()};metrics=[]
    for name,p in choices.items():
        if name!='C_original_replay':
            folder='E7.1_forecast_2026-11-17_evening' if name.startswith('C_') else 'E7.2_forecast_2026-11-17'
            m=json.loads((ROOT/'data/live'/folder/'metadata.json').read_text());assert sha(ROOT/m['prediction_path'])==m['prediction_sha256'];f=pd.read_csv(ROOT/m['prediction_path'],dtype={'id':str}).set_index('id').loc[ids];assert np.array_equal(p,f['2026-11-17'])
        metrics.append(dict(strategy=name,predicted_up=int(p.sum()),correct=int((p==actual.actual).sum()),accuracy_pct=100*float((p==actual.actual).mean()),AR_pct=float(np.mean((2*p-1)*actual.return_pct))))
    detail=details.merge(actual[['actual','return_pct']].reset_index(),on='id',validate='one_to_one');detail['correct']=detail.prediction.eq(detail.actual);detail.to_csv(PRIVATE/'public_scored_predictions.csv',index=False)
    pd.DataFrame(metrics).to_csv(OUT/'summary.csv',index=False)
    record=dict(experiment='E7.1',target_date='2026-11-17',generated_at_utc=datetime.now(timezone.utc).isoformat(),status='Post-close replay; Nov17 already opened; no tuning or platform submission',features=63,lambda_value=1,rho_yesterday=.1,time_scale_days=90,train_max_date=str(tr.date.max().date()),train_rows=len(tr),US_source_policy='Use frozen teacher Nov16 global row, same inputs as saved morning D; unlike evening C no additional Nov13 US cap',predicted_up=int(pred.sum()),prediction_sha256=sha(path),prediction_path=str(path.relative_to(ROOT)),models=metrics,checks={'earlier_C_morning_diagnostic_reproduced':True,'independent_sklearn_solution':True,'target_placeholder_invariance':True,'training_dates_before_target':True,'original_saved_forecasts_unchanged':True},source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [snap,scoredpath,diagpath,Path(__file__),ROOT/'scripts/predict_e7_1.py',ROOT/'scripts/forecast_input_snapshots.py',ROOT/'scripts/prepare_e7_2_nov17.py',ROOT/'experiments/e7_1_grouped_ridge.py',ROOT/'experiments/e6_0_daily_online.py',ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',ROOT/'data/1113.zip']},limitations=['Public unadjusted-price score remains provisional until teacher Nov17 prices.','Original C source dates are conservative but teacher publication/session alignment and revision provenance remain incompletely audited.','Not a new pre-open forecast, and not the user-reported submitted evening C.'])
    dump(PRIVATE/'metadata.json',record);dump(OUT/'metadata.json',record)
    print(pd.DataFrame(metrics).to_string(index=False));print(detail[detail.prediction.eq(1)].to_string(index=False))
if __name__=='__main__':main()
