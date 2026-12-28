"""E7.7 C_US2_aligned, paired with the Nov18 updated D before the cutoff."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'experiments')]
from predict_nov18_D_us2_aligned import align,clock,US2
from forecast_nov18 import teacher
from predict_e7_1 import forecast_frame,fit_predict
from e6_0_daily_online import read_inputs,sha
TARGET=pd.Timestamp('2026-11-18');PRIVATE=ROOT/'data/live/E7.7_forecast_2026-11-18';OUT=ROOT/'results/E7.7'
def main():
    clock();dm=json.loads((PRIVATE/'metadata.json').read_text())
    for p,h in dm['source_sha256'].items():assert sha(ROOT/p)==h,p
    assert sha(ROOT/dm['prediction_path'])==dm['prediction_sha256']
    raw,g,ids,_,_=teacher();snap=PRIVATE/'teacher_1118.zip';_,ng,ni=read_inputs(ROOT/'data/fin_pred_data.zip',snap,TARGET);assert ids==ni;g=pd.concat([g,ng[ng.date.eq(TARGET)]],ignore_index=True).sort_values('date').reset_index(drop=True)
    with threadpool_limits(limits=4):
        tr,te,base=forecast_frame(raw,g,ids,TARGET);allrows,audit=align(pd.concat([tr,te],ignore_index=True),g);tr=allrows[allrows.date<TARGET];te=allrows[allrows.date.eq(TARGET)].set_index('stock_id').loc[ids].reset_index();assert len(tr)==83374 and len(base)==63
        score,beta=fit_predict(tr,te,base)
        tr2,te2,b2=forecast_frame(raw,g,ids,TARGET,2.);alt,_=align(pd.concat([tr2,te2],ignore_index=True),g);pd.testing.assert_frame_equal(allrows[base].reset_index(drop=True),alt[base].reset_index(drop=True))
        # Both methods must receive exactly the same 63 base-feature inputs.
        dfeatures=pd.read_csv(PRIVATE/'forecast_features.csv',dtype={'stock_id':str}).set_index('stock_id').loc[ids];np.testing.assert_allclose(te[base].to_numpy(),dfeatures[base].to_numpy(),equal_nan=True,rtol=1e-9,atol=1e-10)
    clock();pred=(score>0).astype(int);assert len(pred)==50 and np.isfinite(score).all()
    path=PRIVATE/'prediction_2026-11-18_E7.7_C_US2_aligned.csv';csv=pd.DataFrame({'id':ids,'2026-11-18':pred}).to_csv(index=False)
    if path.exists():assert path.read_text()==csv
    else:path.write_text(csv)
    d=pd.read_csv(PRIVATE/'prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids]
    details=pd.DataFrame({'id':ids,'name':d.name.to_numpy(),'prediction':pred,'predicted_intraday_return_pct':100*score});details.to_csv(PRIVATE/'C_prediction_details.csv',index=False);pd.DataFrame({'feature':base,'coefficient':beta}).to_csv(PRIVATE/'C_model_coefficients.csv',index=False)
    check=pd.read_csv(path,dtype={'id':str});assert check.id.tolist()==ids and len(check)==check.id.nunique()==50 and np.array_equal(check['2026-11-18'],pred)
    comparison=details.rename(columns={'prediction':'C_prediction','predicted_intraday_return_pct':'C_return_pct'}).merge(d.reset_index()[['id','prediction','predicted_intraday_return_pct']].rename(columns={'prediction':'D_prediction','predicted_intraday_return_pct':'D_return_pct'}),on='id',validate='one_to_one');comparison.to_csv(PRIVATE/'C_D_updated_comparison.csv',index=False)
    m=dict(experiment='E7.7',strategy='C_US2_aligned',target_date='2026-11-18',generated_at_taipei=clock().isoformat(),status='pre-open updated C saved; not submitted',train_max_date=str(tr.date.max().date()),train_rows=len(tr),features=63,lambda_value=1,rho_yesterday=.1,time_scale_days=90,predicted_up=int(pred.sum()),predicted_down=int(50-pred.sum()),prediction_path=str(path.relative_to(ROOT)),prediction_sha256=sha(path),alignment_rule=dm['alignment_rule'],US2_target_features=te[US2].iloc[0].to_dict(),checks={'independent_sklearn_solution':True,'target_placeholder_invariance':True,'all_63_base_features_match_updated_D':True,'50_unique_binary_top50_order':True,'preopen_before_0855':True},source_sha256={**dm['source_sha256'],str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},limitations=dm['limitations'])
    (PRIVATE/'C_metadata.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n');(OUT/'forecast_2026-11-18_C_metadata.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    rows=[]
    for name,folder in [('C_evening_old','E7.1_forecast_2026-11-18_evening'),('D_original_old','E7.2_forecast_2026-11-18')]:
        meta=json.loads((ROOT/'data/live'/folder/'metadata.json').read_text());assert sha(ROOT/meta['prediction_path'])==meta['prediction_sha256'];rows.append(dict(strategy=name,up=meta['predicted_up'],down=meta['predicted_down'],generated_at_taipei=meta['generated_at_taipei']))
    for record in [m,dm]:rows.append(dict(strategy=record['strategy'],up=record['predicted_up'],down=record['predicted_down'],generated_at_taipei=record['generated_at_taipei']))
    pd.DataFrame(rows).to_csv(OUT/'forecast_2026-11-18_C_D_versions.csv',index=False);print(pd.DataFrame(rows).to_string(index=False));print('UPDATED_C_UP');print(details[details.prediction.eq(1)].to_string(index=False));print('C_D_DIFFERENCE');print(comparison[comparison.C_prediction.ne(comparison.D_prediction)].to_string(index=False))
if __name__=='__main__':main()
