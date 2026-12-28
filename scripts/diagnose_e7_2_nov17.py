"""Explain frozen Nov17 C evening -> D morning forecasts. No Nov17 outcomes."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'experiments')]
from prepare_e7_2_nov17 import load_teacher
from forecast_input_snapshots import public
from predict_e7_1 import forecast_frame
from e7_2_public_futures import public_features,add_public,predict,PUBLIC
from e7_1_grouped_ridge import YESTERDAY
from e6_0_daily_online import sha
from collect_taifex_tx import parse
TARGET=pd.Timestamp('2026-11-17');OUT=ROOT/'results/E7.2/diagnostic_2026-11-17';PRIVATE=ROOT/'data/live/E7.2_diagnostic_2026-11-17'

def main():
    OUT.mkdir(exist_ok=True,parents=True);PRIVATE.mkdir(exist_ok=True,parents=True)
    fm=ROOT/'data/live/E7.2_forecast_2026-11-17';cm=ROOT/'data/live/E7.1_forecast_2026-11-17_evening'
    md=json.loads((fm/'metadata.json').read_text());mc=json.loads((cm/'metadata.json').read_text())
    for m in [md,mc]:
        assert sha(ROOT/m['prediction_path'])==m['prediction_sha256']
        for p,h in m['source_sha256'].items():assert sha(ROOT/p)==h,p
    raw,g,ids,actual,snap=load_teacher();pieces=[public('2026-11-16')]
    for p in md['source_sha256']:
        if '/TX_20261116_' in p:
            x=parse((ROOT/p).read_bytes());pieces.append(x[x['交易時段'].eq('一般')])
        if '/TX_20261117_' in p:
            x=parse((ROOT/p).read_bytes());pieces.append(x[x['交易時段'].eq('盤後')])
    night=public_features(pd.concat(pieces,ignore_index=True));models={};summary=[]
    with threadpool_limits(limits=4):
        for timing in ['evening','morning']:
            gg=g.copy()
            if timing=='evening':gg.loc[gg.date>pd.Timestamp('2026-11-13'),['^IXIC','^GSPC','^VIX']]=np.nan
            tr,te,base=forecast_frame(raw,gg,ids,TARGET);joined,_=add_public(pd.concat([tr,te],ignore_index=True),night);tr=joined[joined.date<TARGET];te=joined[joined.date.eq(TARGET)].set_index('stock_id').loc[ids].reset_index()
            for version in ['C','D']:
                cols=base+(PUBLIC if version=='D' else []);score,beta,(a,b,y,w,pen)=predict(tr,te,cols);mu=float(np.average(y,weights=w));key=f'{version}_{timing}'
                models[key]=dict(score=score,beta=beta,a=a,b=b,cols=cols,mu=mu,te=te,tr=tr)
                summary.append(dict(strategy=key,predicted_up=int((score>0).sum()),predicted_down=int((score<=0).sum()),mean_predicted_return_pct=100*float(score.mean()),min_predicted_return_pct=100*float(score.min()),max_predicted_return_pct=100*float(score.max())))
    for key,folder in [('D_morning',fm),('C_evening',cm)]:
        saved=pd.read_csv(folder/'prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids];np.testing.assert_allclose(models[key]['score']*100,saved.predicted_intraday_return_pct,rtol=1e-9,atol=1e-10)
    pd.testing.assert_frame_equal(models['C_evening']['tr'][base+['realized_return']],models['C_morning']['tr'][base+['realized_return']])
    for version in ['C','D']:np.testing.assert_allclose(models[version+'_evening']['beta'],models[version+'_morning']['beta'],rtol=1e-12,atol=1e-12)
    c=models['C_morning'];d=models['D_morning'];np.testing.assert_allclose(c['b'],d['b'][:,:63]);assert c['mu']==d['mu']
    names=pd.read_csv(fm/'prediction_details.csv',dtype={'id':str}).set_index('id').loc[ids].name.to_numpy()
    detail=pd.DataFrame({'id':ids,'name':names})
    for key,m in models.items():detail[key+'_pct']=100*m['score'];detail[key+'_up']=(m['score']>0).astype(int)
    contributions=d['b']*d['beta'];np.testing.assert_allclose(d['mu']+contributions.sum(axis=1),100*d['score'],atol=1e-12)
    groupcols={'yesterday':[i for i,c in enumerate(d['cols']) if c in YESTERDAY],'other_history':[i for i,c in enumerate(d['cols']) if c not in YESTERDAY+PUBLIC],'night':[i for i,c in enumerate(d['cols']) if c in PUBLIC]}
    detail['intercept_pp']=d['mu'];groups=[dict(group='intercept',mean_contribution_pp=d['mu'],min_contribution_pp=d['mu'],max_contribution_pp=d['mu'])]
    for name,indices in groupcols.items():
        v=contributions[:,indices].sum(axis=1);detail[name+'_pp']=v;groups.append(dict(group=name,mean_contribution_pp=float(v.mean()),min_contribution_pp=float(v.min()),max_contribution_pp=float(v.max())))
    detail['US_timing_change_C_pp']=100*(c['score']-models['C_evening']['score'])
    detail['base_refit_D_minus_C_pp']=c['b']@(d['beta'][:63]-c['beta'])
    detail['night_direct_D_pp']=contributions[:,63:].sum(axis=1)
    np.testing.assert_allclose(detail['US_timing_change_C_pp']+detail['base_refit_D_minus_C_pp']+detail['night_direct_D_pp'],100*(d['score']-models['C_evening']['score']),atol=1e-12)
    detail.to_csv(PRIVATE/'stock_comparison.csv',index=False)
    table=pd.DataFrame({'feature':d['cols'],'beta':d['beta'],'mean_raw_feature':d['te'][d['cols']].mean().to_numpy(),'mean_processed_feature':d['b'].mean(axis=0),'mean_contribution_pp':contributions.mean(axis=0)})
    table.sort_values('mean_contribution_pp').to_csv(OUT/'D_feature_contributions.csv',index=False)
    pd.DataFrame(summary).to_csv(OUT/'model_comparison.csv',index=False);pd.DataFrame(groups).to_csv(OUT/'D_group_contributions.csv',index=False)
    changes={c:float(detail[c].mean()) for c in ['US_timing_change_C_pp','base_refit_D_minus_C_pp','night_direct_D_pp']}
    report=dict(target_date='2026-11-17',status='Forecast diagnosis only; no target outcomes read; no saved forecast modified',models=summary,group_contributions=groups,mean_evening_C_to_morning_D_change_pp=changes,
        no_refit_zero_night_contribution_up_count=int(((d['mu']+contributions[:,:63].sum(axis=1))>0).sum()),
        checks={'saved_C_evening_D_morning_reproduced':True,'same_training_data_across_US_timing':True,'same_fitted_coefficients_across_US_timing':True,'identical_base_preprocessing_C_D':True,'contributions_sum_to_predictions':True,'path_differences_sum_exactly':True},
        source_forecast_hashes={'C_evening':mc['prediction_sha256'],'D_morning':md['prediction_sha256']},script_sha256=sha(Path(__file__)),
        limitations=['Additive attribution describes this linear model, not causal market effects. Correlated feature contributions can offset.',
        'Changing C to D retrains all coefficients; zeroing night contribution in fitted D is not a retrained no-night model.',
        'Morning versus evening compares saved teacher US source cutoff policies, not proof that teacher US values were revised overnight.',
        'No new parameter selection, no actual target-day price/label inspection, no platform submission.'])
    (OUT/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(pd.DataFrame(summary).to_string(index=False));print(pd.DataFrame(groups).to_string(index=False));print('PATH',changes);print('FEATURES_LOW',table.nsmallest(12,'mean_contribution_pp').to_string(index=False));print('NIGHT',table[table.feature.isin(PUBLIC)].to_string(index=False));print('FOUR',detail[detail.C_evening_up.eq(1)].to_string(index=False))
if __name__=='__main__':main()
