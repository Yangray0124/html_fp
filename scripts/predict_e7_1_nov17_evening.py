"""C without night futures, Nov17 evening fallback; unresolved Nov16 US rows excluded."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'experiments')]
from prepare_e7_2_nov17 import load_teacher
from predict_e7_1 import forecast_frame,fit_predict
from e6_0_daily_online import sha
TARGET=pd.Timestamp('2026-11-17');OUT=ROOT/'data/live/E7.1_forecast_2026-11-17_evening'

def main():
    now=pd.Timestamp.now(tz='Asia/Taipei');assert pd.Timestamp('2026-11-16 13:30',tz='Asia/Taipei')<=now<pd.Timestamp('2026-11-17 08:55',tz='Asia/Taipei')
    cfg=json.loads((ROOT/'results/E7.1/config.json').read_text())
    for p in ['experiments/e7_1_grouped_ridge.py','experiments/e6_0_daily_online.py']:assert sha(ROOT/p)==cfg['source_sha256'][p]
    raw,g,ids,actual,snap=load_teacher();ready=json.loads((ROOT/'results/E7.2/forecast_2026-11-17_readiness.json').read_text());assert sha(snap)==ready['teacher_archive_sha256']
    # Freeze conservative US source policy independent of when the script is rerun.
    us=['^IXIC','^GSPC','^VIX'];g.loc[g.date>pd.Timestamp('2026-11-13'),us]=np.nan
    with threadpool_limits(limits=4):
        tr,te,cols=forecast_frame(raw,g,ids,TARGET);tr2,te2,cols2=forecast_frame(raw,g,ids,TARGET,2.)
        assert cols==cols2==cfg['feature_groups']['yesterday']+cfg['feature_groups']['other'] and len(cols)==63
        pd.testing.assert_frame_equal(tr[cols+['y','realized_return']],tr2[cols+['y','realized_return']]);pd.testing.assert_frame_equal(te[cols],te2[cols])
        score,beta=fit_predict(tr,te,cols)  # Includes independent sklearn equivalence.
        rt,re,rc=forecast_frame(raw,g,ids,pd.Timestamp('2026-11-13'));rs,_=fit_predict(rt,re,rc)
        old=pd.read_csv(ROOT/'data/live/E7.2/2026-11-13/unscored_predictions.csv',dtype={'id':str});print('REPLAY_STRATEGIES',old.strategy.unique())
        old=old[old.strategy.eq('C_control')].set_index('id').loc[ids]
        np.testing.assert_allclose(rs,old.score.to_numpy(),rtol=1e-9,atol=1e-10);assert np.array_equal(rs>0,old.prediction)
        # Excluded US row changes cannot alter either training or prediction inputs.
        gg=g.copy();gg.loc[gg.date.eq('2026-11-16'),us]=999999.;gg.loc[gg.date>pd.Timestamp('2026-11-13'),us]=np.nan
        trx,tex,cx=forecast_frame(raw,gg,ids,TARGET);pd.testing.assert_frame_equal(te[cols],tex[cols]);pd.testing.assert_frame_equal(tr[cols],trx[cols])
    OUT.mkdir(parents=True,exist_ok=True);pred=(score>0).astype(int)
    prior=pd.read_csv(ROOT/'data/live/E7.2_forecast_2026-11-16/prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids]
    upload=pd.DataFrame({'id':ids,'2026-11-17':pred});assert len(upload)==upload.id.nunique()==50 and np.isfinite(score).all()
    path=OUT/'prediction_2026-11-17_E7.1_C_evening.csv';text=upload.to_csv(index=False)
    if path.exists():assert path.read_text()==text,'Refuse to overwrite frozen prediction'
    else:path.write_text(text)
    details=pd.DataFrame({'id':ids,'name':prior.name.to_numpy(),'prediction':pred,'predicted_intraday_return_pct':100*score});details.to_csv(OUT/'prediction_details.csv',index=False)
    te[['stock_id']+cols].to_csv(OUT/'forecast_features.csv',index=False);pd.DataFrame({'feature':cols,'coefficient':beta}).to_csv(OUT/'model_coefficients.csv',index=False)
    dates={c:str(g.loc[g[c].gt(0)&g.date.lt(TARGET),'date'].max().date()) for c in us+['^TWII','^KS11']}
    generated=pd.Timestamp.now(tz='Asia/Taipei');assert generated<pd.Timestamp('2026-11-17 08:55',tz='Asia/Taipei')
    record=dict(experiment='E7.1',strategy='C_lambda1_rho0.1_evening_US_through_Nov13',target_date=str(TARGET.date()),generated_at_taipei=generated.isoformat(),status='pre-open evening fallback saved; not submitted; original D not replaced',train_max_date=str(tr.date.max().date()),train_rows=len(tr),features=63,lambda_value=1,rho_yesterday=.1,rho_other=1,time_scale_days=90,predicted_up=int(pred.sum()),predicted_down=int(50-pred.sum()),prediction_path=str(path.relative_to(ROOT)),prediction_sha256=sha(path),global_positive_source_dates=dates,
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [snap,ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',ROOT/'data/1113.zip',ROOT/'scripts/forecast_input_snapshots.py',ROOT/'scripts/prepare_e7_2_nov17.py',ROOT/'scripts/predict_e7_1.py',ROOT/'experiments/e7_1_grouped_ridge.py',ROOT/'experiments/e6_0_daily_online.py',Path(__file__)]},
        checks={'fixed_C_parameters_and_features':True,'original_C_Nov13_reproduced':True,'independent_sklearn_solution':True,'target_placeholder_invariance':True,'excluded_US_row_invariance':True,'50_unique_binary_predictions':True,'training_dates_before_target':True},
        limitations=['This is C with conservative evening US cutoff, not exact original morning C input timing and not D.',
        'US series dated Nov16 in teacher archive lack verified session alignment at evening generation; excluded. Historical source revision/publication caveats persist.',
        'No Nov17 official template supplied; fixed course ID order used. No platform submission or scheduler. No Nov17 outcomes loaded/scored.'])
    (OUT/'metadata.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');(ROOT/'results/E7.1/forecast_2026-11-17_evening_metadata.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    check=pd.read_csv(path,dtype={'id':str});assert check.id.tolist()==ids and np.array_equal(check['2026-11-17'],pred)
    print(json.dumps(record,ensure_ascii=False,indent=2));print(details.to_string(index=False))
if __name__=='__main__':main()
